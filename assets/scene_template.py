"""Small editable optical assembly, with illustrative dimensions."""

from math import pi

import numpy as np

from cover_geometry import Scene, Surface, View


def build_scene():
    view = View(
        eye=(4.3, -7.5, 5.5),
        target=(0., 0., 1.25),
        fov=29,
        environment=(.14, .19, .24),
        lights=(
            ((-4., -4., 7.), (4., 5.), (11., 13., 16.)),
            ((5., 3., 7.), (3., 3.), (9., 12., 17.)),
        ),
        ground="d9ded9",
        ground_z=-.13,
        bloom=.16,
    )
    surfaces = {
        "base": Surface("30495e", metal=.52, roughness=.31, coat=.30),
        "carrier": Surface("e9bb7e", metal=.59, roughness=.27),
        "optic": Surface("65c9cf", ior=1.47, roughness=.14),
        "trace": Surface("ff9654", roughness=.22, emit=1.7),
    }
    scene = Scene(view, surfaces)
    scene.box("Base", "base", (0., 0., 0.), (3.5, 3.1, .24))
    scene.box("Layer with four posts", "carrier", (0., 0., .78), (2.75, 2.5, .14))
    for x in (-.92, .92):
        for y in (-.91, .91):
            scene.path("Support posts", "carrier", [(x, y, .10), (x, y, .71)], .078, sides=12)
    scene.ball("Optical dome", "optic", (0., 0., 1.54), (.83, .83, .72), detail=4)
    t = np.linspace(0., 4*pi, 85)
    route = np.column_stack((1.02*np.cos(t), 1.02*np.sin(t), .91 + .088*t))
    scene.path("Light guide", "trace", route, .034, sides=9)
    return scene
