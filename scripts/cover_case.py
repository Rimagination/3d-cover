"""Search local CoverLab cases without executing JS or opening full asset libraries."""
import argparse
import json
import os
from pathlib import Path

DEFAULT = Path("gallery")


def load(root):
    # Only the build's selected catalog. Never treat a batch, reserve or proof as the total.
    raw = (root / "catalog.js").read_text("utf-8-sig").strip()
    if not raw.startswith("window.covers ="):
        raise ValueError("Expected a CoverLab catalog.js")
    rows = json.loads(raw.split("=", 1)[1].rstrip(";"))
    ids = {p["id"] for p in rows}
    if len(ids) != len(rows):
        raise ValueError("Repeated ID in gallery catalog")
    return rows


def search(rows, query):
    q = query.casefold().strip()
    keys = ("id", "title", "journal", "date", "article", "url", "tags", "focus", "medium", "topic")
    # "Science" is a journal here, while the legacy ID "science" means a single study.
    exact = [p for p in rows if p["id"] == query.strip()]
    if exact:
        return exact
    if q in ("原创", "复刻"):
        return [p for p in rows if bool(p.get("original")) == (q == "原创")]
    journal = [p for p in rows if p.get("journal", "").casefold() == q]
    if journal:
        return journal
    def score(p):
        values = [str(p.get(k, "")).casefold() for k in keys]
        text = " ".join(values)
        if not all(t in text for t in q.split()):
            return 0
        return 3 if q in values else 2 if q in values[1] else 1
    return sorted(filter(score, rows), key=score, reverse=True)


def frame(p, root):
    from PIL import Image
    with Image.open(root / p["ref"]) as im:
        w, h = im.size
        if im.getexif().get(274, 1) in (5, 6, 7, 8):
            w, h = h, w
    # Legacy CoverLab crops are left/top/right/bottom in a 440-wide proof.
    fw, fh = p.get("frameSize") or (440, 440*h/w)
    if abs(fh*w/fw-h) > max(1, h*.001):
        raise ValueError("Crop needs manual registration")
    l, t, r, b = [round(a*s) for a, s in zip(p["region"], (w/fw, h/fh, w/fw, h/fh))]
    if not 0 <= l < r <= w or not 0 <= t < b <= h:
        raise ValueError("Check reference crop")
    return {"size": [w, h], "views": [{"title": p["focus"][:24], "region": [l, t, r, b]}]}


def detail(p, root):
    key = p["id"]
    fine = root / "expansion/fine.json"
    refined = fine.exists() and key in json.loads(fine.read_text("utf-8-sig"))
    result = {k: p[k] for k in ("id", "title", "journal", "date", "article", "url", "focus", "medium", "desc") if p.get(k)}
    for kind in ("ref", "cover", "art", "model", "detail"):
        if not p.get(kind):
            continue
        path = root / p[kind]
        if refined and kind in ("art", "cover"):
            path = root / "expansion/fine" / key / path.name
        result[kind] = str(path.relative_to(root)) if path.is_file() else None
    if p.get("region") and result.get("ref"):
        result["crop"] = frame(p, root)
    for sub in ("type2", "type"):
        path = root / "recheck" / sub / "before" / (key+".webp")
        if path.is_file():
            result["before"] = str(path.relative_to(root))
            break
    outlines = root / "recheck/type2/outlines" / (key+".json")
    if outlines.is_file():
        result["outlines"] = str(outlines.relative_to(root))
    return result


def abstract(p, root):
    path = root / "expansion" / p["id"] / "info.json"
    if path.is_file():
        info = json.loads(path.read_text("utf-8-sig"))
        if p.get("article") and p["article"] == info.get("paper") and info.get("abstract"):
            return info["abstract"]
    return "本地缺少与论文链接匹配的摘要，查原论文。"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("query", nargs="?", help="ID, title, keyword, DOI or journal and date")
    parser.add_argument("--gallery", type=Path, default=Path(os.getenv("COVERLAB_GALLERY", DEFAULT)))
    parser.add_argument("--abstract", action="store_true")
    parser.add_argument("--views", type=Path, help="Create a new views.json using this case's reference framing")
    parser.add_argument("--count", action="store_true")
    args = parser.parse_args()
    try:
        root = args.gallery.resolve()
        rows = load(root)
        if args.count:
            studies = [p for p in rows if not p.get("original")]
            issues = {(p["journal"], p["date"]) for p in studies}
            print(f"本地入选复刻 {len(studies)}，原创 {len(rows)-len(studies)}，合计 {len(rows)}")
            if len(issues) != len(studies):
                print("同刊同日存在多张，按卷期核对后再报刊期数。")
            return
        if not args.query:
            parser.error("Pass a query or --count")
        hits = search(rows, args.query)
        if len(hits) != 1:
            print(f"匹配 {len(hits)} 项，使用准确 ID 查看" if hits else "未找到匹配，可改用题名关键词或 DOI。")
            for p in hits[:4]:
                print(p["id"], p["title"], p.get("journal", ""), p.get("date", ""))
            return
        p = hits[0]
        data = detail(p, root)
        print(root)
        print(json.dumps(data, ensure_ascii=False, separators=(",", ":")))
        if args.abstract:
            print(abstract(p, root))
        if args.views:
            if not data.get("crop") or args.views.suffix.lower() != ".json":
                parser.error("Need a case with a crop and a new .json file")
            with args.views.open("x", encoding="utf-8") as f:
                json.dump(data["crop"], f, ensure_ascii=False)
    except (OSError, ValueError, KeyError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
