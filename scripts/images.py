#!/usr/bin/env python3
"""Generate responsive, modern-format images and print markup for them.

    images.py optimize [--src images] [--out public/img] [--force]
    images.py snippet NAME [--alt TEXT] [--sizes 100vw]

Every image in --src becomes AVIF and WebP variants at several widths in --out,
plus a manifest.json holding each image's size, dominant color and a tiny
blurred placeholder that the markup inlines while the real image loads.
"""

import argparse
import base64
import io
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from html import escape
from pathlib import Path

from PIL import Image, ImageFilter, ImageOps

WIDTHS = (480, 960, 1600, 2400)
FORMATS = {"avif": {"quality": 55}, "webp": {"quality": 78, "method": 6}}
SOURCE_SUFFIXES = {".jpg", ".jpeg", ".png", ".webp", ".avif", ".tif", ".tiff"}
PLACEHOLDER_WIDTH = 16
MANIFEST = "manifest.json"


def target_widths(width):
    return [w for w in WIDTHS if w < width] + [min(width, WIDTHS[-1])]


def load(path):
    image = ImageOps.exif_transpose(Image.open(path))
    has_alpha = image.mode in ("RGBA", "LA") or "transparency" in image.info
    return image.convert("RGBA" if has_alpha else "RGB")


def placeholder(image):
    height = max(1, round(PLACEHOLDER_WIDTH * image.height / image.width))
    tiny = image.resize((PLACEHOLDER_WIDTH, height), Image.Resampling.LANCZOS)
    tiny = tiny.filter(ImageFilter.GaussianBlur(1))

    buffer = io.BytesIO()
    tiny.save(buffer, "webp", quality=40)

    return "data:image/webp;base64," + base64.b64encode(buffer.getvalue()).decode()


def dominant_color(image):
    r, g, b = image.convert("RGB").resize((1, 1), Image.Resampling.BOX).getpixel((0, 0))
    return f"#{r:02x}{g:02x}{b:02x}"


def process(source, out, force):
    image = load(source)
    widths = target_widths(image.width)
    mtime = source.stat().st_mtime
    written = 0

    for width in widths:
        resized = None
        for fmt, options in FORMATS.items():
            target = out / f"{source.stem}-{width}.{fmt}"
            if not force and target.exists() and target.stat().st_mtime >= mtime:
                continue
            if resized is None:
                height = round(width * image.height / image.width)
                resized = image.resize((width, height), Image.Resampling.LANCZOS)
            resized.save(target, fmt, **options)
            written += 1

    entry = {
        "width": image.width,
        "height": image.height,
        "widths": widths,
        "color": dominant_color(image),
        "placeholder": placeholder(image),
    }
    return source.stem, entry, written


def optimize(args):
    src, out = Path(args.src), Path(args.out)
    sources = sorted(p for p in src.iterdir() if p.suffix.lower() in SOURCE_SUFFIXES)
    if not sources:
        sys.exit(f"No images found in {src}/")

    stems = [p.stem for p in sources]
    if duplicates := {s for s in stems if stems.count(s) > 1}:
        sys.exit(f"Images share a name: {', '.join(sorted(duplicates))}")

    out.mkdir(parents=True, exist_ok=True)
    manifest = {}
    with ProcessPoolExecutor() as pool:
        jobs = [pool.submit(process, p, out, args.force) for p in sources]
        for job in jobs:
            name, entry, written = job.result()
            manifest[name] = entry
            print(
                f"{name}: {entry['width']}x{entry['height']}, {written} files written"
            )

    # Remove variants of images that no longer exist in the source folder.
    for stale in out.glob("*-*.*"):
        if stale.suffix[1:] in FORMATS and stale.stem.rsplit("-", 1)[0] not in manifest:
            stale.unlink()
            print(f"removed {stale}")

    (out / MANIFEST).write_text(json.dumps(manifest, indent=2) + "\n")


def snippet(args):
    out = Path(args.out)
    manifest = json.loads((out / MANIFEST).read_text())

    if args.name not in manifest:
        sys.exit(f"Unknown image {args.name!r}. Run `just optimize` first?")

    entry = manifest[args.name]
    url = "/" + out.relative_to(args.site).as_posix()

    def srcset(fmt):
        return ", ".join(f"{url}/{args.name}-{w}.{fmt} {w}w" for w in entry["widths"])

    fallback = next((w for w in entry["widths"] if w >= 960), entry["widths"][-1])
    style = f"background-color:{entry['color']};background-image:url({entry['placeholder']})"

    print(
        f'<picture class="lazy-image" style="{style}">\n'
        f'    <source type="image/avif" srcset="{srcset("avif")}" sizes="{escape(args.sizes)}" />\n'
        f"    <img\n"
        f'        src="{url}/{args.name}-{fallback}.webp"\n'
        f'        srcset="{srcset("webp")}"\n'
        f'        sizes="{escape(args.sizes)}"\n'
        f'        width="{entry["width"]}"\n'
        f'        height="{entry["height"]}"\n'
        f'        alt="{escape(args.alt)}"\n'
        f'        loading="lazy"\n'
        f'        decoding="async"\n'
        f"    />\n"
        f"</picture>"
    )


def main():
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )

    parser.add_argument(
        "--out", default="public/img", help="output folder (default: public/img)"
    )
    parser.add_argument(
        "--site", default="public", help="folder served as the site root (default: public)"
    )
    commands = parser.add_subparsers(dest="command", required=True)

    optimize_parser = commands.add_parser("optimize", help="generate image variants")
    optimize_parser.add_argument(
        "--src", default="images", help="source folder (default: images)"
    )

    optimize_parser.add_argument(
        "--force", action="store_true", help="regenerate every file"
    )

    optimize_parser.set_defaults(run=optimize)

    snippet_parser = commands.add_parser("snippet", help="print <picture> markup")
    snippet_parser.add_argument("name", help="image file name without extension")
    snippet_parser.add_argument("--alt", default="", help="alt text")
    snippet_parser.add_argument("--sizes", default="100vw", help="sizes attribute")
    snippet_parser.set_defaults(run=snippet)

    args = parser.parse_args()
    args.run(args)


if __name__ == "__main__":
    main()
