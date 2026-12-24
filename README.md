# k64-fonts

komm64 pixel font ecosystem — source TTFs + web-baked WOFF2s for CDN distribution.

## Preview

### 31-language locale specimens

These continuous sheets use the canonical `k64-locale` order: Esperanto first,
then Steam user share. Each language stays on one row; the sheets extend beyond
the physical monitor height so all 31 languages remain visible at native target
spacing. The labels are the canonical BCP 47 locale codes from
`k64-locale/LANGUAGES.md`.

#### 320x240 / 12px square-dot stack

![K64 320x240 31-language locale specimen](docs/locale-specimens/320x240-31-languages.png)

#### 640x240 / 2x tall-dot stack

![K64 640x240 31-language locale specimen](docs/locale-specimens/640x240-31-languages.png)

#### 640x480 / 16px square-dot stack

![K64 640x480 31-language locale specimen](docs/locale-specimens/640x480-31-languages.png)

Open the live browser sample:
https://komm64.github.io/k64-fonts/web/sample.html

The live sample compares K64F, J (Shinonome), CK (Unifont), Thai and Arabic
pixel fonts, smooth Thai alternate rendering, and scanline variants at the intended
`font-size: 32px` display size.

## Godot sample

Open this repository as a Godot project, or run:

```sh
godot --path .
```

The main scene is `godot/preview.tscn`. It renders the game fonts into a fixed
640x480 preview window with three switchable modes:

- `1`: draw into a 640x240 surface, then scale to 640x480.
- `2`: draw into a 320x240 surface, then scale to 640x480.
- `3`: draw directly into a 640x480 surface.

The 320x240 mode uses `game/320x240/k64-320-k64f-visual16-12px.fnt`, so K64F can
be rendered at `font-size: 12px` while keeping the visual 8x16 K64F size.

## Godot font stacks

Each target with game files has three ready-made stacks, generated from
`k64-locale.json` by `tools/godot_fonts.py stacks`:

| File | Stack |
|------|-------|
| `game/<target>/k64-<target>-default.tres` | `default` (CK before J) |
| `game/<target>/k64-<target>-ja.tres` | `ja` (J before CK) |
| `game/<target>/k64-<target>-zh-Hant.tres` | `zh-Hant` (Traditional Chinese: TC in place of ZH) |

A stack is a `FontVariation`: K64F is its base font and the other roles are its
`fallbacks`, in stack order. Use it as the font, at the target's game size:

```gdscript
theme.default_font = load("res://fonts/k64/k64-640x240-ja.tres")
theme.default_font_size = 16
```

### Copying a target into a game

```sh
python tools/godot_fonts.py sync 640x240 <game>/assets/fonts/k64
```

This copies the target's fonts (with BMFont page images), the stack `.tres`,
the license texts the fonts need and a `NOTICE.txt` into the folder, and writes
`.import` files that keep the fonts dot-sharp (no antialiasing, hinting,
subpixel positioning, system fallback or BMFont scaling). The `.tres` refer to
the fonts by relative path and no uid is written, so the folder can sit
anywhere in the game project. The folder belongs to the sync: re-running it
updates the files and removes ones that are no longer part of the target.

Rendering through the imported stack is pixel-identical to building the same
chain at runtime with `load_bitmap_font` / `load_dynamic_font`.

## Locale font stacks

`k64-locale.json` is the source-of-truth stack manifest.  The normal stack and
the Japanese stack use the same role set, but swap the Chinese/J priority; the
Traditional Chinese stack uses TC in place of ZH:

| Stack | Order |
|-------|-------|
| Default | K64F -> Arabic -> Thai -> ZH (WenQuanYi) -> CK (Unifont) -> J (Shinonome) |
| Japanese text | K64F -> Arabic -> Thai -> J (Shinonome) -> ZH (WenQuanYi) -> CK (Unifont) |
| Traditional Chinese text (`zh-Hant`) | K64F -> Arabic -> Thai -> TC (Taiwan forms) -> CK (Unifont) -> J (Shinonome) |

ZH (WenQuanYi Bitmap Song, a Song/Mincho-style face) exists only in the 320x240
set; the other targets have no ZH face, and their stacks skip it, so Chinese
falls to CK there. Where ZH is present, CK still covers Hangul and anything it
lacks.

TC exists in every target. At 320x240 it is ZH with Taiwan glyph forms. At
640x480 and 640x240 it is CK's CJK Unified Ideographs block (U+4E00-9FFF) with 964
hanzi redrawn from Unifont; kana, Hangul, punctuation and the rest of the `zh-Hant`
stack come from CK, so use it with CK, not on its own.

