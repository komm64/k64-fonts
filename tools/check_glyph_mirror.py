#!/usr/bin/env python3
"""Check a mirrored glyph pair in every K64F file of game/ and web/.

    python tools/check_glyph_mirror.py [--against <git ref>] [25BA 25C4]

The second code point must render as the exact horizontal mirror of the first,
with the same advance. With --against, every code point of that ref must also
still render the same pixels and advance, on the same line box, and the only
new code point may be the mirrored one. Exits 1 on any difference.

Outline fonts are rendered at the size where one dot is one pixel (two for the
2x web faces): without hinting, and for WOFF2 also with its native hints, as
browsers may draw it.
"""
from __future__ import annotations

import argparse
import io
import re
import subprocess
import sys
import tarfile
from pathlib import Path, PurePosixPath

import freetype
import numpy as np
from fontTools.ttLib import woff2
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
K64F_FILE = re.compile(r"(game|web)/.*(k64f|fantasy).*\.(fnt|png|ttf|woff2)", re.I)
UNHINTED = (
    freetype.FT_LOAD_RENDER | freetype.FT_LOAD_TARGET_MONO | freetype.FT_LOAD_NO_HINTING | freetype.FT_LOAD_NO_AUTOHINT
)
HINTED = freetype.FT_LOAD_RENDER

# code point -> (advance, lit pixels as (x from the origin, y above the baseline))
Glyphs = dict[int, tuple[float, frozenset]]


def load(ref: str | None) -> dict[str, bytes]:
    """The K64F files (and BMFont pages) of the work tree or, in one git call, of a ref."""
    if not ref:
        paths = {p.relative_to(ROOT).as_posix(): p for d in ("game", "web") for p in (ROOT / d).rglob("*")}
        return {name: path.read_bytes() for name, path in paths.items() if K64F_FILE.fullmatch(name)}
    archive = subprocess.run(
        ["git", "-C", str(ROOT), "archive", "--format=tar", ref, "game", "web"], check=True, stdout=subprocess.PIPE
    ).stdout
    with tarfile.open(fileobj=io.BytesIO(archive)) as tar:
        return {m.name: tar.extractfile(m).read() for m in tar if m.isfile() and K64F_FILE.fullmatch(m.name)}


def pixels(ink: np.ndarray, left: int, top: int) -> frozenset:
    ys, xs = np.nonzero(ink)
    return frozenset(zip((xs + left).tolist(), (top - ys).tolist()))


def render_bmfont(name: str, files: dict[str, bytes]) -> tuple[tuple, Glyphs]:
    text = files[name].decode("utf-8")
    line_height, base = map(int, re.search(r"lineHeight=(\d+) base=(\d+)", text).groups())
    page_name = str(PurePosixPath(name).with_name(re.search(r'file="([^"]+)"', text).group(1)))
    page = np.asarray(Image.open(io.BytesIO(files[page_name])).convert("RGBA"))[:, :, 3] > 127
    glyphs = {}
    for row in re.findall(r"^char (.+)$", text, re.M):
        c = {key: int(value) for key, value in re.findall(r"(\w+)=(\S+)", row)}
        ink = page[c["y"] : c["y"] + c["height"], c["x"] : c["x"] + c["width"]]
        glyphs[c["id"]] = (c["xadvance"], pixels(ink, c["xoffset"], base - c["yoffset"]))
    return (base, line_height - base), glyphs


