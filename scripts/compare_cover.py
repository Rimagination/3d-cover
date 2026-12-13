"""Compare a reference, optional prior render and current render in the same framing."""
import argparse
import json
from math import hypot
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFont, ImageOps, ImageStat


def read_image(path):
    # inspect_match already decoded and oriented the plates. Board drawing is read-only.
    if isinstance(path, Image.Image):
        return path
    with Image.open(path) as img:
        return ImageOps.exif_transpose(img).convert("RGB")


def labels(size, three=False):
    for name in ("msyhbd.ttc", "PingFang.ttc", "NotoSansCJK-Regular.ttc"):
        try:
            titles = ("原刊参考", "旧版", "新版") if three else ("原刊参考", "三维重建")
            return ImageFont.truetype(name, size), titles
        except OSError:
            continue
    try:
        face = ImageFont.truetype("DejaVuSans.ttf", size)
    except OSError:
        face = ImageFont.load_default()
    return face, (("Reference", "Previous", "Current") if three else ("Reference", "3D render"))


def sample_line(image, start, end, count):
    """Bilinear samples at normalized pixel centres, before labels and resizing."""
    x, y = start
    dx, dy = ((end[0]-x)/(count-1), (end[1]-y)/(count-1))
    transform = (dx*image.width, 0, (x-dx/2)*image.width,
                 dy*image.height, 0, (y-dy/2)*image.height)
    # Interpolate in float so reversing the line does not truncate half the
    # samples one level lower because of floating-point roundoff.
    strip = image.convert("L").convert("F").transform(
        (count, 1), Image.Transform.AFFINE, transform, Image.Resampling.BILINEAR)
    return [round(strip.getpixel((i, 0))) for i in range(count)]


