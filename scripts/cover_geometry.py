"""Scene geometry shared by the journal-cover studies. World Z is up."""

from dataclasses import dataclass
from pathlib import Path
from tempfile import TemporaryDirectory
import subprocess

import numpy as np
import trimesh as tm
from trimesh.visual import TextureVisuals
from trimesh.visual.material import PBRMaterial


Y_UP = tm.transformations.rotation_matrix(-np.pi / 2, (1, 0, 0))


@dataclass(frozen=True)
class Surface:
    color: str
    metal: float = 0
    roughness: float = .36
    ior: float = 0
    emit: float = 0
    coat: float = 0
    flat: bool = False

    def srgb(self):
        return np.array(list(bytes.fromhex(self.color))) / 255

    def linear(self):
        srgb = self.srgb()
        return np.where(srgb <= .04045, srgb / 12.92, ((srgb + .055) / 1.055) ** 2.4)


@dataclass(frozen=True)
class View:
    eye: tuple
    target: tuple
    fov: float
    environment: tuple
    lights: tuple
    ground: str = ""
    ground_z: float = 0
    aperture: float = 0
    exposure: float = 1
    bloom: float = .25
    ortho_width: float = 0  # Full horizontal span in scene units. Zero keeps perspective.


class Scene:
    def __init__(self, view, surfaces):
        self.view = view
        self.surfaces = surfaces
        self.parts = []

    def add(self, name, material, mesh):
        self.parts.append((name, material, mesh))

    def ball(self, name, material, center, radii, detail=2, rotate=0):
        mesh = tm.creation.icosphere(subdivisions=detail)
        mesh.apply_scale(np.broadcast_to(radii, (3,)))
        if rotate:
            mesh.apply_transform(tm.transformations.rotation_matrix(rotate, (0, 0, 1)))
        mesh.apply_translation(center)
        self.add(name, material, mesh)

    def path(self, name, material, points, radius, sides=8):
        self.add(name, material, tube(points, radius, sides))

    def box(self, name, material, center, size, angle=0):
        mesh = tm.creation.box(extents=size)
        mesh.apply_transform(tm.transformations.rotation_matrix(angle, (0, 0, 1)))
        mesh.apply_translation(center)
        self.add(name, material, mesh)

    def glb(self, path):
        export = tm.Scene()
        # Merge repeated pieces with a shared label and material. Shapes of
        # interest, such as plate layers and individual flowers, stay selectable.
        groups = {}
        for name, key, mesh in self.parts:
            groups.setdefault((name, key), []).append(mesh)
        for (name, key), pieces in groups.items():
            mesh = tm.util.concatenate(pieces)
            surface = self.surfaces[key]
            rgba = [*bytes.fromhex(surface.color), 170 if surface.ior else 255]
            mesh.visual = TextureVisuals(material=PBRMaterial(
                name=key, baseColorFactor=rgba, metallicFactor=surface.metal,
                roughnessFactor=surface.roughness, alphaMode="BLEND" if surface.ior else "OPAQUE",
                emissiveFactor=surface.linear().clip(0, 1) if surface.emit else None,
                doubleSided=True,
            ))
            mesh.apply_transform(Y_UP)
            export.add_geometry(mesh, node_name=f"{name} / {key}")
        export.export(path)
        return len(export.geometry)


def sculta_parts(program, executable="sculta"):
    with TemporaryDirectory(prefix="cover-sculta-") as working:
        model = Path(working) / "parts.glb"
        subprocess.run(
            [executable, "eval", "--scene", "--strict", "--out", str(model), "-"],
            input=program, text=True, check=True, cwd=working, capture_output=True,
        )
        original = tm.load_scene(model, process=False)
        pieces = []
        for node in original.graph.nodes_geometry:
            transform, key = original.graph[node]
            mesh = original.geometry[key].copy()
            mesh.apply_transform(Y_UP.T @ transform)
            pieces.append((node, mesh.visual.material.name, mesh))
        return pieces


def unit(values, axis=-1):
    return values / np.maximum(np.linalg.norm(values, axis=axis, keepdims=True), 1e-10)


def curve(anchors, steps=30):
    """Cubic Bézier positions, including both endpoints."""
    a, b, c, d = np.asarray(anchors)
    q = np.linspace(0., 1., steps)[:, None]
    p = 1 - q
    return p**3 * a + 3 * p**2 * q * b + 3 * p * q**2 * c + q**3 * d


def tube(points, radius, sides=8):
    points = np.asarray(points)
    tangents = unit(np.gradient(points, axis=0))
    ref = np.identity(3)[np.argmin(np.abs(tangents[0]))]
    normal = unit(np.cross(tangents[0], ref))
    frames = []
    for tangent in tangents:
        normal = unit(normal - np.dot(normal, tangent) * tangent)
        frames.append((normal, np.cross(tangent, normal)))
    a, b = np.moveaxis(np.asarray(frames), 1, 0)
    angle = np.linspace(0, 2*np.pi, sides, endpoint=False)
    radii = np.broadcast_to(radius, (len(points),))
    offset = a[:, None] * np.cos(angle)[None, :, None] + b[:, None] * np.sin(angle)[None, :, None]
    vertices = (points[:, None] + radii[:, None, None] * offset).reshape(-1, 3)
    faces = []
    for i in range(len(points)-1):
        for j in range(sides):
            a = i*sides+j
            b = i*sides+(j+1) % sides
            faces.extend(((a,b,b+sides),(a,b+sides,a+sides)))
    vertices = np.vstack((vertices, points[[0,-1]]))
    for j in range(sides):
        nxt = (j+1) % sides
        last = (len(points)-1)*sides
        faces.extend(((len(vertices)-2,nxt,j),(len(vertices)-1,last+j,last+nxt)))
    mesh = tm.Trimesh(vertices, faces, process=False)
    if mesh.volume < 0:
        mesh.invert()
    return mesh


def panel(top, bottom):
    """Two same-shaped rectangular grids, joined into one solid shell."""
    n, m, _ = top.shape
    count = n*m
    faces = []
    for i in range(n-1):
        for j in range(m-1):
            a = i*m+j
            faces.extend(((a,a+1,a+m+1),(a,a+m+1,a+m),
                          (a+count,a+m+count+1,a+count+1),(a+count,a+m+count,a+m+count+1)))
    rim = [*range(m), *((i+1)*m-1 for i in range(1,n)), *range(count-2,(n-1)*m-1,-1),
           *(i*m for i in range(n-2,0,-1))]
    for a,b in zip(rim,rim[1:]+rim[:1]):
        faces.extend(((a,a+count,b+count),(a,b+count,b)))
    mesh = tm.Trimesh(np.concatenate((top.reshape(-1,3),bottom.reshape(-1,3))),faces,process=False)
    if mesh.volume < 0:
        mesh.invert()
    return mesh
