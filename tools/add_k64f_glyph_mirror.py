#!/usr/bin/env python3
"""Add a K64F glyph that is the horizontal mirror of an existing one.

    python tools/add_k64f_glyph_mirror.py 25BA 25C4
        Adds U+25C4 to src/komm64Fantasy.ttf (or --font PATH): the outline of
        U+25BA mirrored inside the same advance width, in every Unicode cmap
        subtable that has U+25BA. Then re-bake the K64F files (README.md).

    python tools/add_k64f_glyph_mirror.py 25BA 25C4 --bmfont game/komm64Fantasy_v1.37_16px_bitmap_x2w.fnt
        Adds it to a finished BMFont instead, in the free cell after the last
        glyph. Only for the legacy root copy: gen_font.py now clips ink that
        leaves the advance, so a re-bake would change its U+0416.

Nothing else in the font changes. Check with tools/check_glyph_mirror.py.
"""
from __future__ import annotations

import argparse
import copy
import re
from pathlib import Path

from fontTools.agl import UV2AGL
from fontTools.ttLib import TTFont
from fontTools.ttLib.tables._g_l_y_f import GlyphCoordinates
from PIL import Image, ImageOps

ROOT = Path(__file__).resolve().parents[1]
MASTER = ROOT / "src" / "komm64Fantasy.ttf"


def mirror_glyph(glyph, advance: int):
    """x -> advance - x, with each contour's points reversed so its direction stays valid."""
    points = list(zip(glyph.coordinates, glyph.flags))
    mirrored, start = [], 0
    for end in glyph.endPtsOfContours:
        contour = points[start : end + 1]
        mirrored += [contour[0], *reversed(contour[1:])]
        start = end + 1
    out = copy.deepcopy(glyph)
    out.coordinates = GlyphCoordinates([(advance - x, y) for (x, y), _ in mirrored])
    out.flags = bytearray(flag for _, flag in mirrored)
    return out


def add_to_ttf(path: Path, source: int, target: int) -> str:
    font = TTFont(path, recalcTimestamp=False)
    tables = [t for t in font["cmap"].tables if t.isUnicode() and source in t.cmap]
    if not tables:
        raise SystemExit(f"U+{source:04X} is not in {path.name}")
    if any(target in t.cmap for t in tables):
        raise SystemExit(f"U+{target:04X} is already in {path.name}")
    source_name = tables[0].cmap[source]
    name = UV2AGL.get(target, f"uni{target:04X}")
    if name in font.getGlyphOrder():
        raise SystemExit(f"glyph {name} already exists in {path.name}")

    glyf, hmtx = font["glyf"], font["hmtx"]
    advance = hmtx[source_name][0]
    if glyf[source_name].numberOfContours <= 0:
        raise SystemExit(f"{source_name} has no outline of its own")
    glyph = mirror_glyph(glyf[source_name], advance)
    dot = font["head"].unitsPerEm // 16
    if any(value % dot for point in glyph.coordinates for value in point):
        raise SystemExit(f"{name} would leave the {dot}-unit dot grid")
    glyf[name] = glyph
    glyph.recalcBounds(glyf)
    hmtx[name] = (advance, glyph.xMin)
    for table in tables:
        table.cmap[target] = name
    font.save(path)
    return name


def add_to_bmfont(path: Path, source: int, target: int) -> str:
    text = path.read_text(encoding="utf-8")
    chars = {
        int(line["id"]): {key: int(value) for key, value in line.items()}
        for line in (dict(re.findall(r"(\w+)=(\S+)", row)) for row in re.findall(r"^char (.+)$", text, re.M))
    }
    if source not in chars or target in chars:
        raise SystemExit(f"{path.name} needs U+{source:04X} and must not have U+{target:04X}")
    char = chars[source]
    x, y, width, height = (char[key] for key in ("x", "y", "width", "height"))
    last = max(chars.values(), key=lambda c: (c["y"], c["x"]))
    new_x, new_y = last["x"] + last["width"], last["y"]

    page_path = path.with_name(re.search(r'file="([^"]+)"', text).group(1))
    page = Image.open(page_path)
    cell = (new_x, new_y, new_x + width, new_y + height)
    if cell[2] > page.width or cell[3] > page.height or page.crop(cell).getchannel("A").getbbox():
        raise SystemExit(f"no free cell after the last glyph of {page_path.name}")
    page.paste(ImageOps.mirror(page.crop((x, y, x + width, y + height))), cell)

    new = {**char, "id": target, "x": new_x, "y": new_y, "xoffset": char["xadvance"] - char["xoffset"] - width}
    row = "char " + " ".join(f"{key}={value}" for key, value in new.items()) + "\n"
    after = max(code for code in chars if code < target)
    text = re.sub(rf"^char id={after} .*\n", lambda m: m.group(0) + row, text, flags=re.M)
    text = text.replace(f"chars count={len(chars)}\n", f"chars count={len(chars) + 1}\n")
    page.save(page_path)
    path.write_text(text, encoding="utf-8", newline="\n")
    return f"cell {new_x},{new_y}"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("source", type=lambda s: int(s, 16), help="code point to mirror (hex)")
    parser.add_argument("target", type=lambda s: int(s, 16), help="code point to add (hex)")
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--font", type=Path, default=MASTER, help="master TTF (default: src/komm64Fantasy.ttf)")
    group.add_argument("--bmfont", type=Path, help="add to this .fnt and its page instead of a TTF")
    args = parser.parse_args()
    path = args.bmfont or args.font
    added = (add_to_bmfont if args.bmfont else add_to_ttf)(path, args.source, args.target)
    print(f"{path.name}: added U+{args.target:04X} ({added}), mirror of U+{args.source:04X}")


if __name__ == "__main__":
    main()
