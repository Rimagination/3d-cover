"""Render a project scene to a PNG and an editable GLB."""

import argparse
from collections import defaultdict
from math import ceil, dist
from pathlib import Path
import runpy
import sys
from tempfile import TemporaryDirectory

import mitsuba as mi
import numpy as np
from PIL import Image
import trimesh as tm

from cover_geometry import Scene, Surface
from compare_cover import make_board, read_image


def rgb(values):
    return {"type": "rgb", "value": [float(v) for v in values]}


def optics(surface):
    color=surface.linear()
    if surface.ior:
        transmittance=.54+.46*color
        return dict(type="roughdielectric", alpha=max(.014,surface.roughness**2),
                    int_ior=surface.ior, specular_transmittance=rgb(transmittance))
    return dict(type="principled", base_color=rgb(color), metallic=surface.metal,
                roughness=surface.roughness, clearcoat=surface.coat)


def preview_crop(region, source_size, target_size, bloom, denoise):
    """Map a reference box into the unchanged film, including space for image filters."""
    sw, sh = source_size
    width, height = target_size
    x, y, r, b = region
    if not (0 <= x < r <= sw and 0 <= y < b <= sh):
        raise ValueError(f"Region must lie inside {sw}x{sh}")
    x, y, r, b = (round(x*width/sw), round(y*height/sh), round(r*width/sw), round(b*height/sh))
    if x >= r or y >= b:
        raise ValueError("Region below one pixel at this width")
    # Bloom is truncated at 4 sigma. Reserve a further guard for denoising and film filtering.
    pad = 2 + (ceil(40*width/630) if bloom else 0) + (32 if denoise else 0)
    l, top = max(0, x-pad), max(0, y-pad)
    crop = l, top, min(width, r+pad)-l, min(height, b+pad)-top
    return crop, (x-l, y-top, r-l, b-top)


def compose_scene(study, width, height, work, crop=None):
    v=study.view
    t=mi.ScalarTransform4f
    scene={
        "type":"scene",
        "integrator":dict(type="path",max_depth=9,rr_depth=4),
        "sensor":dict(type="perspective", fov_axis="x", fov=v.fov,
                      to_world=t.look_at(origin=v.eye,target=v.target,up=(0,0,1)),
                      film=dict(type="hdrfilm",width=width,height=height,
                                rfilter=dict(type="gaussian",stddev=.48))),
        "environment":dict(type="constant",radiance=rgb(v.environment)),
    }
    if crop is not None:
        x, y, cw, ch = crop
        scene["sensor"]["film"].update(crop_offset_x=x, crop_offset_y=y, crop_width=cw, crop_height=ch)
    if v.ortho_width < 0 or (v.ortho_width and v.aperture):
        raise ValueError("Use a positive ortho_width and zero aperture for orthographic views")
    if v.ortho_width:
        camera = scene["sensor"]
        camera.pop("fov")
        camera.pop("fov_axis")
        half = v.ortho_width / 2
        camera.update(type="orthographic",
                      to_world=camera["to_world"] @ t.scale([half, half, 1]))
    elif v.aperture:
        scene["sensor"].update(type="thinlens",aperture_radius=v.aperture,
                               focus_distance=dist(v.eye,v.target))
    for i,(origin,size,col) in enumerate(v.lights):
        frame=t.look_at(origin=origin,target=v.target,up=(0,0,1))
        scene[f"light{i}"]=dict(type="rectangle",to_world=frame @ t.scale([size[0]/2,size[1]/2,1]),
                                emitter=dict(type="area",radiance=rgb(col)))
    if v.ground:
        scene["ground"]=dict(type="rectangle",to_world=t.translate([0,0,v.ground_z]) @ t.scale([90,90,1]),
                             bsdf=dict(type="diffuse",reflectance=rgb(Surface(v.ground).linear())))
    merged=defaultdict(list)
    for _,key,mesh in study.parts:
        merged[key].append(mesh)
    for index, (key, parts) in enumerate(merged.items()):
        surface=study.surfaces[key]
        filepath=work/f"material-{index}.ply"
        tm.util.concatenate(parts).export(filepath,vertex_normal=not surface.flat)
        shape=dict(type="ply",filename=str(filepath),bsdf=optics(surface),face_normals=surface.flat)
        if surface.emit:
            shape["emitter"]=dict(type="area",radiance=rgb(surface.linear()*surface.emit))
        scene[f"geometry_{key}"]=shape
    return mi.load_dict(scene)


