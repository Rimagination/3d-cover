"""Measure isolated printed lines and optionally write a transparent vector type layer.

Boxes are [left top right bottom) in the reference's native pixels. Keep adjacent
artwork outside the box. This measures visible ink, not a font name or baseline.
"""
import argparse
from pathlib import Path

import cv2 as cv
import numpy as np

from compare_cover import read_image


def plate(image, box, size, dark, cutoff, min_area):
    w, h = size
    x, y, r, b = box
    if not (0 <= x < r <= w and 0 <= y < b <= h):
        raise ValueError(f"Invalid box {box} in {w}x{h}")
    if abs(image.height-image.width*h/w) > max(1, .001*image.height):
        raise ValueError("Check framing. Aspect ratios differ.")
    # Resample only the text box, with the same pixel-centre convention on both pages.
    sx, sy = image.width/w, image.height/h
    crop = image.resize((r-x, b-y), box=(x*sx, y*sy, r*sx, b*sy))
    pix = np.asarray(crop)
    channel = 255-pix.max(axis=2) if dark else pix.min(axis=2)
    k = 4 if channel.size < 1_500_000 else 2
    u = cv.resize(channel, None, fx=k, fy=k, interpolation=cv.INTER_CUBIC)
    if cutoff is None:
        cutoff, _ = cv.threshold(channel, 0, 255, cv.THRESH_BINARY+cv.THRESH_OTSU)
    components, tree = cv.findContours(np.uint8(u > cutoff), cv.RETR_CCOMP, cv.CHAIN_APPROX_SIMPLE)
    glyphs = []
    mask = np.zeros_like(u)
    # RETR_CCOMP keeps counters (e.g. both holes of B) with their outer contour.
    for i, c in enumerate(components):
        if tree[0, i, 3] >= 0 or cv.contourArea(c) < min_area*k*k:
            continue
        loops = [c]
        j = tree[0, i, 2]
        while j >= 0:
            loops.append(components[j])
            j = tree[0, j, 0]
        paths = []
        for loop in loops:
            # Bound the approximation error in units of original ink pixels.
            points = cv.approxPolyDP(loop, .21*k, True)[:, 0]
            if len(points) >= 3:
                paths.append(points)
        if paths:
            cv.fillPoly(mask, paths, 1)
            glyphs.append([(a+.5)/k+[x, y] for a in paths])
    if not glyphs:
        raise ValueError(f"No isolated ink in {box}. Check polarity, level and minimum area.")
    l, t, width, height = cv.boundingRect(mask)
    touches = l == 0 or t == 0 or l+width == u.shape[1] or t+height == u.shape[0]
    bounds = np.array([x+l/k, y+t/k, width/k, height/k])
    return glyphs, mask, bounds, touches, int(cutoff)


def fmt(values):
    return " ".join(f"{n:g}" for n in values)


def svg_group(index, glyphs):
    yield f'  <g id="line-{index}">'
    for loops in glyphs:
        paths = ["M"+"L".join(f"{x:g},{y:g}" for x, y in loop)+"Z" for loop in loops]
        yield '    <path d="'+"".join(paths)+'"/>'
    yield "  </g>"


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("reference", type=Path)
    cli.add_argument("--box", type=int, nargs=4, required=True, action="append",
                     metavar=("L", "T", "R", "B"), help="One per line, leaving a blank margin")
    cli.add_argument("--compare", type=Path, help="Current lettered artwork in the same framing")
    cli.add_argument("--dark", action="store_true", help="Dark type on a pale background")
    cli.add_argument("--level", type=int, help="0..254, larger isolates stronger ink (default Otsu per box)")
    cli.add_argument("--min-area", type=float, default=1, help="Ignore smaller specks in reference px squared")
    cli.add_argument("--svg", type=Path, help="New standalone vector layer, never embeds image data")
    args = cli.parse_args()
    if args.min_area < 0 or (args.level is not None and not 0 <= args.level <= 254):
        cli.error("Expected nonnegative area and threshold 0..254")
    try:
        ref = read_image(args.reference)
        test = read_image(args.compare) if args.compare else None
        w, h = ref.size
        color = "#000" if args.dark else "#fff"
        lines = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" fill="{color}" fill-rule="evenodd">']
        clipped = False
        print("原刊 x y 宽 高（px） | Δ=当前减原刊，依次为左、上、宽、高。重叠率仅指本框墨迹。")
        for i, box in enumerate(args.box, 1):
            glyphs, mask, bounds, border, level = plate(ref, box, ref.size, args.dark, args.level, args.min_area)
            clipped |= border
            if args.svg:
                lines.extend(svg_group(i, glyphs))
            msg = f"{i} [{fmt(bounds)}] 阈值 {level}" + (" 原刊触边" if border else "")
            if test:
                try:
                    _, other, measured, edge, _ = plate(test, box, ref.size, args.dark, level, args.min_area)
                    iou = cv.countNonZero(mask & other)/cv.countNonZero(mask | other)
                    msg += f" | Δ [{fmt(measured-bounds)}] {iou:.1%}" + (" 当前触边" if edge else "")
                except ValueError as exc:
                    if "No isolated ink" not in str(exc):
                        raise
                    msg += " | 当前框无可测墨迹"
            print(msg)
        if args.svg:
            if clipped:
                cli.error("Ink touches a reference box edge. Leave a margin or exclude artwork before exporting.")
            if args.svg.suffix.lower() != ".svg":
                cli.error("Choose a new .svg file")
            with args.svg.open("x", encoding="utf-8") as f:
                f.write("\n".join(lines+["</svg>", ""]))
    except (OSError, ValueError, cv.error) as exc:
        cli.error(str(exc))


if __name__ == "__main__":
    main()