def plot_profiles(draw, box, curves, colors, font):
    left, top, right, bottom = box
    for level in (0, 64, 128, 192, 255):
        y = round(bottom - (bottom-top)*level/255)
        draw.line((left, y, right, y), fill="#c4ceca")
        draw.text((left-6, y), str(level), font=font, anchor="rm", fill="#405250")
    for values, color in zip(curves, colors):
        points = [(left+i*(right-left)/(len(values)-1), bottom-v*(bottom-top)/255)
                  for i, v in enumerate(values)]
        draw.line(points, fill=color, width=max(2, (right-left)//460), joint="curve")
    for x, label in ((left, "A"), (right, "B")):
        draw.text((x, bottom+6), label, font=font, anchor="mt", fill="#142632")
    draw.text(((left+right)//2, bottom+6), "8-bit grayscale", font=font,
              anchor="mt", fill="#405250")


def make_board(reference, render, width=None, region=None, *, headings=None, measure=False,
               previous=None, profile=None, views=None):
    images = [read_image(reference)]
    if previous is not None:
        images.append(read_image(previous))
    images.append(read_image(render))
    if views is None:
        return compare_row(images, width, region, headings, measure, profile)
    if region is not None or profile is not None or measure:
        raise ValueError("Use --views alone. Set region and optional profile inside each view.")
    plan = json.loads(Path(views).read_text(encoding="utf-8-sig"))
    if not isinstance(plan, dict) or plan.get("size") != list(images[0].size):
        raise ValueError(f"Check the reference framing. Expected size {list(images[0].size)} in --views.")
    entries = plan.get("views")
    if not isinstance(entries, list) or not entries:
        raise ValueError("Provide at least one named view in the views list")
    width = 400 if width is None else width
    if width < 160:
        raise ValueError("Use --width 160 or larger for multiple views")
    rows = [("", compare_row(images, width, None, headings, False, None))]
    font, _ = labels(max(14, min(36, width//21)))
    margin = max(6, width//28)
    for i, entry in enumerate(entries, 1):
        if not isinstance(entry, dict) or not isinstance(entry.get("title"), str) or not entry["title"].strip():
            raise ValueError(f"View {i} needs a title")
        title = f"{i:02d}   {entry['title'].strip()}"
        if font.getlength(title) > rows[0][1].width - 2*margin:
            raise ValueError(f"Shorten title {i} or increase --width")
        for key in ("region", "profile"):
            if key == "profile" and key not in entry:
                continue
            coords = entry.get(key)
            if not isinstance(coords, list) or len(coords) != 4 or any(type(v) is not int for v in coords):
                raise ValueError(f"View {i} needs four integer coordinates in {key}")
        try:
            row = compare_row(images, width, entry["region"], headings, False, entry.get("profile"))
        except ValueError as exc:
            raise ValueError(f"View {i}: {exc}") from exc
        rows.append((title, row))
    band = font.size + margin*2
    height = sum(row.height for _, row in rows) + band*len(entries)
    board = Image.new("RGB", (rows[0][1].width, height), "#142632")
    draw = ImageDraw.Draw(board)
    y = 0
    for title, row in rows:
        if title:
            draw.text((margin, y+band//2), title, font=font, fill="#ffffff", anchor="lm")
            y += band
        board.paste(row, (0, y))
        y += row.height
    return board


def compare_row(images, width, region, headings, measure, profile):
    w, h = images[0].size
    if measure and any(im.size != (w, h) for im in images):
        raise ValueError("RGB MAE requires identical input dimensions. Render both at the target size.")
    if region or profile:
        l, t, r, b = region or (0, 0, w, h)
        if not (0 <= l < r <= w and 0 <= t < b <= h):
            raise ValueError(f"Region must lie inside the {w} x {h} reference")
        for im in images[1:]:
            # Journals and renderers can round a scaled page height differently.
            if abs(im.height - im.width * h / w) > max(1, .001*im.height):
                raise ValueError("Matched crops require the same aspect ratio. Align the cameras first.")
        if profile:
            x0, y0, x1, y1 = profile
            if not (l <= x0 < r and l <= x1 < r and t <= y0 < b and t <= y1 < b):
                raise ValueError("Both profile endpoints must be inside the displayed region")
            start, end = ((x0+.5)/w, (y0+.5)/h), ((x1+.5)/w, (y1+.5)/h)
            distance = min(hypot((x1-x0)*im.width/w, (y1-y0)*im.height/h) for im in images)
            if distance < 1:
                raise ValueError("Choose a longer profile line with distinct endpoints")
            count = min(4096, round(distance)+1)
            curves = [sample_line(im, start, end, count) for im in images]
        if region:
            images = [im.crop((l*im.width/w, t*im.height/h, r*im.width/w, b*im.height/h))
                      for im in images]
            if any(min(im.size) == 0 for im in images):
                raise ValueError("The selected region is smaller than a render pixel")
    original = images[0]
    if measure:
        for i, im in enumerate(images[1:], 1):
            means = ImageStat.Stat(ImageChops.difference(original, im)).mean
            prefix = f"Column {i+1} vs 1: " if len(images) == 3 else ""
            print(f"{prefix}RGB MAE (8-bit, {original.width} x {original.height}): {sum(means) / 3:.4f}")
    if width is None:
        width = min(original.width, 1100)
        if profile:
            width = max(width, 300)
    if width < 1:
        raise ValueError("Width must be positive")
    if profile and width < 160:
        raise ValueError("Omit --width or set it to at least 160 for a readable profile")
    height = max(1, round(width * original.height / original.width))
    padding = max(6, width//28)
    size = max(12, min(width//18, 42))
    font, titles = labels(size, len(images) == 3)
    if headings:
        if len(headings) != len(images):
            raise ValueError("Provide one heading per column in display order")
        titles = headings
        if any(font.getlength(title) > width for title in titles):
            raise ValueError("Use shorter headings or increase --width")
    band = size + padding*2
    board_width = len(images)*(width+padding)+padding
    base = height+band+padding
    extra = 6*size+3*padding if profile else 0
    board = Image.new("RGB", (board_width, base+extra), "#eff1ef")
    draw = ImageDraw.Draw(board)
    colors = ("#243b53", "#ba531e", "#007f74") if len(images) == 3 else ("#243b53", "#007f74")
    if profile:
        small, _ = labels(max(11, round(size*.68)))
    for i, img in enumerate(images):
        left = padding + i*(width+padding)
        draw.text((left, padding//2), titles[i], font=font, fill=colors[i] if profile else "#142632")
        tile = ImageOps.contain(img, (width, height), Image.Resampling.LANCZOS)
        x, y = left+(width-tile.width)//2, band+(height-tile.height)//2
        board.paste(tile, (x, y))
        if profile:
            draw.line((left, band-4, left+width-1, band-4), fill=colors[i], width=3)
            for label, px, py in (("A", x0, y0), ("B", x1, y1)):
                u = x + (px-l+.5)*tile.width/(r-l)
                v = y + (py-t+.5)*tile.height/(b-t)
                draw.ellipse((u-3, v-3, u+3, v+3), fill="white", outline="#142632")
                draw.text((u, v+5 if v < y+height/2 else v-5), label,
                          anchor="mt" if v < y+height/2 else "mb", font=small,
                          fill="white", stroke_width=1, stroke_fill="#142632")
    if profile:
        plot_profiles(draw, (padding+2*size, base+padding, board_width-padding-size,
                             base+padding+5*size), curves, colors, small)
    return board


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reference", type=Path)
    parser.add_argument("render", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--width", type=int, help="Displayed width of each image")
    parser.add_argument("--previous", type=Path, help="Insert an earlier render between reference and current")
    parser.add_argument("--views", type=Path, help="Full page and fixed detail rows from a JSON file with size and views")
    parser.add_argument("--profile", nargs=4, type=int, metavar=("AX","AY","BX","BY"),
                        help="Compare 8-bit grayscale along A to B in original reference pixels")
    parser.add_argument("--labels", nargs="+", metavar="TITLE",
                        help="Custom headings, e.g. Mitsuba Three.js")
    parser.add_argument("--rgb-mae", action="store_true",
                        help="Report mean absolute channel difference before display resizing")
    parser.add_argument("--region", nargs=4, type=int, metavar=("LEFT","TOP","RIGHT","BOTTOM"),
                        help="Corresponding region in reference pixels, origin at top left")
    args = parser.parse_args()
    if any(args.output.resolve() == p.resolve() for p in (args.reference, args.render, args.previous, args.views) if p):
        parser.error("Choose a separate output file to preserve the inputs")
    try:
        board = make_board(args.reference, args.render, args.width, args.region,
                           headings=args.labels, measure=args.rgb_mae,
                           previous=args.previous, profile=args.profile, views=args.views)
        args.output.parent.mkdir(parents=True, exist_ok=True)
        board.save(args.output)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