def finish(linear, view, full_width=None):
    from scipy.ndimage import gaussian_filter
    colors=np.nan_to_num(np.asarray(linear),nan=0,posinf=0,neginf=0).clip(0,40)*view.exposure
    bright=np.maximum(colors-1.20,0)
    size=(full_width or colors.shape[1])/630
    colors=colors+view.bloom*(.66*gaussian_filter(bright,(2.2*size,2.2*size,0))+
                              .34*gaussian_filter(bright,(10*size,10*size,0)))
    # Filmic roll-off, applied to luminance to preserve material hue.
    luminance=np.maximum(colors @ np.asarray([.2126,.7152,.0722]),1e-7)
    display=luminance*(2.51*luminance+.03)/(luminance*(2.43*luminance+.59)+.14)
    colors=(colors*(display/luminance)[...,None]).clip(0,1)
    colors=np.where(colors<.0031308,12.92*colors,1.055*colors**(1/2.4)-.055)
    return Image.fromarray(np.uint8((colors.clip(0,1)*255).round()))



def load_project(path):
    """Read the build_scene entry point from the user's local project."""
    sys.path.insert(0, str(path.parent))
    try:
        contents = runpy.run_path(str(path))
        builder = contents.get("build_scene")
        if not callable(builder):
            raise ValueError(f"{path} must define build_scene()")
        scene = builder()
    finally:
        sys.path.pop(0)
    if not isinstance(scene, Scene):
        raise TypeError("build_scene() must return a cover_geometry.Scene")
    if not scene.parts:
        raise ValueError("The scene has no geometry")
    return scene


def verify_export(path, project):
    """Check the staged export before replacing previous deliverables."""
    loaded = tm.load_scene(path, process=False)
    expected = {f"{name} / {key}" for name, key, _ in project.parts}
    if set(loaded.graph.nodes_geometry) != expected:
        raise ValueError("GLB node names differ from the scene groups")
    if sum(len(m.faces) for m in loaded.geometry.values()) != sum(
            len(m.faces) for _, _, m in project.parts):
        raise ValueError("GLB triangle count differs from the scene")
    for name, mesh in loaded.geometry.items():
        if not len(mesh.faces) or not np.isfinite(mesh.vertices).all():
            raise ValueError(f"Invalid GLB geometry: {name}")