WenQuanYi's Traditional hanzi, and Unifont's hanzi (WenQuanYi's 16px glyphs), follow
mainland glyph conventions (for example 艹
drawn as one crossbar, 辶 with one bend). TC redraws those to the Taiwan (MOE)
standard forms, the forms a "Traditional Chinese" game localisation normally
means; use the `zh-Hant` stack for Traditional Chinese text and the default
stack for Simplified Chinese.

### Fallback rules

The browser (CSS `font-family`) and Godot (`Font.fallbacks`, the `fonts` list
of a k64-locale profile) both pick, per character, the first face in the chain
that has the glyph. The order above is what makes each script land in its own
face, so keep it exactly:

- **K64F always comes first.** It is the only role meant for Latin, digits and
  ASCII symbols, and it has no kana or Han, so those fall through to J/CK.
- **Never put J or CK first.** Both faces also contain ASCII, so a chain that
  starts with them silently renders all Latin text in Shinonome/Unifont instead
  of K64F. Arabic and Thai contain ASCII too; on the web they are limited with
  `unicode-range` (see the CSS below) so they can never take Latin glyphs.
- **Japanese text puts J before ZH/CK; everything else puts ZH/CK before J.** Han
  glyph shapes differ between Japanese and Chinese/Korean. On the web, set
  `<html lang="ja">` (or `:lang(ja)`) and use the Japanese stack; in Godot, use
  the `ja` stack in the locale's font profile.
- **Take every face of a chain from one target set** (`640x240` y2x, `320x240`,
  or `640x480`, as listed in `k64-locale.json` `targets.<target>.web` /
  `.game`). Each set aligns its roles to a shared baseline and row, so mixing
  sets (for example the 640x240 `y2x` J with the 640x480 K64F) produces
  mismatched glyph sizes and baselines on the same line.
- **Size on the target grid.** Use `fontSizePx` from `k64-locale.json` (or an
  integer multiple) and an integer-multiple row height. On the web the result
  is only dot-sharp when `font-size × devicePixelRatio` is also a whole multiple
  of the grid; at 125%/150% Windows scaling, either pick sizes that satisfy that
  or run the page at device scale 1 (e.g. Edge `--force-device-scale-factor=1`).

### Alignment rules

K64F is the reference face of every target, and `tools/align_targets.py` puts
the other roles on it after the bakes (run `tools/check_alignment.py` to verify;
it exits 1 on any violation):

| Rule | Applies to |
|------|------------|
| Same line box (ascent/descent) as K64F at the role size | all roles |
| Ideograph/kana ink centred on the middle of the K64F cap height (±0.5 row), and in the middle of the advance (±1px); the whole cell moves, so punctuation keeps its place | J, ZH, CK |
| Low consonants (ก) between x-height and cap height, tall ones (ป) at cap height (±1 row) | Thai |
| Alef (ا) at cap height (±1 row) | Arabic |
| Reference glyph ink inside the line box | all roles |

A target with `"alignment": {"skip": true}` in `k64-locale.json` is left as
baked.

Role sizes come from `k64-locale.json` (`fontSizePx`, `roleFontSizePx`,
`gameFontSizePx`, `roleGameFontSizePx`). The 640x240 Arabic face is drawn on a
20-row source and is used at 1.25x (40px web, 20px game); on the web, declare it
with `size-adjust: 125%` so it can sit in the same `font-family` chain.

## 320x240 / 12px font set

The 320x240 monitor target uses a separate 12px square-dot set under
`game/320x240/` and `web/320x240/`.  These files are intentionally separate
from the existing 640x240 Reecho `y1`/`y2x` fonts.

| File | Source | Notes |
|------|--------|-------|
| `k64-320-k64f-visual16-12px.fnt` + `_0.png` / `.woff2` | komm64Fantasy | 16px K64F outlines and advances scaled into the 12px target UPM, then baked to a folder-local BMFont page for the Godot sample. It keeps the visual 8x16 K64F size in the 12px target. |
| `k64-320-j-shinonome-mincho-12px.ttf` / `.woff2` | JF-Dot Shinonome Mincho 12px | The canonical 12px 1bpp strike is converted pixel-for-pixel into square outlines, which the game TTF and the Web woff2 share, so Godot (which does not draw embedded bitmaps by default) and browsers rasterize the same pixels instead of the smooth source outlines; minimal native hints suppress shape-changing auto-hinting. Both outputs use shared `ascent=12px / descent=4px` line metrics with the ideographic cell raised to 11px above / 1px below the roman baseline. |
| `k64-320-zh-wqy-song-12px.ttf` / `.woff2` | WenQuanYi Bitmap Song 12px | The Chinese face (Simplified, and Traditional with mainland glyph conventions; for Taiwan forms use TC). The source's dots (100 units on a 1500 em) become whole pixels at 12px by setting a 1200 em; no outline is changed. Hanzi are 11x11 with a 1px gap, 10px above / 1px below the roman baseline, which centres them on the K64F cap height. Covers GB2312, Big5 (both levels), the CJK Unified Ideographs block and Extension A. **GPL v2 with the font embedding exception** (`LICENSE/GPL-2.0-font-exception.txt`), kept in its own file. |
| `k64-320-tc-wqy-song-tw-12px.ttf` / `.woff2` | WenQuanYi Bitmap Song 12px + `src/wqy-tw-12px.txt` | The Traditional Chinese face: ZH with 977 hanzi redrawn to the Taiwan (MOE) standard forms (艹 as two 十, 辶 with two bends, 示 and 戶 as components, and the other Big5 common hanzi whose forms differ). Each line of `src/wqy-tw-12px.txt` replaces one glyph on the same 12px grid; every other glyph is the ZH glyph unchanged. **GPL v2 with the font embedding exception**, like ZH. |
| `k64-320-ck-unifont-12px.ttf` / `.woff2` | GNU Unifont 16px | 16px -> 12px conversion for the CK role (Hangul, and Chinese where ZH has no glyph), placed 11px above / 1px below the roman baseline inside the shared 12/4 line box. Hanzi and other full-width glyphs use `drop-bridge` on their 15 inked columns and keep Unifont's blank 16th column as a 1px gap, so running text does not touch; Hangul uses the counter-preserving `tools/ck12_joint.py` reduction. |
| `k64-320-thai-light-12px-mark16-max2.ttf` / `.woff2` | Noto Sans Thai Light | 12px base glyphs; Thai marks are rendered at 16px, aligned to the 12px mark position, then only colliding upper marks are raised by up to 2px. Mark offsets are snapped to the integer pixel grid; tone marks keep their 3-row shape and are biased 1px upward; a mark stacked on a vowel (กี้ ก้ำ) may rise up to 2px above the 12px ascent so it keeps a gap instead of merging. Marks over the tall stems of ป ฝ ฟ ฬ (`*.narrow`) are moved left until they clear the stem. |
| `k64-320-arabic-light-12px.ttf` / `.woff2` | Noto Sans Arabic Light | Direct 12px mono pixel render with Arabic shaping tables preserved. |

Distribution paths:

| Target | Files |
|--------|-------|
| Game / Godot / Reecho-style runtime | `game/320x240/*` |
| Web / CDN | `web/320x240/*.woff2` |

Use the 320x240 K64F/J/CK/Thai/Arabic fonts at `font-size: 12px` on a square-dot 320x240 surface. All five roles expose `ascent=12px / descent=4px` line metrics. The K64F wrapper keeps the same visual 8x16 glyph size that normal K64F has at `font-size: 16px`.
The root `k64-fantasy.woff2` still targets `font-size: 16px`; use the 320x240 wrapper for mixed 12px fallback stacks.
The 320x240 font assets stay binary (no intermediate colors). k64-fonts ships upright faces only: synthetic italics are the game's job, and a game that slants rendered text may antialias the result. For CJK emphasis, use emphasis dots set explicitly in the game's markup rather than italics.
The 640x240 game runtime fonts live under `game/640x240/`, including the K64F
BMFont page image. Legacy root copies remain for compatibility, and the
640x240 web `y2x` files remain in `web/`.

## 640x480 / 16px font set

The 640x480 monitor target uses a separate 16px square-dot set under
`game/640x480/` and `web/640x480/`.

| File | Source | Notes |
|------|--------|-------|
| `k64-640x480-j-shinonome-mincho-16px.ttf` / `.woff2` | JF-Dot Shinonome Mincho 16px | Native 16px 1bpp strike, placed 14px above / 2px below the roman baseline. The web face rebuilds the same strike as square outlines. Use a 16px row for the target layout. |
| `k64-640x480-ck-unifont-16px.ttf` / `.woff2` | GNU Unifont 16px | Native 16px square-dot outlines, placed 14px above / 2px below the same roman baseline as the Japanese face. Use a 16px row for the target layout. |
| `k64-640x480-tc-unifont-tw-16px.ttf` / `.woff2` | GNU Unifont 16px + `src/unifont-tw-16px.txt` | Traditional Chinese face: CK's CJK Unified Ideographs block with 964 hanzi redrawn to the Taiwan (MOE) standard forms, on CK's metrics and dot grid. Put it right before CK. **GPL v2 or later with the font embedding exception**, like its source. |
| `k64-640x480-k64f-tall-16px.fnt` + `_0.png` / `.ttf` / `.woff2` | komm64Fantasy (16px) | Full-height K64F in PC-98-style 8x16 ANK cells: capitals 12 rows, x-height 9, descenders 2, on the same 14/2 line box as the CJK cells. Built by `tools/bake_k64f_tall.py` from the 16px K64F (per-zone row stretching plus hand-tuned K, g, y; g/y bodies sit 1px high so their hooks keep 3 rows). Preview: `docs/640x480/k64f-tall-preview.png`. This is the 640x480 K64F. |
| `k64-640x480-k64f-16px.fnt` + `_0.png` | komm64Fantasy | K64F at its native 16px size (capitals 9 rows); the source of the tall face. |
| `k64-640x480-thai-light-16px.ttf` / `.woff2` | Noto Sans Thai Light | Direct 16px mono pixel render with Thai shaping and mark positioning tables preserved. |
| `k64-640x480-arabic-light-16px.ttf` / `.woff2` | Noto Sans Arabic Light | Direct 16px mono pixel render with Arabic shaping tables preserved. |

Use the 640x480 K64F/J/CK/Thai/Arabic wrappers at `font-size: 16px` on a
square-dot 640x480 surface. J and CK retain their native 16px ideographic
cells at 14px above / 2px below the roman baseline (PC-98-style 16x16 cells),
and the tall K64F fills the matching 8x16 ANK cells, so every role shares the
14/2 line box.

## Quick start (web)

Reference fonts from this repo via jsDelivr CDN. Example CSS:

```css
@font-face {
  font-family: 'K64 Fantasy';
  src: url('https://cdn.jsdelivr.net/gh/komm64/k64-fonts/web/k64-fantasy-2x.woff2') format('woff2');
}
@font-face {
  font-family: 'K64 J';
  src: url('https://cdn.jsdelivr.net/gh/komm64/k64-fonts/web/k64-JF-Dot-ShinonomeMin16-or12-y2x.woff2') format('woff2');
}
@font-face {
  font-family: 'K64 TC';
  src: url('https://cdn.jsdelivr.net/gh/komm64/k64-fonts/web/k64-unifont-tw-16px-or12-y2x.woff2') format('woff2');
}
@font-face {
  font-family: 'K64 CK';
  src: url('https://cdn.jsdelivr.net/gh/komm64/k64-fonts/web/k64-unifont-16px-or12-y2x.woff2') format('woff2');
}
@font-face {
  font-family: 'K64 Thai';
  src: url('https://cdn.jsdelivr.net/gh/komm64/k64-fonts/web/k64-thai-pixel-12w-or12-y2x-prop.woff2') format('woff2');
  unicode-range: U+0E00-0E7F;
}
@font-face {
  font-family: 'K64 Arabic';
  src: url('https://cdn.jsdelivr.net/gh/komm64/k64-fonts/web/k64-arabic-sans-medium-pixel-20px-thin-y2x.woff2') format('woff2');
  unicode-range: U+0600-06FF, U+0750-077F, U+08A0-08FF, U+FB50-FDFF, U+FE70-FEFF;
  size-adjust: 125%;   /* 20px source on the 16px/x2 rhythm; Latin and digits stay at 32px */
}

body {
  font-size: 32px;
  font-family: 'K64 Fantasy', 'K64 Arabic', 'K64 Thai', 'K64 CK', 'K64 J', monospace;
}
:lang(ja) { font-family: 'K64 Fantasy', 'K64 Arabic', 'K64 Thai', 'K64 J', 'K64 CK', monospace; }
:lang(zh), :lang(zh-Hans), :lang(ko) {
  font-family: 'K64 Fantasy', 'K64 Arabic', 'K64 Thai', 'K64 CK', 'K64 J', monospace;
}
:lang(zh-Hant), :lang(zh-TW) {
  font-family: 'K64 Fantasy', 'K64 Arabic', 'K64 Thai', 'K64 TC', 'K64 CK', 'K64 J', monospace;
}
:lang(th) { font-family: 'K64 Fantasy', 'K64 Arabic', 'K64 Thai', 'K64 CK', 'K64 J', monospace; }
:lang(ar) {
  font-family: 'K64 Fantasy', 'K64 Arabic', 'K64 Thai', 'K64 CK', 'K64 J', monospace;
  direction: rtl;
  line-height: 1;      /* keep the line box on the 32px rhythm */
}
```

Pin a specific release tag for stability: `cdn.jsdelivr.net/gh/komm64/k64-fonts@vX.Y/web/...`

### 320x240 web CSS

```css
@font-face {
  font-family: 'K64 320 K64F';
  src: url('https://cdn.jsdelivr.net/gh/komm64/k64-fonts/web/320x240/k64-320-k64f-visual16-12px.woff2') format('woff2');
}
@font-face {
  font-family: 'K64 320 J';
  src: url('https://cdn.jsdelivr.net/gh/komm64/k64-fonts/web/320x240/k64-320-j-shinonome-mincho-12px.woff2') format('woff2');
}
@font-face {
  font-family: 'K64 320 ZH';
  src: url('https://cdn.jsdelivr.net/gh/komm64/k64-fonts/web/320x240/k64-320-zh-wqy-song-12px.woff2') format('woff2');
}
@font-face {
  font-family: 'K64 320 TC';
  src: url('https://cdn.jsdelivr.net/gh/komm64/k64-fonts/web/320x240/k64-320-tc-wqy-song-tw-12px.woff2') format('woff2');
}
@font-face {
  font-family: 'K64 320 CK';
  src: url('https://cdn.jsdelivr.net/gh/komm64/k64-fonts/web/320x240/k64-320-ck-unifont-12px.woff2') format('woff2');
}
@font-face {
  font-family: 'K64 320 Thai';
  src: url('https://cdn.jsdelivr.net/gh/komm64/k64-fonts/web/320x240/k64-320-thai-light-12px-mark16-max2.woff2') format('woff2');
  unicode-range: U+0E00-0E7F;
}
@font-face {
  font-family: 'K64 320 Arabic';
  src: url('https://cdn.jsdelivr.net/gh/komm64/k64-fonts/web/320x240/k64-320-arabic-light-12px.woff2') format('woff2');
  unicode-range: U+0600-06FF, U+0750-077F, U+08A0-08FF, U+FB50-FDFF, U+FE70-FEFF;
}

body {
  font-size: 12px;
  line-height: 16px;
  font-family: 'K64 320 K64F', 'K64 320 Arabic', 'K64 320 Thai', 'K64 320 ZH', 'K64 320 CK', 'K64 320 J', monospace;
}
:lang(ja) { font-family: 'K64 320 K64F', 'K64 320 Arabic', 'K64 320 Thai', 'K64 320 J', 'K64 320 ZH', 'K64 320 CK', monospace; }
:lang(zh), :lang(zh-Hans), :lang(ko) {
  font-family: 'K64 320 K64F', 'K64 320 Arabic', 'K64 320 Thai', 'K64 320 ZH', 'K64 320 CK', 'K64 320 J', monospace;
}
:lang(zh-Hant), :lang(zh-TW) {
  font-family: 'K64 320 K64F', 'K64 320 Arabic', 'K64 320 Thai', 'K64 320 TC', 'K64 320 CK', 'K64 320 J', monospace;
}
:lang(th) { font-family: 'K64 320 K64F', 'K64 320 Arabic', 'K64 320 Thai', 'K64 320 ZH', 'K64 320 CK', 'K64 320 J', monospace; }
:lang(ar) {
  font-family: 'K64 320 K64F', 'K64 320 Arabic', 'K64 320 Thai', 'K64 320 ZH', 'K64 320 CK', 'K64 320 J', monospace;
  direction: rtl;
}

.k64-320-ui {
  font-family: 'K64 320 K64F', monospace;
  font-size: 12px;  /* Visual 8x16 K64F size through the 12px wrapper. */
  line-height: 16px;
}
```

### 640x480 web CSS

```css
@font-face {
  font-family: 'K64 640x480 K64F';
  src: url('https://cdn.jsdelivr.net/gh/komm64/k64-fonts/web/640x480/k64-640x480-k64f-tall-16px.woff2') format('woff2');
}
@font-face {
  font-family: 'K64 640x480 J';
  src: url('https://cdn.jsdelivr.net/gh/komm64/k64-fonts/web/640x480/k64-640x480-j-shinonome-mincho-16px.woff2') format('woff2');
}
@font-face {
  font-family: 'K64 640x480 TC';
  src: url('https://cdn.jsdelivr.net/gh/komm64/k64-fonts/web/640x480/k64-640x480-tc-unifont-tw-16px.woff2') format('woff2');
}
@font-face {
  font-family: 'K64 640x480 CK';
  src: url('https://cdn.jsdelivr.net/gh/komm64/k64-fonts/web/640x480/k64-640x480-ck-unifont-16px.woff2') format('woff2');
}
@font-face {
  font-family: 'K64 640x480 Thai';
  src: url('https://cdn.jsdelivr.net/gh/komm64/k64-fonts/web/640x480/k64-640x480-thai-light-16px.woff2') format('woff2');
  unicode-range: U+0E00-0E7F;
}
@font-face {
  font-family: 'K64 640x480 Arabic';
  src: url('https://cdn.jsdelivr.net/gh/komm64/k64-fonts/web/640x480/k64-640x480-arabic-light-16px.woff2') format('woff2');
  unicode-range: U+0600-06FF, U+0750-077F, U+08A0-08FF, U+FB50-FDFF, U+FE70-FEFF;
}

body {
  font-size: 16px;
  line-height: 1;
  font-family: 'K64 640x480 K64F', 'K64 640x480 Arabic', 'K64 640x480 Thai', 'K64 640x480 CK', 'K64 640x480 J', monospace;
}
:lang(ja) {
  font-family: 'K64 640x480 K64F', 'K64 640x480 Arabic', 'K64 640x480 Thai', 'K64 640x480 J', 'K64 640x480 CK', monospace;
}
:lang(zh-Hant), :lang(zh-TW) {
  font-family: 'K64 640x480 K64F', 'K64 640x480 Arabic', 'K64 640x480 Thai', 'K64 640x480 TC', 'K64 640x480 CK', 'K64 640x480 J', monospace;
}
:lang(ar) {
  font-family: 'K64 640x480 K64F', 'K64 640x480 Arabic', 'K64 640x480 Thai', 'K64 640x480 CK', 'K64 640x480 J', monospace;
  direction: rtl;
}

.k64-640x480-ui {
  font-family: 'K64 640x480 K64F', monospace;
  font-size: 16px;
  line-height: 1;
}
```

## File suffix legend

- `-or12` — OR-merged (Reecho 4→3 row collapse, 16px → 12px height, `--or-pair 1`)
- `-y2x` — Y axis 2× stretched (each source pixel = 1 disp px wide × 2 disp px tall)
- `-y1` — Reecho game/internal 640x240 target: same X as y2x, but Y is halved so the final display path supplies the tall pixels
- `-scan-erase-upper` / `-scan-erase-lower` — scanline variant; each 1×2 `y2x` dot keeps only the lower/upper 1px half
- `-x2w` — X axis 2× stretched (each source pixel = 2 disp px wide × 1 disp px tall)
- `-2x` — both axes 2× (each source pixel = 2 disp × 2 disp, square dots)
- (no suffix) — source-as-woff2 only (no glyph modifications)

Web target display: `font-size: 32px` with K64F 2x and CK/J or12+y2x sharing a 32px-tall line. K64F 2x advances 16px per monospace glyph on that 32px line, with source design pixels rendered as 2×2 square dots. CK/J or12+y2x also advances 16px, with 24px-tall OR-merged ink on the same line.

Reecho game target: text is rendered into the internal 640x240 surface at `font-size: 16px`, then the final display path makes those pixels vertically tall. The 640x240 game files are grouped under `game/640x240/`; K64F uses a folder-local BMFont pair.

## Source fonts (src/) — unmodified originals

| File | Source / Author | License | Notes |
|------|----------------|---------|-------|
| `komm64Fantasy.ttf` | komm64 (this repo) | CC-BY-NC 4.0 | latest version, history via git tags. Metrics are 8px advance on a 16px em at `font-size: 16px`. |
| `JF-Dot-ShinonomeMin12.ttf` | 自由工房 (Jiyukoubou) | Public Domain | unmodified 12px Shinonome Mincho source |
| `JF-Dot-ShinonomeMin16.ttf` | 自由工房 (Jiyukoubou) | Public Domain | unmodified |
| `unifont-16px.ttf` | Roman Czyborra, Paul Hardy et al. (unifoundry.com) | GPL v2 or later with font embedding exception | unmodified Unifont 9.0.06 |
| `WenQuanYi-Bitmap-Song-12px.ttf` | The WenQuanYi Project, Qianqian Fang (wenq.org); TTF conversion by AmusementClub | GPL v2 with font embedding exception | unmodified TTF conversion of `wenquanyi_9pt.pcf` 1.0.0-RC1 (12x12 cells) |
| `NotoSansThai-Regular.ttf` | Google LLC | SIL OFL 1.1 | unmodified |
| `NotoSansThai-Light.ttf` | Google LLC | SIL OFL 1.1 | unmodified Light source for 320x240 and 640x480 Thai |
| `NotoSansArabic-Medium.ttf` | Google LLC / Noto Fonts | SIL OFL 1.1 | unmodified Noto Sans Arabic Medium source |
| `NotoSansArabic-Light.ttf` | Google LLC / Noto Fonts | SIL OFL 1.1 | unmodified Light source for 320x240 and 640x480 Arabic |

Intermediate-stage TTFs (= Reecho's `gen_font.py` output, input to web bake step):

| File | Modifications from upstream |
|------|------------------------------|
| `JF-Dot-ShinonomeMin16_12px_or1.ttf` | OR-merge 16→12 rows via Reecho's `tools/gen_font.py --or-pair 1 --format=ttf` |
| `unifont-16px_12px_or1.ttf` | same |
| `NotoSansThai-Regular_x2w.ttf` | Horizontal 2× via Reecho's `tools/stretch_ttf_x2w.py` (preserves GPOS) |

## Web fonts (web/) — MODIFIED DERIVATIVES

| File | Source | Modifications applied | Display target |
|------|--------|----------------------|-----------------|
| `k64-fantasy.woff2` | `komm64Fantasy.ttf` | WOFF2 conversion plus native TrueType hints that preserve the pixel grid | `font-size: 16px` → 8px advance on a 16px line, 1×1 square dots |
| `320x240/k64-320-k64f-visual16-12px.woff2` | `komm64Fantasy.ttf` | 16px K64F outlines and advances scaled 4/3 into the 12px target UPM, then pixel-grid hints | `font-size: 12px` → same visual 8x16 K64F size as `k64-fantasy.woff2` at 16px |
| `k64-fantasy-2x.woff2` | `komm64Fantasy.ttf` | all glyph contours + metrics scaled 2× both axes, then pixel-grid hints | `font-size: 32px` → 16px advance on a 32px line, 2×2 square dots |
| `k64-JF-Dot-ShinonomeMin16-or12-y2x.woff2` | `JF-Dot-ShinonomeMin16.ttf` | OR-merge to 12 rows + Y axis 2× + Name table rewrite (RFN compliance) | `font-size: 32px` → 16×24 px, glyph cell 24/0 and K64F-compatible 24/8 line metrics |
| `k64-unifont-16px-or12-y2x.woff2` | `unifont-16px.ttf` | Same geometry and metrics as the Japanese face. | same |
| `k64-unifont-tw-16px-or12-y2x.woff2` | `unifont-16px.ttf` + `src/unifont-tw-16px.txt` | TC face: CK's CJK Unified Ideographs block with 964 Taiwan-form hanzi, or-merged to 12 rows with CK's geometry. GPL v2 or later with the font embedding exception. | same; list it right before `K64 CK` |
| `k64-thai-pixel-16w-y2x.woff2` | `NotoSansThai-Regular_x2w.ttf` | Rasterized at 16px, fitted so `ก` advances 16px, emitted as 1×2 tall pixel rectangles, preserving GSUB/GPOS mark positioning. RFN "Noto" removed from Name table per OFL §3. | `font-size: 32px` → pixel-art Thai with stacked tone marks |
| `k64-thai-pixel-12w-16h-y2x.woff2` | `NotoSansThai-Regular_x2w.ttf` | Same pipeline as 16w, fitted so `ก` advances 12px while keeping the full 16px source height. Intended as the tall source for later OR-merge compression. | `font-size: 32px` → narrow, tall pixel-art Thai |
| `k64-thai-pixel-12w-or12-y2x.woff2` | `NotoSansThai-Regular_x2w.ttf` | Starts from the 12w/16h raster and compresses rows with 4→3 OR merge, preserving horizontal strokes better than nearest-neighbor scaling. | `font-size: 32px` → compact 12w Thai |
| `k64-thai-pixel-native12px-y2x-prop.woff2` | `NotoSansThai-Regular_x2w.ttf` | Rasterized directly at 12px with no width fit and no OR merge, then emitted as 1×2 tall pixel rectangles with Noto proportional advances. | `font-size: 32px` → closest match to a 12px Thai TTF rendered through the same 1×2 dot pipeline |
| `k64-NotoSansThai-Regular-x2w.woff2` | `NotoSansThai-Regular.ttf` | Legacy smooth-vector alternate: Horizontal 2× (via Reecho's `stretch_ttf_x2w.py`) preserving GPOS anchors for tone marks. RFN "Noto" removed from Name table per OFL §3. | `font-size: 32px` → ~16-20 wide × 25 tall, smooth |
| `k64-arabic-sans-medium-pixel-20px-thin-y2x.woff2` | `NotoSansArabic-Medium.ttf` | Current web-default Arabic face: rasterized glyph-by-glyph into a 20-row pixel source with a thinner threshold, emitted as y2x outlines with K64F-compatible 12/4 baseline metrics on a 16-row line. Below-base mark glyphs are corrected after rasterization so they stay below the baseline. GSUB/GPOS are preserved and rescaled for Arabic contextual forms and marks. RFN "Noto" removed from Name table per OFL §3. | Use at `font-size: 40px` with `line-height: 32px`: 20px-sized Arabic glyphs on the same x2 line rhythm as the other fonts |
| `k64-arabic-sans-medium-pixel-y2x.woff2` | `NotoSansArabic-Medium.ttf` | Original 16-row Arabic pixel face, emitted as 1×2 tall pixel rectangles with GSUB/GPOS preserved. RFN "Noto" removed from Name table per OFL §3. | `font-size: 32px` → baseline Arabic pixel font for RTL shaped text |
| `k64-arabic-sans-medium-pixel-20px-y2x.woff2` | `NotoSansArabic-Medium.ttf` | 20-row Arabic size trial, normal threshold. | `font-size: 32px` → same line height as x2 web fonts; `font-size: 40px` → natural 20px source scale |
| `k64-arabic-sans-medium-pixel-24px-y2x.woff2` | `NotoSansArabic-Medium.ttf` | 24-row Arabic size trial, normal threshold. | `font-size: 32px` → same line height as x2 web fonts; `font-size: 48px` → natural 24px source scale |
| `640x480/k64-640x480-j-shinonome-mincho-16px.woff2` | `JF-Dot-ShinonomeMin16.ttf` | Rebuilds the native 16px 1bpp strike as square outlines without changing its 14px-above / 2px-below placement. | `font-size: 16px; line-height: 16px` → native Japanese at target row spacing |
| `640x480/k64-640x480-ck-unifont-16px.woff2` | `unifont-16px.ttf` | Keeps the native 16px Unifont outlines and matches Shinonome's 14px-above / 2px-below placement. | `font-size: 16px; line-height: 16px` → native Chinese/Korean fallback at target row spacing |
| `640x480/k64-640x480-tc-unifont-tw-16px.woff2` | `unifont-16px.ttf` + `src/unifont-tw-16px.txt` | TC face: CK's CJK Unified Ideographs block with 964 Taiwan-form hanzi. GPL v2 or later with the font embedding exception. | same; list it right before `K64 640x480 CK` |
| `640x480/k64-640x480-thai-light-16px.woff2` | `NotoSansThai-Light.ttf` | Direct 16px mono pixel rectangles with Thai GSUB/GPOS preserved. | `font-size: 16px` → square-dot Thai |
| `640x480/k64-640x480-arabic-light-16px.woff2` | `NotoSansArabic-Light.ttf` | Direct 16px mono pixel rectangles with Arabic GSUB/GPOS preserved. | `font-size: 16px` → square-dot Arabic |

## Game fonts (game/)

| File | Notes |
|------|-------|
| `640x240/k64-640x240-k64f-16px-x2w.fnt` + `_0.png` | Reecho-compatible K64F primary face. Generated as BMFont to avoid FreeType outline rasterization drift at 16ppem; horizontally 2x-wide for the 640x240 CRT signal path. |
| `640x240/k64-640x240-j-shinonome-mincho-16px-or12.ttf` | 640x240 Japanese face: Shinonome Mincho 16px OR-merged to a 12px-above / 0px-below cell in the shared 12/4 line box. |
| `640x240/k64-640x240-ck-unifont-16px-or12.ttf` | 640x240 CK face: Unifont 16px OR-merged to the same 12px-above / 0px-below cell and 12/4 line metrics. |
| `640x240/k64-640x240-tc-unifont-tw-16px-or12.ttf` | 640x240 Traditional Chinese face: CK's CJK Unified Ideographs block with the 964 Taiwan-form hanzi of `src/unifont-tw-16px.txt`, OR-merged the same way (GPL v2 or later with font embedding exception). |
| `640x240/k64-640x240-thai-pixel-12w-or12-y2x-prop-x2w.ttf` | 640x240 Thai game face used by the Godot sample and locale manifest. |
| `640x240/k64-640x240-arabic-sans-medium-pixel-20px-thin-y1.ttf` | 640x240 Arabic game face: 20px thinner Arabic trial for Reecho game rendering. |
| `320x240/k64-320-k64f-visual16-12px.fnt` + `_0.png` | 320x240 K64F BMFont page baked from the visual16-at-12px wrapper. |
| `320x240/k64-320-k64f-visual16-12px.ttf` | Compatibility TTF wrapper: use at font size 12 to keep the visual 8x16 K64F size in a 12px fallback stack. |
| `320x240/k64-320-j-shinonome-mincho-12px.ttf` | 320x240 Japanese game face: Shinonome Mincho's 12px 1bpp strike as square pixel outlines in a 12/4 line box. |
| `320x240/k64-320-zh-wqy-song-12px.ttf` | 320x240 Chinese face: WenQuanYi Bitmap Song 12px with whole-pixel dots at 12px (GPL v2 with font embedding exception). |
| `320x240/k64-320-tc-wqy-song-tw-12px.ttf` | 320x240 Traditional Chinese face: the ZH face with Taiwan (MOE) glyph forms from `src/wqy-tw-12px.txt` (GPL v2 with font embedding exception). |
| `320x240/k64-320-ck-unifont-12px.ttf` | 320x240 CK face: Unifont-derived 12px Chinese/Korean face (drop-bridge with a 1px gap; Hangul via `ck12_joint`). |
| `320x240/k64-320-thai-light-12px-mark16-max2.ttf` | 320x240 Thai face: Noto Sans Thai Light pixelized at 12px with 16px marks, integer-grid mark offsets, 3-row upward-biased tone marks, and collision-aware mark lift; stacked marks may use up to 2px above the 12px ascent. |
| `320x240/k64-320-arabic-light-12px.ttf` | 320x240 Arabic face: Noto Sans Arabic Light pixelized at 12px with shaping tables preserved. |
| `640x480/k64-640x480-j-shinonome-mincho-16px.ttf` | 640x480 Japanese face: native Shinonome 16px pixels at the shared CJK 14px-above / 2px-below placement. |
| `640x480/k64-640x480-ck-unifont-16px.ttf` | 640x480 CK face: native Unifont 16px pixels at the shared CJK 14px-above / 2px-below placement. |
| `640x480/k64-640x480-tc-unifont-tw-16px.ttf` | 640x480 Traditional Chinese face: CK's CJK Unified Ideographs block with the 964 Taiwan-form hanzi of `src/unifont-tw-16px.txt` (GPL v2 or later with font embedding exception). |
| `640x480/k64-640x480-thai-light-16px.ttf` | 640x480 Thai face: Noto Sans Thai Light pixelized at 16px with shaping tables preserved. |
| `640x480/k64-640x480-arabic-light-16px.ttf` | 640x480 Arabic face: Noto Sans Arabic Light pixelized at 16px with shaping tables preserved. |
| `640x480/k64-640x480-k64f-tall-16px.fnt` + `_0.png` / `.ttf` | 640x480 K64F: full-height 8x16 ANK cells (capitals 12 rows) on the 14/2 line box. |
| `640x480/k64-640x480-k64f-16px.fnt` + `_0.png` | Native 16px K64F BMFont page (capitals 9 rows), the source of the tall face. |
| `k64-thai-pixel-12w-or12-y1-prop.ttf` | Legacy root Thai game face. 16px source fitted to 12w, compressed with 4→3 OR merge, then converted to y1. |
| `k64-thai-pixel-native12px-y1-prop.ttf` | Natural alternate Thai game face. Rasterized directly at 12px, then compressed from y2x to y1 with proportional advances preserved; smoother and less K64F-like than the Reecho default. |
| `k64-arabic-sans-medium-pixel-y1.ttf` | Arabic pixel font: Noto Sans Arabic Medium rasterized with GSUB/GPOS preserved, then compressed from y2x to y1 for Reecho's internal surface. |
| `k64-arabic-sans-medium-pixel-20px-y1.ttf` | 20px Arabic size trial for Reecho game rendering. |
| `k64-arabic-sans-medium-pixel-20px-thin-y1.ttf` | 20px thinner Arabic trial for Reecho game rendering. |
| `k64-arabic-sans-medium-pixel-24px-y1.ttf` | 24px Arabic size trial for Reecho game rendering. |

## Attribution / Copyright

- **WenQuanYi Bitmap Song**: Copyright (c) 2004-2010 The WenQuanYi Project Board of Trustees and Qianqian Fang. Licensed under GPL v2 with the font embedding exception. See `LICENSE/GPL-2.0-font-exception.txt`.
- **GNU Unifont** (9.0.06): Copyright (c) 2016 Roman Czyborra, Paul Hardy, Qianqian Fang, Andrew Miller, et al. Licensed under GPL v2 or later with the GNU font embedding exception. See `LICENSE/GPL-2.0-font-exception.txt`.
- **Noto Sans Thai**: Copyright (c) 2018 Google LLC. Licensed under SIL OFL 1.1. See `LICENSE/OFL-1.1.txt`.
- **Noto Sans Arabic**: Copyright (c) Google LLC. Licensed under SIL OFL 1.1. See `LICENSE/OFL-1.1.txt`.
- **JF-Dot family**: by 自由工房 (Jiyukoubou). Public Domain. See `LICENSE/PDS-JF-Dot.txt`.
- **komm64Fantasy**: Copyright (c) 2026 komm64. Licensed under CC-BY-NC 4.0. See `LICENSE/CC-BY-NC-4.0.txt`.

Modifications to WenQuanYi Bitmap Song are released under GPL v2 with the same font embedding exception: a game or document that embeds the font is not itself covered by the GPL. Its source is `src/WenQuanYi-Bitmap-Song-12px.ttf`, `src/wqy-tw-12px.txt` (the Taiwan-form glyphs of TC) and `tools/bake_320x240_fonts.py`. The CK faces and the 16px TC faces modify `src/unifont-16px.ttf` (Unifont 9.0.06, which states GPL v2 or later with the GNU font embedding exception) and are released under those terms; their source is that font, `src/unifont-tw-16px.txt` and the bake scripts in `tools/`. Modifications to OFL-licensed fonts are released under OFL 1.1 per §3 (= derivative versions must remain under OFL). Modifications to komm64Fantasy are bound by CC-BY-NC 4.0.

## Tools (tools/) — bake + QA scripts

| Script | Purpose |
|--------|---------|
| `bake_web_fonts.py` | Main bake: source TTFs → web/*.woff2. Uses Reecho's `gen_font.py`-produced or12 intermediates as input |
| `bake_320x240_fonts.py` | Final 320x240 / 12px square-dot set bake |
| `bake_640x480_fonts.py` | Final 640x480 / 16px square-dot set bake |
| `bake_tc_16px.py` | 16px Taiwan-form TC faces (640x480 and 640x240) from `src/unifont-tw-16px.txt` |
| `bake_k64f_tall.py` | Full-height 640x480 K64F (8x16 ANK cells) from the native 16px BMFont |
| `bake_unifont_12px_drop.py` | Unifont 16px → 12px CK converter used by the 320x240 bake (`--keep-right-gap`, `--hangul-joint`) |
| `ck12_joint.py` | Counter-preserving 16 → 12 reduction and its quality score, used for Hangul |
| `bake_thai_pixel.py` | Thai pixelization — rasterize NotoSansThai → pixel-rect contours, preserve GPOS |
| `bake_arabic_pixel.py` | Arabic pixelization — rasterize Noto Sans Arabic by glyph name, preserve GSUB/GPOS shaping, emit web y2x WOFF2 + game y1 TTF |
| `compress_y2x_to_y1.py` | Reecho game conversion — halve Y coordinates/metrics/GPOS Y values so y2x TTFs render correctly into the internal 640x240 surface |
| `gen_font.py` | Reecho's OR-merge bake (16px TTF → 12px pixel-outline TTF or BMFont) |
| `stretch_ttf_x2w.py` | Reecho's horizontal 2× scaler (preserves GPOS anchors) |
| `inspect_font.py` | Probe glyph coverage, metrics, OFL compliance |
| `render_pangrams.py` | Multi-language pangram visual QA |
| `render_social_specimens.py` | Pixel-exact 320x240 / 640x480 K64F language cards plus integer-scaled SNS copies |
| `render_locale_specimens.py` | Capture the README's continuous 31-language sheets from the live sample DOM for all three monitor targets |
| `align_targets.py` | Put every role of every target on the K64F line box / cap height (idempotent; run after the bakes) |
| `check_alignment.py` | Verify the cross-script alignment rules; exits 1 on a violation |
| `verify_k64f_targets.py` | Verify all game/Web K64F target pixels and metrics against the canonical 16px atlas |
| `add_k64f_glyph_mirror.py` | Add a K64F glyph as the horizontal mirror of another (◄ from ►) to the master TTF, or with `--bmfont` to the legacy root BMFont |
| `check_glyph_mirror.py` | Verify that pair in every K64F file; `--against <ref>` also verifies that no other glyph changed |
| `godot_fonts.py` | Godot font stacks (`stacks`) and copying one target into a game project (`sync`) |
| `render_readcheck.py` | Confusable-pair visual QA (Il1, O0, rn/m, etc.) |
| `diff_fonts.py` | Glyph + metrics diff between two TTFs |
| `render_readme_previews.py` | Render the README preview images for the 640x240, 320x240, and 640x480 targets |

Regenerate web fonts:

```bash
# K64F WOFF2 bakes require native TrueType hint generation.
pip install ttfautohint-py==0.6.1

# Step 1: produce or-merge intermediates (if not present in src/)
python tools/gen_font.py src/JF-Dot-ShinonomeMin16.ttf --or-pair 1 --format ttf --output-dir src/
python tools/gen_font.py src/unifont-16px.ttf --or-pair 1 --format ttf --output-dir src/
python tools/stretch_ttf_x2w.py src/NotoSansThai-Regular.ttf

# Step 2: bake web woff2
python tools/bake_web_fonts.py

# Optional: also regenerate the large Unifont CK font (slow; ~57k glyphs)
python tools/bake_web_fonts.py --include-unifont

# Optional: generate scanline variants for y2x fonts
python tools/bake_web_fonts.py --scanline erase-upper
python tools/bake_web_fonts.py --scanline erase-lower

# Unifont scanline WOFF2s are large; scanline builds use no glyf transform
# to avoid multi-hour WOFF2 compression.

# Arabic baseline 16px outputs: web y2x WOFF2 + game y1 TTF + preview PNG
python tools/bake_arabic_pixel.py

# Arabic current web default: 20px thin outlines with K64F-compatible 12/4 metrics on a 16px line
python tools/bake_arabic_pixel.py --rows 20 --metric-rows 16 --metric-ascent-rows 12 --threshold 144 --name-suffix Thin --web-output web/k64-arabic-sans-medium-pixel-20px-thin-y2x.woff2 --game-output game/k64-arabic-sans-medium-pixel-20px-thin-y1.ttf --preview-output game/k64-arabic-sans-medium-pixel-20px-thin-y1.preview.png
```

Generate game TTFs:

```bash
# Bake Thai y2x intermediates, then compress to Reecho's 640x240 y1 game TTFs.
python tools/bake_thai_pixel.py --fit-mode native --raster-size 12 --height-mode full --advance-mode noto-proportional --min-right-bearing-px 1 --output tmp-thai-native12px-y2x-prop.ttf
python tools/compress_y2x_to_y1.py tmp-thai-native12px-y2x-prop.ttf game/k64-thai-pixel-native12px-y1-prop.ttf
python tools/bake_thai_pixel.py --target-width 12 --height-mode or12 --advance-mode noto-proportional --min-right-bearing-px 1 --output tmp-thai-12w-or12-y2x-prop.ttf
python tools/compress_y2x_to_y1.py tmp-thai-12w-or12-y2x-prop.ttf game/k64-thai-pixel-12w-or12-y1-prop.ttf

# Arabic baseline 16px emits web y2x WOFF2 and game y1 TTF in one step.
python tools/bake_arabic_pixel.py

# Arabic size/thin trials use explicit rows/output names.
python tools/bake_arabic_pixel.py --rows 20 --web-output web/k64-arabic-sans-medium-pixel-20px-y2x.woff2 --game-output game/k64-arabic-sans-medium-pixel-20px-y1.ttf --preview-output game/k64-arabic-sans-medium-pixel-20px-y1.preview.png
python tools/bake_arabic_pixel.py --rows 20 --metric-rows 16 --metric-ascent-rows 12 --threshold 144 --name-suffix Thin --web-output web/k64-arabic-sans-medium-pixel-20px-thin-y2x.woff2 --game-output game/k64-arabic-sans-medium-pixel-20px-thin-y1.ttf --preview-output game/k64-arabic-sans-medium-pixel-20px-thin-y1.preview.png
python tools/bake_arabic_pixel.py --rows 24 --web-output web/k64-arabic-sans-medium-pixel-24px-y2x.woff2 --game-output game/k64-arabic-sans-medium-pixel-24px-y1.ttf --preview-output game/k64-arabic-sans-medium-pixel-24px-y1.preview.png

# 320x240 / 12px square-dot set.
# Note: CK WOFF2 compression is slow because the font has many glyphs.
python tools/bake_320x240_fonts.py

# 640x480 / 16px square-dot set.
# Note: CK WOFF2 compression is slow because the font has many glyphs.
python tools/bake_640x480_fonts.py
# (also re-cuts the 16px TC faces from the CK faces; on its own:)
python tools/bake_tc_16px.py

# Put every role on the K64F line (after any bake), then verify.
python tools/align_targets.py
python tools/check_alignment.py

# Folder-local K64F BMFont pages for the Godot/runtime samples.
python tools/gen_font.py src/komm64Fantasy.ttf --no-merge --hscale 2 --output-dir game/640x240 --output-name k64-640x240-k64f-16px-x2w
python tools/gen_font.py game/320x240/k64-320-k64f-visual16-12px.ttf --no-merge --font-size 12 --cell-height 16 --output-dir game/320x240 --output-name k64-320-k64f-visual16-12px
python tools/gen_font.py src/komm64Fantasy.ttf --no-merge --output-dir game/640x480 --output-name k64-640x480-k64f-16px
# Full-height 640x480 K64F from that page (BMFont + TTF + WOFF2 + preview).
python tools/bake_k64f_tall.py

# README preview images for all monitor targets.
python tools/render_readme_previews.py

# README 31-language sheets, captured from web/sample.html for all targets.
python tools/render_locale_specimens.py
```

Local browser sample:

```bash
python -m http.server 8765 --directory web
# then open http://127.0.0.1:8765/sample.html
```

Thai proportional advance experiment:

```bash
# Keep pixel-snapped outlines, but preserve Noto hmtx advance proportions.
# Default is --advance-mode pixel-snap for backward-compatible web outputs.
python tools/bake_thai_pixel.py --target-width 12 --height-mode or12 --advance-mode noto-proportional

# Middle ground: preserve Noto proportions but snap advances to 0.5 display px.
python tools/bake_thai_pixel.py --target-width 12 --height-mode or12 --advance-mode noto-proportional-half-px
```

## Repo structure

```
k64-fonts/
├── README.md                this file
├── k64-locale.json          role order for the default, Japanese and Traditional Chinese stacks
├── LICENSE/
│   ├── CC-BY-NC-4.0.txt     komm64Fantasy
│   ├── GPL-2.0-font-exception.txt  WenQuanYi + Unifont derivatives
│   ├── OFL-1.1.txt           Noto derivatives
│   └── PDS-JF-Dot.txt       JF-Dot attribution
├── src/                     unmodified source TTFs + or-merge intermediates
├── web/                     baked woff2 for CDN
└── tools/                   bake + QA scripts
```

## Known issues

- jsDelivr (`cdn.jsdelivr.net/gh/komm64/k64-fonts/...`) was seen serving a stale `k64-fantasy.woff2` and refusing the `web/640x480/` files (403) on 2026-11-04. GitHub Pages (`https://komm64.github.io/k64-fonts/web/...`) serves the current files.
- Thai pixel font is generated from NotoSansThai at 16px, so a few complex mark variants may still need visual QA in browser text shaping. The previous smooth alternate remains available as `web/k64-NotoSansThai-Regular-x2w.woff2`.

## Versioning

`komm64Fantasy.ttf` history is tracked via git tags. Older versions can be checked out by tag (e.g. `git checkout v1.37 -- src/komm64Fantasy.ttf`).
