"""Optional studio lighting for aperture_array.sculta. Geometry stays in metres."""
from pathlib import Path

from cover_geometry import Scene, Surface, View, sculta_parts


def build_scene(detail=False):
    source = Path(__file__).with_name("aperture_array.sculta")
    parts = sculta_parts(source.read_text(encoding="utf-8"))
    width = next(mesh.extents[0] for name, _, mesh in parts if name == "frame")

    def relative(*coords):
        return tuple(float(v * width) for v in coords)

    view = View(
        eye=relative(.8, -2.25, 1.48) if detail else relative(1.25, -2.1, 2.30),
        target=relative(.13, -.21, .12) if detail else relative(0, 0, .05),
        fov=9 if detail else 27,
        environment=(.16, .21, .32),
        lights=(
            (relative(-.86, -.60, 1.45), relative(.64, 1.3), (8., 10., 14.)),
            (relative(.45, .82, .82), relative(.92, .14), (16., 10., 5.)),
            (relative(-.90, 1.1, .70), relative(.42, .85), (4., 9., 13.)),
        ),
        ground="14202e",
        ground_z=-.00001,
        bloom=.08,
    )
    scene = Scene(view, {
        "ceramic": Surface("193049", metal=.28, roughness=.32, coat=.18),
        "oxide": Surface("177787", metal=.37, roughness=.30),
        "gold": Surface("efac48", metal=.84, roughness=.21),
    })
    for name, key, mesh in parts:
        scene.add(name, key, mesh)
    return scene