def render_samples(scene, width, height, spp):
    """Limit concurrent CUDA paths without reducing requested samples per pixel."""
    if not mi.variant().startswith("cuda_") or width * height * spp <= 7_000_000:
        return mi.render(scene, spp=spp, seed=319)
    import drjit as dr
    batch = max(1, 7_000_000 // (width * height))
    print(f"CUDA batch: {batch} spp", flush=True)
    total = 0
    for start in range(0, spp, batch):
        count = min(batch, spp - start)
        total = total + mi.render(scene, spp=count, seed=319 + start) * count
        dr.eval(total)
    return total / spp


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("scene", type=Path, help="Python file defining build_scene()")
    parser.add_argument("--output", type=Path, required=True,
                        help="Output prefix, without .png or .glb")
    parser.add_argument("--preview", action="store_true",
                        help="Render a separate -preview.png without exporting GLB. Aim for a quick visual check.")
    parser.add_argument("--width", type=int, help="Default 960, preview 640 on CUDA or 320 on CPU")
    parser.add_argument("--region", nargs=4, type=int, metavar=("L", "T", "R", "B"),
                        help="Preview only. Reference pixels if supplied, otherwise full render pixels.")
    framing = parser.add_mutually_exclusive_group()
    framing.add_argument("--height", type=int, help="Defaults to a 3:4 portrait frame")
    framing.add_argument("--reference", type=Path,
                         help="Match the reference aspect ratio and produce a separate comparison PNG")
    parser.add_argument("--spp", type=int, help="Samples per pixel. Default 64, preview 48 on CUDA or 4 on CPU")
    parser.add_argument("--backend", default="auto", help="auto uses CUDA when available, otherwise scalar_rgb on CPU")
    parser.add_argument("--denoise", action="store_true", help="Use OptiX on a CUDA variant")
    args = parser.parse_args()
    if args.region and not args.preview:
        parser.error("--region requires --preview. Finals always use the full frame.")
    if not args.scene.is_file():
        parser.error(f"scene file does not exist: {args.scene}")
    if args.backend == "auto":
        import drjit as dr
        args.backend = "cuda_ad_rgb" if dr.has_backend(dr.JitBackend.CUDA) else "scalar_rgb"
        if args.backend == "scalar_rgb" and args.denoise:
            print("No CUDA backend. Rendering on CPU without OptiX denoising.")
            args.denoise = False
    cuda = args.backend.startswith("cuda_")
    if args.denoise and not cuda:
        parser.error("--denoise requires a CUDA variant")
    preview_width, preview_spp = (640, 48) if cuda else (320, 4)
    if args.width is None:
        args.width = preview_width if args.preview else 960
    if args.spp is None:
        args.spp = preview_spp if args.preview else 64

    output = args.output.resolve()
    if args.preview:
        output = output.with_name(output.name + ("-region-preview" if args.region else "-preview"))
    suffixes = [".png"] if args.preview else [".png", ".glb"]
    if args.reference:
        suffixes.append("-match.png")
    outputs = [(output.parent / (output.name + suffix)).resolve() for suffix in suffixes]
    if args.reference:
        if args.reference.resolve() in outputs:
            parser.error("Choose an output prefix that preserves the reference")
        reference = read_image(args.reference)
        w, h = reference.size
        height = round(args.width * h / w)
    else:
        height = args.height if args.height is not None else round(args.width * 4 / 3)
    if min(args.width, height, args.spp) < 1:
        parser.error("width, height and samples must be positive")
    mi.set_variant(args.backend)
    print(f"Backend: {mi.variant()}, {args.width} x {height}, {args.spp} spp", flush=True)
    project = load_project(args.scene.resolve())
    crop = trim = None
    rw, rh = args.width, height
    if args.region:
        try:
            crop, trim = preview_crop(args.region, reference.size if args.reference else (rw, rh),
                                      (rw, rh), project.view.bloom, args.denoise)
        except ValueError as exc:
            parser.error(str(exc))
        rw, rh = crop[2:]
        print(f"Film crop with guard: {rw} x {rh}. Output: {trim[2]-trim[0]} x {trim[3]-trim[1]}")
    output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix=".3d-cover-", dir=output.parent) as staging:
        work = Path(staging)
        scene = compose_scene(project, args.width, height, work, crop=crop)
        pixels = render_samples(scene, rw, rh, args.spp)
        if args.backend == "scalar_rgb":
            # Re-sample failed paths instead of mapping non-finite pixels to black.
            sample = np.array(pixels)
            for attempt in range(4):
                invalid = ~np.isfinite(sample).all(axis=-1)
                if not invalid.any():
                    break
                retry = mi.render(scene, spp=args.spp, seed=320 + attempt)
                sample[invalid] = np.asarray(retry)[invalid]
            pixels = sample
        if args.denoise:
            denoiser = mi.OptixDenoiser(input_size=[rw, rh])
            pixels = .95 * denoiser(pixels) + .05 * pixels
        if not np.isfinite(np.asarray(pixels)).all():
            raise ValueError("Non-finite render values. Previous output preserved.")
        plate = finish(pixels, project.view, args.width)
        if trim:
            plate = plate.crop(trim)
        plate.save(work / "cover.png", compress_level=1 if args.preview else 6)
        staged = [work / "cover.png"]
        if not args.preview:
            objects = project.glb(work / "cover.glb")
            verify_export(work / "cover.glb", project)
            staged.append(work / "cover.glb")
        if args.reference:
            if args.region:
                reference = reference.crop(args.region)
            make_board(reference, plate).save(work / "cover-match.png")
            staged.append(work / "cover-match.png")
        for source, target in zip(staged, outputs):
            source.replace(target)
    if args.preview:
        print(f"Preview: {outputs[0]}")
    else:
        print(f"Rendered {args.width} x {height} and exported {objects} GLB objects: {output}")


if __name__ == "__main__":
    main()