def render_outlines(data: bytes, flags: int) -> tuple[tuple, Glyphs]:
    face = freetype.Face(io.BytesIO(data))
    # A dot is 64 units in the 1024/2048 em faces and 100 units in the 1200/1600 em ones.
    face.set_pixel_sizes(0, face.units_per_EM // (64 if face.units_per_EM % 100 else 100))
    glyphs = {}
    for code, index in face.get_chars():
        if not index:  # freetype-py ends the list with a (0, 0) entry
            continue
        face.load_glyph(index, flags)
        slot, bitmap = face.glyph, face.glyph.bitmap
        ink = np.array(bitmap.buffer, dtype=np.uint8).reshape(bitmap.rows, -1) if bitmap.rows else np.zeros((0, 0))
        if bitmap.pixel_mode == freetype.FT_PIXEL_MODE_MONO and bitmap.rows:
            ink = np.unpackbits(ink, axis=1)[:, : bitmap.width]
        else:
            ink = ink[:, : bitmap.width] > 127
        glyphs[code] = (slot.advance.x / 64, pixels(ink, slot.bitmap_left, slot.bitmap_top))
    return (face.ascender, face.descender, face.units_per_EM), glyphs


def renderings(name: str, files: dict[str, bytes]) -> dict[str, tuple[tuple, Glyphs]]:
    if name.endswith(".fnt"):
        return {"bitmap": render_bmfont(name, files)}
    data = files[name]
    if name.endswith(".ttf"):
        return {"unhinted": render_outlines(data, UNHINTED)}
    ttf = io.BytesIO()
    woff2.decompress(io.BytesIO(data), ttf)
    return {
        "unhinted": render_outlines(ttf.getvalue(), UNHINTED),
        "hinted": render_outlines(ttf.getvalue(), HINTED),
    }


def codes(values) -> str:
    values = sorted(values)
    return ", ".join(f"U+{code:04X}" for code in values[:8]) + (f" (+{len(values) - 8})" if len(values) > 8 else "")


def check_mirror(glyphs: Glyphs, source: int, target: int) -> list[str]:
    missing = [code for code in (source, target) if code not in glyphs]
    if missing:
        return [f"{codes(missing)} missing"]
    (advance, ink), (target_advance, target_ink) = glyphs[source], glyphs[target]
    problems = []
    if not ink:
        problems.append(f"{codes([source])} is blank")
    if advance != target_advance:
        problems.append(f"advance {target_advance:g}, expected {advance:g}")
    if target_ink != {(advance - 1 - x, y) for x, y in ink}:
        problems.append(f"{codes([target])} is not the mirror of {codes([source])}")
    return problems


def check_against(new: tuple[tuple, Glyphs], old: tuple[tuple, Glyphs], target: int) -> list[str]:
    (new_box, new_glyphs), (old_box, old_glyphs) = new, old
    problems = []
    if new_box != old_box:
        problems.append(f"line box {new_box}, was {old_box}")
    if lost := old_glyphs.keys() - new_glyphs.keys():
        problems.append(f"lost {codes(lost)}")
    if extra := new_glyphs.keys() - old_glyphs.keys() - {target}:
        problems.append(f"unexpected new {codes(extra)}")
    if changed := [code for code in old_glyphs.keys() & new_glyphs.keys() if old_glyphs[code] != new_glyphs[code]]:
        problems.append(f"changed {codes(changed)}")
    return problems


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("source", nargs="?", type=lambda s: int(s, 16), default=0x25BA)
    parser.add_argument("target", nargs="?", type=lambda s: int(s, 16), default=0x25C4)
    parser.add_argument("--against", metavar="REF", help="git ref whose other glyphs must be unchanged")
    args = parser.parse_args()

    files = load(None)
    old_files = load(args.against) if args.against else {}
    failures = [f"{name}: missing, but in {args.against}" for name in sorted(old_files.keys() - files.keys())]
    fonts = sorted(name for name in files if not name.endswith(".png"))
    if not fonts:
        failures.append("no K64F files found")
    for name in fonts:
        new = renderings(name, files)
        old = renderings(name, old_files) if name in old_files else {}
        problems = []
        for mode, rendering in new.items():
            found = check_mirror(rendering[1], args.source, args.target)
            found += check_against(rendering, old[mode], args.target) if old else []
            problems += [f"{name} [{mode}]: {problem}" for problem in found]
        failures += problems
        compared = f", {len(next(iter(old.values()))[1])} glyphs as in {args.against}" if old else ""
        if not problems:
            print(f"PASS {name} ({'+'.join(new)}): mirror{compared}")
    for failure in failures:
        print(f"FAIL {failure}")
    print(f"{len(failures)} difference(s) in {len(fonts)} file(s)")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
