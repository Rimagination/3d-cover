"""Editable Cycles lighting study for a fresh background bpy process or blender -b.
Use --model to light a GLB, or replace build_subject() with the cover's geometry.
"""
import argparse
from math import cos, sin, pi
from pathlib import Path
import sys

import bpy
from mathutils import Vector


def material(name, color, metallic, roughness):
    mat = bpy.data.materials.new(name)
    if mat.node_tree is None:
        mat.use_nodes = True
    shader = mat.node_tree.nodes.get("Principled BSDF")
    shader.inputs["Base Color"].default_value = (*color, 1.)  # Linear RGB
    shader.inputs["Metallic"].default_value = metallic
    shader.inputs["Roughness"].default_value = roughness
    return mat


def build_subject(scene):
    """An illustrative trefoil and sphere for checking crossings and reflections."""
    curve = bpy.data.curves.new("Trefoil", "CURVE")
    curve.dimensions = "3D"
    curve.bevel_depth = .143
    curve.bevel_resolution = 5
    spline = curve.splines.new("POLY")
    spline.points.add(359)
    for i, p in enumerate(spline.points):
        t = 2 * pi * i / len(spline.points)
        r = 1.05 + .41 * cos(3*t)
        p.co = (r*sin(2*t), .47*sin(3*t), r*cos(2*t), 1.)
    spline.use_cyclic_u = True
    curve.materials.append(material("Teal", (.023, .33, .42), .62, .235))
    scene.collection.objects.link(bpy.data.objects.new("Loop", curve))
    bpy.ops.mesh.primitive_uv_sphere_add(segments=64, ring_count=32, radius=.39)
    core = bpy.context.object
    core.name = "Core"
    core.data.materials.append(material("Copper", (.94, .26, .054), .84, .19))
    for f in core.data.polygons:
        f.use_smooth = True


def bounds(subject):
    corners = [o.matrix_world @ Vector(p) for o in subject for p in o.bound_box]
    lo = Vector(tuple(map(min, zip(*corners))))
    hi = Vector(tuple(map(max, zip(*corners))))
    if (hi-lo).length < 1e-9:
        raise ValueError("The subject has no measurable extent")
    return (hi+lo)/2, max(hi-lo)/2


def studio(scene, center, radius, aspect, view):
    scene.world = bpy.data.worlds.new("Indigo")
    if scene.world.node_tree is None:
        scene.world.use_nodes = True
    bg = scene.world.node_tree.nodes.get("Background")
    bg.inputs["Color"].default_value = (.007, .014, .032, 1.)
    for name, offset, size, power, tint in [
        ("Key", (-2.2, -2.4, 3.), (1.15, 3.2), 460, (1., .93, .85)),
        ("Strip", (2.6, 1.3, 1.), (.46, 3.8), 680, (.59, .89, 1.)),
        ("Fill", (1.1, -2., -2.1), (2.6, .72), 190, (1., .64, .39)),
    ]:
        light = bpy.data.lights.new(name, "AREA")
        light.shape = "RECTANGLE"
        light.size, light.size_y = (v*radius for v in size)
        light.energy, light.color = power*radius**2, tint
        lamp = bpy.data.objects.new(name, light)
        scene.collection.objects.link(lamp)
        lamp.location = center + Vector(offset)*radius
        lamp.rotation_euler = (center-lamp.location).to_track_quat("-Z", "Y").to_euler()

    def camera(name, direction, span):
        lens = bpy.data.cameras.new(name)
        lens.type = "ORTHO"
        lens.ortho_scale = span*radius*max(aspect, 1/aspect)
        lens.clip_start, lens.clip_end = radius*.01, radius*40
        cam = bpy.data.objects.new(name, lens)
        scene.collection.objects.link(cam)
        cam.location = center + Vector(direction).normalized()*radius*6
        cam.rotation_euler = (center-cam.location).to_track_quat("-Z", "Y").to_euler()
        return cam

    if view == "top":
        top = camera("Cover", (0, 0, 1), 2.38)
        top.rotation_euler = (0, 0, 0)
        return top, camera("Detail", (.46, -.67, 1.), 1.28)
    return camera("Cover", (.14, -1, .12), 2.38), camera("Detail", (.85, -1, .55), 1.28)


def configure_device(scene, mode):
    """Use a detected OptiX GPU for fast checks, with an explicit CPU route."""
    scene.cycles.device = "CPU"
    if mode != "cpu":
        prefs = bpy.context.preferences.addons["cycles"].preferences
        try:
            prefs.compute_device_type = "OPTIX"
            prefs.get_devices()
            devices = [d for d in prefs.devices if d.type == "OPTIX"]
        except (TypeError, RuntimeError):
            devices = []
        if devices:
            for device in prefs.devices:
                device.use = device.type == "OPTIX"
            scene.cycles.device = "GPU"
            scene.cycles.denoiser = "OPTIX"
            print("Cycles OptiX:", [d.name for d in devices], flush=True)
            return
        if mode == "optix":
            raise RuntimeError("OptiX unavailable. Use --device auto or --device cpu.")
    print("Cycles CPU", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True, help="New output directory")
    parser.add_argument("--model", type=Path, help="Optional self-contained GLB in place of the demo")
    parser.add_argument("--view", choices=["angled", "top"], default="angled")
    parser.add_argument("--preview", action="store_true",
                        help="Only render preview.png. Skip the second camera, GLB and .blend exports.")
    parser.add_argument("--device", choices=["auto", "cpu", "optix"],
                        help="auto tries OptiX then CPU. Defaults to auto for preview, CPU otherwise.")
    parser.add_argument("--width", type=int, default=480)
    parser.add_argument("--height", type=int, default=640)
    parser.add_argument("--spp", type=int, help="Samples per pixel. Default 12, preview 8.")
    args = parser.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else sys.argv[1:])
    if args.spp is None:
        args.spp = 8 if args.preview else 12
    if not bpy.app.background or bpy.data.filepath:
        parser.error("Run in a fresh background process without an open project.")
    if min(args.width, args.height) < 4 or args.spp < 1:
        parser.error("Both dimensions must be at least 4 and samples must be positive.")
    if args.model and (not args.model.is_file() or args.model.suffix.lower() != ".glb"):
        parser.error("Expected an existing GLB file")
    out = args.output.resolve()
    out.mkdir(parents=True, exist_ok=False)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    if args.model:
        bpy.ops.import_scene.gltf(filepath=str(args.model.resolve()), import_pack_images=True)
        # Preserve the source file. This study uses only the subject and our own rig.
        for obj in list(scene.objects):
            if obj.type in {"LIGHT", "CAMERA"}:
                obj.hide_render = True
    else:
        build_subject(scene)
    bpy.context.view_layer.update()
    subject = [o for o in scene.objects if o.type in {"MESH", "CURVE"} and not o.hide_render]
    if not subject:
        raise ValueError("Expected at least one mesh or curve.")
    center, radius = bounds(subject)
    scene.render.engine = "CYCLES"
    configure_device(scene, args.device or ("auto" if args.preview else "cpu"))
    scene.cycles.samples = args.spp
    scene.cycles.use_denoising = True
    scene.render.resolution_percentage = 100
    scene.render.resolution_x, scene.render.resolution_y = args.width, args.height
    scene.render.image_settings.file_format = "PNG"
    scene.view_settings.view_transform = "AgX"
    main_cam, detail_cam = studio(scene, center, radius, args.width / args.height, args.view)
    if args.preview:
        scene.camera = main_cam
        scene.render.filepath = str(out/"preview.png")
        scene.render.image_settings.compression = 10
        bpy.ops.render.render(write_still=True)
        return
    # The native scene retains the editable curve. Export a tessellated exchange copy.
    if not args.model:
        result = bpy.ops.export_scene.gltf(
            filepath=str(out/"model.glb"), export_format="GLB", export_apply=True,
            export_cameras=False, export_lights=False, export_animations=False)
        if "FINISHED" not in result:
            raise RuntimeError("GLB export failed")
    scene.camera = main_cam
    scene.render.filepath = "//cover.png"
    bpy.ops.wm.save_as_mainfile(filepath=str(out/"scene.blend"))
    for cam, filename in [(main_cam, "cover.png"), (detail_cam, "detail.png")]:
        scene.camera = cam
        scene.render.filepath = str(out/filename)
        bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    main()
