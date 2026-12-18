#!/usr/bin/env python3
"""Generate the FantisFactory Medieval Guild Mason's Stencil Atlas (4096x4096),
60 Customizer pattern preview icons, and 8 distinct Guild Shop pack showcase icons.

Outputs:
  - assets/textures/custom/stencils/TX_FF_Stencils_4096x4096.png  (4096x4096 L)
  - assets/exports/shop/icons/patterns/T_Icon_Pat_<Name>_{256,512}.png (RGBA)
  - assets/exports/shop/icons/T_Icon_Shop_Pat_<Pack>_{256,512}.png     (RGBA)
  - /tmp/qa_medieval_stencils_grid.png (labeled 8x8 QA sheet)
  - /tmp/qa_shop_stencil_icons.png     (8-card Guild Shop QA sheet)
  - /tmp/qa_pattern_preview_icons.png  (Customizer preview icons QA sheet)
"""

from __future__ import annotations

import math
from pathlib import Path
from typing import Callable

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

REPO_ROOT = Path(__file__).resolve().parent.parent

ATLAS_OUT = REPO_ROOT / "assets/textures/custom/stencils/TX_FF_Stencils_4096x4096.png"
PAT_ICONS_DIR = REPO_ROOT / "assets/exports/shop/icons/patterns"
SHOP_ICONS_DIR = REPO_ROOT / "assets/exports/shop/icons"

TEX_DIR = REPO_ROOT / "assets/textures/custom"
FOUNDATION_TEX = {
    "dressed": TEX_DIR / "dressed_stone_foundation/T_FF_DressedStoneFoundation_BaseColor.png",
    "cobble": TEX_DIR / "cobble_foundation/T_FF_CobbleFoundation_BaseColor.png",
    "marble": TEX_DIR / "polished_marble/T_FF_PolishedMarble_BaseColor.png",
    "timber": TEX_DIR / "timber_foundation/T_FF_TimberFoundation_BaseColor.png",
    "iron": TEX_DIR / "riveted_iron_deck/T_FF_RivetedIronDeck_BaseColor.png",
}

FONT_CANDIDATES = [
    Path("/home/drakkhis/.local/share/fonts/windows/palab.ttf"),
    Path("/usr/share/fonts/liberation/LiberationSerif-Bold.ttf"),
    Path("/home/drakkhis/.local/share/fonts/windows/georgiab.ttf"),
]

# Supersampled cell resolution (downsampled 2x to 512x512 in the 4096 atlas)
S = 1024
CELL = 512
WHITE = 255
FILL = 191  # Exact vanilla translucent chalk fill (~0.5 opacity after (R-0.5)*2)
BLACK = 0


def load_serif_font(size: int) -> ImageFont.FreeTypeFont:
    for p in FONT_CANDIDATES:
        if p.exists():
            return ImageFont.truetype(str(p), size)
    raise FileNotFoundError(f"No serif bold font found in {FONT_CANDIDATES}")


def sc(v: float) -> int:
    """Scale a 512-space coordinate to supersampled S-space."""
    return int(round(v * (S / 512.0)))


def pt(x: float, y: float) -> tuple[int, int]:
    return (sc(x), sc(y))


def pts(seq: list[tuple[float, float]]) -> list[tuple[int, int]]:
    return [pt(x, y) for x, y in seq]


def new_cell() -> tuple[Image.Image, ImageDraw.ImageDraw]:
    im = Image.new("L", (S, S), BLACK)
    return im, ImageDraw.Draw(im)


def rect(draw: ImageDraw.ImageDraw, x0: float, y0: float, x1: float, y1: float, fill: int = WHITE) -> None:
    draw.rectangle([sc(x0), sc(y0), sc(x1), sc(y1)], fill=fill)


def add_diamond(draw: ImageDraw.ImageDraw, cx: float, cy: float, rx: float, ry: float, fill: int = WHITE) -> None:
    draw.polygon(pts([(cx, cy - ry), (cx + rx, cy), (cx, cy + ry), (cx - rx, cy)]), fill=fill)


def add_chamfer_rect(
    draw: ImageDraw.ImageDraw, x0: float, y0: float, x1: float, y1: float, ch: float, fill: int = WHITE
) -> None:
    draw.polygon(
        pts([
            (x0 + ch, y0), (x1 - ch, y0),
            (x1, y0 + ch), (x1, y1 - ch),
            (x1 - ch, y1), (x0 + ch, y1),
            (x0, y1 - ch), (x0, y0 + ch),
        ]),
        fill=fill,
    )


def add_chamfer_v_dash(draw: ImageDraw.ImageDraw, x0: float, x1: float, y0: float, y1: float, tip: float = 9.0) -> None:
    xm = (x0 + x1) * 0.5
    draw.polygon(
        pts([(xm, y0), (x1, y0 + tip), (x1, y1 - tip), (xm, y1), (x0, y1 - tip), (x0, y0 + tip)]),
        fill=WHITE,
    )


def add_chamfer_h_dash(draw: ImageDraw.ImageDraw, x0: float, x1: float, y0: float, y1: float, tip: float = 9.0) -> None:
    ym = (y0 + y1) * 0.5
    draw.polygon(
        pts([(x0, ym), (x0 + tip, y0), (x1 - tip, y0), (x1, ym), (x1 - tip, y1), (x0 + tip, y1)]),
        fill=WHITE,
    )


# ---------------------------------------------------------------------------
# Prohibition / Ban Ring Helper (used for NO_* stencils)
# ---------------------------------------------------------------------------
def apply_ban_ring(glyph: Image.Image, cx: float = 256, cy: float = 256, outer_r: float = 198, thick: float = 34) -> Image.Image:
    """Scale glyph cleanly inside a medieval chalk prohibition ring + diagonal slash."""
    # Shrink glyph to fit comfortably inside the ring
    inner_size = sc(outer_r * 1.48)
    bbox = glyph.getbbox()
    base = Image.new("L", (S, S), BLACK)
    if bbox:
        crop = glyph.crop(bbox)
        cw, ch = crop.size
        scale = inner_size / max(cw, ch)
        nw, nh = max(1, int(cw * scale)), max(1, int(ch * scale))
        resized = crop.resize((nw, nh), Image.LANCZOS)
        base.paste(resized, (sc(cx) - nw // 2, sc(cy) - nh // 2))

    # Cut a clean dark channel along the slash so the foreground slash reads unmistakably
    cut = Image.new("L", (S, S), BLACK)
    dc = ImageDraw.Draw(cut)
    ang = math.radians(45)
    dx, dy = math.cos(ang) * (outer_r - thick * 0.35), math.sin(ang) * (outer_r - thick * 0.35)
    dc.line([pt(cx - dx, cy - dy), pt(cx + dx, cy + dy)], fill=WHITE, width=sc(thick + 22))
    base = ImageChops.subtract(base, cut)

    # Outer ring + diagonal slash
    ring = Image.new("L", (S, S), BLACK)
    dr = ImageDraw.Draw(ring)
    dr.ellipse([sc(cx - outer_r), sc(cy - outer_r), sc(cx + outer_r), sc(cy + outer_r)], outline=WHITE, width=sc(thick))
    dr.line([pt(cx - dx, cy - dy), pt(cx + dx, cy + dy)], fill=WHITE, width=sc(thick))

    return ImageChops.lighter(base, ring)


# ---------------------------------------------------------------------------
# Pathway Stencils (exact vanilla pixel bounds for seamless saves!)
# ---------------------------------------------------------------------------
def _draw_lane_curb_v(draw: ImageDraw.ImageDraw, x0: float, x1: float, y0: float, y1: float) -> None:
    rect(draw, x0, y0, x1, y1, WHITE)
    # Subtle inner scored mason groove for texture up close
    xm = (x0 + x1) * 0.5
    for y in range(int(y0) + 48, int(y1) - 36, 92):
        rect(draw, xm - 2.0, y, xm + 2.0, y + 40, FILL)


def _draw_lane_curb_h(draw: ImageDraw.ImageDraw, x0: float, x1: float, y0: float, y1: float) -> None:
    rect(draw, x0, y0, x1, y1, WHITE)
    ym = (y0 + y1) * 0.5
    for x in range(int(x0) + 48, int(x1) - 36, 92):
        rect(draw, x, ym - 2.0, x + 40, ym + 2.0, FILL)


def _draw_flagstone_fill_v(draw: ImageDraw.ImageDraw, x0: float, x1: float, y0: float, y1: float) -> None:
    rect(draw, x0, y0, x1, y1, FILL)
    # Faint mortar joint grooves in the translucent chalk fill
    for y in range(int(y0) + 64, int(y1) - 24, 92):
        rect(draw, x0, y - 3, x1, y + 3, 148)
    # Subtle alternating half-joints
    xm = (x0 + x1) * 0.5
    for idx, y in enumerate(range(int(y0), int(y1), 92)):
        off = -18 if idx % 2 == 0 else 18
        rect(draw, xm + off - 2.5, y + 8, xm + off + 2.5, min(y1, y + 84), 152)


def _draw_flagstone_fill_h(draw: ImageDraw.ImageDraw, x0: float, x1: float, y0: float, y1: float) -> None:
    rect(draw, x0, y0, x1, y1, FILL)
    for x in range(int(x0) + 64, int(x1) - 24, 92):
        rect(draw, x - 3, y0, x + 3, y1, 148)


def _paste_center_cutout(lane: Image.Image, emblem: Image.Image, size_px: float = 118.0) -> Image.Image:
    bbox = emblem.getbbox()
    if not bbox:
        return lane
    crop = emblem.crop(bbox)
    cw, ch = crop.size
    scale = sc(size_px) / max(cw, ch)
    nw, nh = max(1, int(cw * scale)), max(1, int(ch * scale))
    r = crop.resize((nw, nh), Image.LANCZOS)
    mask = Image.new("L", (S, S), BLACK)
    mask.paste(r, (S // 2 - nw // 2, S // 2 - nh // 2))
    # Clear halo subtly around the icon so it reads razor-sharp against the translucent fill
    halo = mask.filter(ImageFilter.MaxFilter(9))
    out = ImageChops.subtract(lane, halo)
    # Re-stamp crisp black-edged icon inside? No, in vanilla the icon is cut out OR dark silhouette inside gray lane;
    # white highlight rim looks great on stone — let's make it crisp cut-out silhouette (matches vanilla PathCart/PathPioneer!)
    return out


def make_path_straight() -> Image.Image:
    im, d = new_cell()
    _draw_flagstone_fill_v(d, 189, 322, 26, 485)
    _draw_lane_curb_v(d, 144, 165, 26, 485)
    _draw_lane_curb_v(d, 346, 367, 26, 485)
    return im


def make_path_cart() -> Image.Image:
    base = make_path_straight()
    # Slight clean clearing around center for Knight Automaton silhouette
    return _paste_center_cutout(base, make_icon_cart(), size_px=112)


def make_path_pioneer() -> Image.Image:
    base = make_path_straight()
    return _paste_center_cutout(base, make_icon_pioneer(), size_px=112)


def make_path_cross() -> Image.Image:
    im, d = new_cell()
    # Cross translucent flagstone bed
    _draw_flagstone_fill_v(d, 189, 322, 26, 485)
    _draw_flagstone_fill_h(d, 26, 485, 189, 322)
    rect(d, 189, 189, 322, 322, FILL)
    # Center compass diamond
    add_diamond(d, 256, 256, 38, 38, 152)
    add_diamond(d, 256, 256, 22, 22, FILL)
    # 4 corner L-curbs matching exact vanilla offsets (144..165, 346..367)
    for (vx0, vx1, vy0, vy1, hx0, hx1, hy0, hy1) in [
        (144, 165, 26, 165, 26, 165, 144, 165),
        (346, 367, 26, 165, 346, 485, 144, 165),
        (144, 165, 346, 485, 26, 165, 346, 367),
        (346, 367, 346, 485, 346, 485, 346, 367),
    ]:
        rect(d, vx0, vy0, vx1, vy1, WHITE)
        rect(d, hx0, hy0, hx1, hy1, WHITE)
    # Corner lozenge pips
    for cx, cy in [(154.5, 154.5), (356.5, 154.5), (154.5, 356.5), (356.5, 356.5)]:
        add_diamond(d, cx, cy, 10, 10, FILL)
    return im


def make_path_corner() -> Image.Image:
    im, d = new_cell()
    # Top-to-right L-turn matching exact vanilla coordinates
    _draw_flagstone_fill_v(d, 189, 322, 26, 322)
    _draw_flagstone_fill_h(d, 189, 485, 189, 322)
    rect(d, 189, 189, 322, 322, FILL)
    # Outer L-curb (left + bottom)
    rect(d, 144, 26, 165, 367, WHITE)
    rect(d, 144, 346, 485, 367, WHITE)
    # Inner L-curb (top-right corner)
    rect(d, 346, 26, 367, 165, WHITE)
    rect(d, 346, 144, 485, 165, WHITE)
    add_diamond(d, 154.5, 356.5, 10, 10, FILL)
    add_diamond(d, 356.5, 154.5, 10, 10, FILL)
    return im


def make_path_split() -> Image.Image:
    im, d = new_cell()
    # T-junction: horizontal 26..485 + upward vertical 26..322
    _draw_flagstone_fill_h(d, 26, 485, 189, 322)
    _draw_flagstone_fill_v(d, 189, 322, 26, 189)
    rect(d, 189, 189, 322, 322, FILL)
    # Bottom continuous curb
    _draw_lane_curb_h(d, 26, 485, 346, 367)
    # Top-left & top-right curbs
    rect(d, 144, 26, 165, 165, WHITE)
    rect(d, 26, 144, 165, 165, WHITE)
    rect(d, 346, 26, 367, 165, WHITE)
    rect(d, 346, 144, 485, 165, WHITE)
    add_diamond(d, 154.5, 154.5, 10, 10, FILL)
    add_diamond(d, 356.5, 154.5, 10, 10, FILL)
    return im


def make_path_zebra() -> Image.Image:
    im, d = new_cell()
    for y0, y1 in [(11, 63), (141, 216), (294, 370), (448, 500)]:
        add_chamfer_rect(d, 143, y0, 368, y1, ch=10, fill=WHITE)
    return im


def make_full_zebra() -> Image.Image:
    im, d = new_cell()
    for y0, y1 in [(9, 63), (141, 217), (295, 371), (449, 499)]:
        add_chamfer_rect(d, 14, y0, 500, y1, ch=10, fill=WHITE)
    return im


# ---------------------------------------------------------------------------
# Solid & Dashed Surveyor Lines (exact vanilla coordinates!)
# ---------------------------------------------------------------------------
def make_line_centre() -> Image.Image:
    im, d = new_cell()
    rect(d, 245, 26, 266, 485, WHITE)
    # Crisp mason diamond pips along the surveyor chalk line
    for y in (128, 256, 384):
        add_diamond(d, 255.5, y, 16, 16, WHITE)
        add_diamond(d, 255.5, y, 6, 6, BLACK)
    return im


def make_line_cross() -> Image.Image:
    im, d = new_cell()
    rect(d, 245, 26, 266, 485, WHITE)
    rect(d, 25, 245, 485, 266, WHITE)
    add_diamond(d, 255.5, 255.5, 24, 24, WHITE)
    add_diamond(d, 255.5, 255.5, 9, 9, BLACK)
    return im


def make_line_centre_corner() -> Image.Image:
    im, d = new_cell()
    rect(d, 245, 26, 266, 266, WHITE)
    rect(d, 245, 245, 485, 266, WHITE)
    add_diamond(d, 255.5, 255.5, 20, 20, WHITE)
    add_diamond(d, 255.5, 255.5, 7, 7, BLACK)
    return im


def make_line_split() -> Image.Image:
    im, d = new_cell()
    rect(d, 25, 245, 485, 266, WHITE)
    rect(d, 245, 26, 266, 266, WHITE)
    add_diamond(d, 255.5, 255.5, 20, 20, WHITE)
    add_diamond(d, 255.5, 255.5, 7, 7, BLACK)
    return im


def make_line_side() -> Image.Image:
    im, d = new_cell()
    rect(d, 26, 26, 36, 485, WHITE)
    rect(d, 42, 26, 45, 485, WHITE)  # fine double-scribe chalk line
    return im


def make_line_double() -> Image.Image:
    im, d = new_cell()
    rect(d, 26, 26, 36, 485, WHITE)
    rect(d, 42, 26, 45, 485, WHITE)
    rect(d, 476, 26, 486, 485, WHITE)
    rect(d, 467, 26, 470, 485, WHITE)
    return im


def make_line_side_corner() -> Image.Image:
    im, d = new_cell()
    rect(d, 26, 26, 36, 485, WHITE)
    rect(d, 42, 26, 45, 469, WHITE)
    rect(d, 26, 475, 485, 485, WHITE)
    rect(d, 42, 466, 485, 469, WHITE)
    add_diamond(d, 35, 476, 10, 10, WHITE)
    return im


def make_dotted_centre() -> Image.Image:
    im, d = new_cell()
    for y0, y1 in [(55, 149), (208, 303), (362, 456)]:
        add_chamfer_v_dash(d, 246, 265, y0, y1, tip=8)
    return im


def make_dotted_cross() -> Image.Image:
    im, d = new_cell()
    for y0, y1 in [(55, 149), (208, 303), (362, 456)]:
        add_chamfer_v_dash(d, 246, 265, y0, y1, tip=8)
    for x0, x1 in [(55, 149), (208, 303), (362, 456)]:
        add_chamfer_h_dash(d, x0, x1, 246, 265, tip=8)
    add_diamond(d, 255.5, 255.5, 16, 16, WHITE)
    return im


def make_dotted_centre_corner() -> Image.Image:
    im, d = new_cell()
    for y0, y1 in [(56, 150), (210, 266)]:
        add_chamfer_v_dash(d, 246, 265, y0, y1, tip=7)
    for x0, x1 in [(246, 303), (362, 456)]:
        add_chamfer_h_dash(d, x0, x1, 246, 266, tip=7)
    rect(d, 246, 246, 265, 266, WHITE)
    return im


def make_dotted_split() -> Image.Image:
    im, d = new_cell()
    for x0, x1 in [(55, 149), (208, 303), (362, 456)]:
        add_chamfer_h_dash(d, x0, x1, 246, 266, tip=7)
    for y0, y1 in [(56, 150), (210, 266)]:
        add_chamfer_v_dash(d, 246, 265, y0, y1, tip=7)
    rect(d, 246, 246, 265, 266, WHITE)
    return im


def make_dotted_side() -> Image.Image:
    im, d = new_cell()
    for y0, y1 in [(55, 149), (208, 303), (362, 456)]:
        add_chamfer_v_dash(d, 16, 35, y0, y1, tip=8)
    return im


def make_dotted_double() -> Image.Image:
    im, d = new_cell()
    for y0, y1 in [(55, 149), (208, 303), (362, 456)]:
        add_chamfer_v_dash(d, 16, 35, y0, y1, tip=8)
        add_chamfer_v_dash(d, 475, 494, y0, y1, tip=8)
    return im


def make_dotted_side_corner() -> Image.Image:
    im, d = new_cell()
    for y0, y1 in [(55, 149), (208, 303), (362, 456)]:
        add_chamfer_v_dash(d, 16, 35, y0, y1, tip=8)
    for x0, x1 in [(55, 149), (208, 303), (362, 456)]:
        add_chamfer_h_dash(d, x0, x1, 475, 494, tip=8)
    return im


# ---------------------------------------------------------------------------
# Yard Ward Zones (heraldic diagonal bendy stripes with crisp double frame)
# ---------------------------------------------------------------------------
def _make_zone_box(x0: float, y0: float, x1: float, y1: float) -> Image.Image:
    # Draw diagonal bendy hatching into a clipped region
    stripe = Image.new("L", (S, S), BLACK)
    ds = ImageDraw.Draw(stripe)
    pitch = 92.0
    width = 40.0
    for off in range(-512, 1024, int(pitch)):
        poly = pts([(off, 0), (off + width, 0), (off + width - 512, 512), (off - 512, 512)])
        ds.polygon(poly, fill=WHITE)

    mask = Image.new("L", (S, S), BLACK)
    dm = ImageDraw.Draw(mask)
    rect(dm, x0 + 10, y0 + 10, x1 - 10, y1 - 10, WHITE)
    out = ImageChops.multiply(stripe, mask)

    d = ImageDraw.Draw(out)
    # Crisp outer chalk frame + subtle inner hairline clearance
    d.rectangle([sc(x0), sc(y0), sc(x1), sc(y1)], outline=WHITE, width=sc(6))
    # Corner diamond studs when box is wide enough
    if (x1 - x0) >= 120 and (y1 - y0) >= 120:
        for cx, cy in [(x0 + 12, y0 + 12), (x1 - 12, y0 + 12), (x0 + 12, y1 - 12), (x1 - 12, y1 - 12)]:
            add_diamond(d, cx, cy, 8, 8, WHITE)
    return out


def make_zone_full() -> Image.Image:
    return _make_zone_box(26, 26, 485, 485)


def make_zone_half() -> Image.Image:
    return _make_zone_box(26, 26, 255, 485)


def make_zone_quarter() -> Image.Image:
    return _make_zone_box(26, 26, 255, 255)


def make_zone_line() -> Image.Image:
    return _make_zone_box(26, 26, 54, 485)


# ---------------------------------------------------------------------------
# Medieval Broadhead Wayfinder Arrows
# ---------------------------------------------------------------------------
def make_arrow_straight() -> Image.Image:
    im, d = new_cell()
    # Broadhead spear arrow pointing UP with flared barbs + solid shaft + notched fletch tail
    d.polygon(
        pts([
            (256, 68),
            (384, 224),
            (318, 212),
            (306, 200),
            (304, 444),
            (256, 412),
            (208, 444),
            (206, 200),
            (194, 212),
            (128, 224),
        ]),
        fill=WHITE,
    )
    # Central fuller groove diamond for medieval character
    add_diamond(d, 256, 232, 16, 42, BLACK)
    return im


def make_arrow_right() -> Image.Image:
    im, d = new_cell()
    # Smooth curved broadhead turn arrow sweeping UP then RIGHT
    # Quarter-circle annulus centered at (302, 290), outer R=122, inner R=42
    d.pieslice([sc(180), sc(168), sc(424), sc(412)], 180, 270, fill=WHITE)
    d.pieslice([sc(260), sc(248), sc(344), sc(332)], 180, 270, fill=BLACK)
    # Bottom stem aligned seamlessly to (180..260)
    d.polygon(pts([(180, 288), (260, 288), (260, 444), (220, 414), (180, 444)]), fill=WHITE)
    # Horizontal top arm aligned seamlessly to (168..248)
    rect(d, 300, 168, 344, 248, WHITE)
    # Broadhead pointing RIGHT
    d.polygon(
        pts([
            (440, 208),
            (316, 102),
            (328, 160),
            (336, 174),
            (336, 242),
            (328, 256),
            (316, 314),
        ]),
        fill=WHITE,
    )
    return im


def make_arrow_left() -> Image.Image:
    return make_arrow_right().transpose(Image.FLIP_LEFT_RIGHT)


def make_arrow_back() -> Image.Image:
    im, d = new_cell()
    # Smooth U-turn arrow: arc centered at (256, 206), outer R=118, inner R=44
    d.pieslice([sc(138), sc(88), sc(374), sc(324)], 180, 360, fill=WHITE)
    d.pieslice([sc(212), sc(162), sc(300), sc(250)], 180, 360, fill=BLACK)
    # Right rising stem aligned seamlessly to (300..374) with notched tail
    d.polygon(pts([(300, 204), (374, 204), (374, 430), (337, 400), (300, 430)]), fill=WHITE)
    # Left descending stem aligned seamlessly to (138..212) into broadhead pointing DOWN
    rect(d, 138, 204, 212, 304, WHITE)
    d.polygon(
        pts([
            (175, 436),
            (84, 290),
            (136, 302),
            (144, 298),
            (206, 298),
            (214, 302),
            (266, 290),
        ]),
        fill=WHITE,
    )
    return im


# ---------------------------------------------------------------------------
# Guild Numerals (carved serif 0-9; period dot on 6. and 9.)
# ---------------------------------------------------------------------------
def make_number(digit: str) -> Image.Image:
    im, d = new_cell()
    label = f"{digit}." if digit in ("6", "9") else digit
    font = load_serif_font(sc(380))
    bbox = d.textbbox((0, 0), label, font=font)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    x = (S - tw) // 2 - bbox[0]
    y = (S - th) // 2 - bbox[1] - sc(8)
    d.text((x, y), label, fill=WHITE, font=font)
    return im


# ---------------------------------------------------------------------------
# Medieval Guild Marks & Transport Emblems
# ---------------------------------------------------------------------------
def make_icon_steam_coach() -> Image.Image:
    """33: Steam Coach (replaces Tractor)."""
    im, d = new_cell()
    # Rear large spoked wheel + front smaller wheel
    for cx, cy, r, ir in [(178, 358, 70, 42), (358, 376, 52, 28)]:
        d.ellipse([sc(cx - r), sc(cy - r), sc(cx + r), sc(cy + r)], fill=WHITE)
        d.ellipse([sc(cx - ir), sc(cy - ir), sc(cx + ir), sc(cy + ir)], fill=BLACK)
        d.ellipse([sc(cx - 14), sc(cy - 14), sc(cx + 14), sc(cy + 14)], fill=WHITE)
        for a in range(0, 360, 45):
            rad = math.radians(a)
            d.line([pt(cx, cy), pt(cx + math.cos(rad) * (ir + 4), cy + math.sin(rad) * (ir + 4))], fill=WHITE, width=sc(8))
    # Undercarriage frame
    rect(d, 138, 294, 384, 336, WHITE)
    # Cab box with arched roof
    add_chamfer_rect(d, 108, 174, 240, 306, ch=12, fill=WHITE)
    d.pieslice([sc(102), sc(142), sc(246), sc(206)], 180, 360, fill=WHITE)
    # Cab window cutout
    add_chamfer_rect(d, 132, 198, 216, 256, ch=8, fill=BLACK)
    # Rounded horizontal boiler nose
    rect(d, 232, 212, 372, 306, WHITE)
    d.pieslice([sc(344), sc(212), sc(404), sc(306)], 270, 90, fill=WHITE)
    # Steam dome + tall funnel stack
    d.pieslice([sc(256), sc(180), sc(308), sc(228)], 180, 360, fill=WHITE)
    d.polygon(pts([(336, 128), (376, 128), (366, 224), (346, 224)]), fill=WHITE)
    rect(d, 328, 114, 384, 132, WHITE)
    # Steam puff circles
    d.ellipse([sc(322), sc(74), sc(360), sc(108)], fill=WHITE)
    d.ellipse([sc(288), sc(58), sc(330), sc(96)], fill=WHITE)
    return im


def make_icon_cargo_wain() -> Image.Image:
    """41: Heavy Steam-Wain (replaces Truck)."""
    im, d = new_cell()
    # Heavy rear double wheels + front wheel
    for cx, cy, r, ir in [(148, 366, 56, 32), (262, 366, 56, 32), (392, 374, 48, 26)]:
        d.ellipse([sc(cx - r), sc(cy - r), sc(cx + r), sc(cy + r)], fill=WHITE)
        d.ellipse([sc(cx - ir), sc(cy - ir), sc(cx + ir), sc(cy + ir)], fill=BLACK)
        d.ellipse([sc(cx - 12), sc(cy - 12), sc(cx + 12), sc(cy + 12)], fill=WHITE)
        for a in range(0, 360, 60):
            rad = math.radians(a)
            d.line([pt(cx, cy), pt(cx + math.cos(rad) * (ir + 3), cy + math.sin(rad) * (ir + 3))], fill=WHITE, width=sc(7))
    # Iron freight bed + arched timber cargo ribs
    rect(d, 76, 294, 434, 332, WHITE)
    add_chamfer_rect(d, 78, 162, 316, 296, ch=14, fill=WHITE)
    # Ribbed side planks cutout
    for x in (118, 174, 230):
        rect(d, x, 192, x + 28, 274, BLACK)
    # Cab + boiler prow + smokestack
    add_chamfer_rect(d, 328, 184, 412, 298, ch=10, fill=WHITE)
    add_chamfer_rect(d, 344, 206, 396, 250, ch=6, fill=BLACK)
    rect(d, 404, 224, 438, 298, WHITE)
    rect(d, 396, 134, 420, 226, WHITE)
    rect(d, 388, 122, 428, 138, WHITE)
    return im


def make_icon_explorer() -> Image.Image:
    """37: Scout Carriage (replaces Explorer)."""
    im, d = new_cell()
    # Two agile high-spoke wheels
    for cx, cy, r, ir in [(144, 354, 62, 38), (376, 354, 62, 38)]:
        d.ellipse([sc(cx - r), sc(cy - r), sc(cx + r), sc(cy + r)], fill=WHITE)
        d.ellipse([sc(cx - ir), sc(cy - ir), sc(cx + ir), sc(cy + ir)], fill=BLACK)
        d.ellipse([sc(cx - 12), sc(cy - 12), sc(cx + 12), sc(cy + 12)], fill=WHITE)
        for a in range(0, 360, 45):
            rad = math.radians(a)
            d.line([pt(cx, cy), pt(cx + math.cos(rad) * (ir + 4), cy + math.sin(rad) * (ir + 4))], fill=WHITE, width=sc(7))
    # Swept low carriage chassis
    d.polygon(pts([(98, 290), (146, 232), (318, 232), (416, 280), (416, 316), (98, 316)]), fill=WHITE)
    # Canopy arch + scout seat back
    d.arc([sc(158), sc(142), sc(312), sc(292)], 180, 360, fill=WHITE, width=sc(18))
    rect(d, 166, 206, 184, 240, WHITE)
    rect(d, 292, 206, 310, 240, WHITE)
    # Front lantern prow
    add_diamond(d, 412, 246, 22, 26, WHITE)
    add_diamond(d, 412, 246, 9, 12, BLACK)
    return im


def make_icon_cart() -> Image.Image:
    """45: Knight / Clockwork Automaton silhouette (front-facing)."""
    im, d = new_cell()
    # Crested knight helm
    d.pieslice([sc(196), sc(86), sc(316), sc(204)], 180, 360, fill=WHITE)
    rect(d, 196, 142, 316, 204, WHITE)
    # Plume crest
    d.polygon(pts([(256, 52), (288, 92), (256, 106), (224, 92)]), fill=WHITE)
    # Visor T-slit cutout
    rect(d, 214, 152, 298, 168, BLACK)
    rect(d, 248, 164, 264, 194, BLACK)
    # Broad armored torso & rounded pauldrons
    d.ellipse([sc(132), sc(212), sc(222), sc(298)], fill=WHITE)
    d.ellipse([sc(290), sc(212), sc(380), sc(298)], fill=WHITE)
    d.polygon(pts([(164, 220), (348, 220), (332, 342), (180, 342)]), fill=WHITE)
    # Heraldic chest shield cutout
    d.polygon(pts([(256, 246), (294, 264), (286, 306), (256, 326), (226, 306), (218, 264)]), fill=BLACK)
    add_diamond(d, 256, 282, 16, 22, WHITE)
    # Side wheels (clearly identifies as wheeled Automaton cart!)
    for cx in (154, 358):
        add_chamfer_rect(d, cx - 28, 336, cx + 28, 434, ch=14, fill=WHITE)
        rect(d, cx - 10, 356, cx + 10, 414, BLACK)
    # Axle & base bar
    rect(d, 174, 352, 338, 396, WHITE)
    return im


def make_icon_pioneer() -> Image.Image:
    """46: Hooded Guild Artificer emblem."""
    im, d = new_cell()
    # Pointed medieval hood + face recess
    d.polygon(pts([(256, 70), (344, 156), (338, 242), (174, 242), (168, 156)]), fill=WHITE)
    d.ellipse([sc(206), sc(142), sc(306), sc(232)], fill=BLACK)
    # Inner face / goggles brow bar
    d.ellipse([sc(218), sc(160), sc(294), sc(224)], fill=WHITE)
    # Shoulders & collared guild mantle
    d.polygon(pts([(104, 424), (132, 290), (206, 252), (306, 252), (380, 290), (408, 424)]), fill=WHITE)
    # Collar V-seam cutout
    d.polygon(pts([(256, 312), (212, 256), (300, 256)]), fill=BLACK)
    # Guild sash diamond
    add_diamond(d, 256, 358, 22, 28, BLACK)
    return im


def make_icon_storage() -> Image.Image:
    """34: Bound Oak Guild Chest (replaces Storage)."""
    im, d = new_cell()
    # Arched chest lid
    d.pieslice([sc(96), sc(126), sc(416), sc(286)], 180, 360, fill=WHITE)
    # Main rectangular chest body
    add_chamfer_rect(d, 96, 218, 416, 404, ch=12, fill=WHITE)
    # Lid seam
    rect(d, 94, 206, 418, 224, BLACK)
    # Side iron band cutouts (so straps pop!)
    rect(d, 146, 134, 170, 396, BLACK)
    rect(d, 342, 134, 366, 396, BLACK)
    rect(d, 152, 130, 164, 400, WHITE)
    rect(d, 348, 130, 360, 400, WHITE)
    # Central lock escutcheon
    add_chamfer_rect(d, 222, 198, 290, 286, ch=10, fill=BLACK)
    add_chamfer_rect(d, 232, 208, 280, 276, ch=8, fill=WHITE)
    d.ellipse([sc(245), sc(224), sc(267), sc(246)], fill=BLACK)
    d.polygon(pts([(256, 240), (266, 266), (246, 266)]), fill=BLACK)
    return im


def make_icon_nuclear() -> Image.Image:
    """35: Arcane Mana Hazard Sigil (replaces Nuclear trefoil)."""
    im, d = new_cell()
    cx, cy = 256.0, 256.0
    # Outer arcane warning circle
    d.ellipse([sc(cx - 196), sc(cy - 196), sc(cx + 196), sc(cy + 196)], outline=WHITE, width=sc(22))
    # 3 sharp arcane rune blades radiating from center (homage to classic warning readability!)
    for base_deg in (90, 210, 330):
        a0 = math.radians(base_deg - 24)
        a1 = math.radians(base_deg + 24)
        amid = math.radians(base_deg)
        pts_tri = [
            (cx + math.cos(a0) * 58, cy - math.sin(a0) * 58),
            (cx + math.cos(a0) * 144, cy - math.sin(a0) * 144),
            (cx + math.cos(amid) * 164, cy - math.sin(amid) * 164),
            (cx + math.cos(a1) * 144, cy - math.sin(a1) * 144),
            (cx + math.cos(a1) * 58, cy - math.sin(a1) * 58),
        ]
        d.polygon(pts(pts_tri), fill=WHITE)
    # Center glowing mana diamond inside black moat
    d.ellipse([sc(cx - 52), sc(cy - 52), sc(cx + 52), sc(cy + 52)], fill=BLACK)
    add_diamond(d, cx, cy, 34, 34, WHITE)
    # Three subtle arcane rune pips between blades on the outer ring
    for deg in (30, 150, 270):
        rad = math.radians(deg)
        px = cx + math.cos(rad) * 196
        py = cy - math.sin(rad) * 196
        add_diamond(d, px, py, 20, 20, BLACK)
        add_diamond(d, px, py, 13, 13, WHITE)
    return im


def make_icon_power() -> Image.Image:
    """38: Aether Rune Bolt (replaces Power lightning)."""
    im, d = new_cell()
    d.polygon(
        pts([
            (296, 62),
            (136, 286),
            (244, 286),
            (212, 452),
            (378, 224),
            (268, 224),
        ]),
        fill=WHITE,
    )
    # Small diamond core notch for rune flair
    add_diamond(d, 256, 256, 12, 20, BLACK)
    return im


def make_icon_stop_cross() -> Image.Image:
    """39: Gothic Halt Cross (cross pattée tilted 45 deg)."""
    im, d = new_cell()
    # Flared X arms
    for ang in (45, 135, 225, 315):
        rad = math.radians(ang)
        perp = rad + math.pi * 0.5
        p_in_l = (256 + math.cos(rad) * 28 + math.cos(perp) * 32, 256 + math.sin(rad) * 28 + math.sin(perp) * 32)
        p_in_r = (256 + math.cos(rad) * 28 - math.cos(perp) * 32, 256 + math.sin(rad) * 28 - math.sin(perp) * 32)
        p_out_r = (256 + math.cos(rad) * 184 - math.cos(perp) * 62, 256 + math.sin(rad) * 184 - math.sin(perp) * 62)
        p_tip = (256 + math.cos(rad) * 158, 256 + math.sin(rad) * 158)
        p_out_l = (256 + math.cos(rad) * 184 + math.cos(perp) * 62, 256 + math.sin(rad) * 184 + math.sin(perp) * 62)
        d.polygon(pts([p_in_l, p_out_l, p_tip, p_out_r, p_in_r]), fill=WHITE)
    d.ellipse([sc(208), sc(208), sc(304), sc(304)], fill=WHITE)
    add_diamond(d, 256, 256, 24, 24, BLACK)
    return im


def make_icon_factory() -> Image.Image:
    """42: Crenellated Guild Workshop & Chimney."""
    im, d = new_cell()
    # Tall brick foundry chimney on left
    d.polygon(pts([(104, 108), (168, 108), (180, 398), (92, 398)]), fill=WHITE)
    rect(d, 96, 94, 176, 114, WHITE)
    # Main crenellated guild hall
    rect(d, 176, 232, 418, 398, WHITE)
    # Crisp battlements / merlons across top
    for x in (176, 240, 304, 368):
        rect(d, x, 190, x + 50, 236, WHITE)
    # Arched forge gate cutout
    d.pieslice([sc(242), sc(284), sc(338), sc(380)], 180, 360, fill=BLACK)
    rect(d, 242, 330, 338, 400, BLACK)
    # Two glowing lancet window cutouts
    for x in (198, 356):
        rect(d, x, 272, x + 28, 326, BLACK)
        d.pieslice([sc(x), sc(258), sc(x + 28), sc(288)], 180, 360, fill=BLACK)
    # Ground plinth
    rect(d, 76, 394, 436, 416, WHITE)
    return im


def make_icon_liquid() -> Image.Image:
    """43: Alchemical Vial / Drop emblem."""
    im, d = new_cell()
    # Classic plump droplet with sleek curved neck
    d.ellipse([sc(142), sc(200), sc(370), sc(428)], fill=WHITE)
    d.polygon(pts([(256, 72), (360, 268), (152, 268)]), fill=WHITE)
    # Inner specular crescent cutout for crisp readability
    d.pieslice([sc(176), sc(234), sc(336), sc(394)], 115, 215, fill=BLACK)
    d.ellipse([sc(196), sc(242), sc(336), sc(382)], fill=WHITE)
    return im


def make_icon_parking() -> Image.Image:
    """48: Coach Bay — Bold serif 'P' inside a heraldic heater shield."""
    im, d = new_cell()
    # Outer heater shield outline
    shield_out = [(108, 86), (404, 86), (404, 248), (366, 344), (256, 444), (146, 344), (108, 248)]
    shield_in = [(136, 114), (376, 114), (376, 244), (344, 326), (256, 408), (168, 326), (136, 244)]
    d.polygon(pts(shield_out), fill=WHITE)
    d.polygon(pts(shield_in), fill=BLACK)
    # Bold serif 'P' centered inside
    font = load_serif_font(sc(275))
    bbox = d.textbbox((0, 0), "P", font=font)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    d.text(((S - tw) // 2 - bbox[0] + sc(8), (S - th) // 2 - bbox[1] - sc(18)), "P", fill=WHITE, font=font)
    return im


def make_icon_remover() -> Image.Image:
    """Mason's Scrub Brush / Chalk Eraser icon for Clear Stencil descriptors."""
    im, d = new_cell()
    # Wooden brush handle at diagonal
    poly_handle = [(270, 260), (416, 114), (446, 144), (300, 290)]
    d.polygon(pts(poly_handle), fill=WHITE)
    # Brush head block
    d.polygon(pts([(142, 232), (294, 384), (336, 342), (184, 190)]), fill=WHITE)
    # Swept bristles fanning down-left
    d.polygon(pts([(82, 336), (234, 424), (290, 392), (136, 238)]), fill=WHITE)
    # Bristle separator lines
    for t in (0.2, 0.4, 0.6, 0.8):
        x0 = 136 + (290 - 136) * t
        y0 = 238 + (392 - 238) * t
        x1 = 82 + (234 - 82) * t
        y1 = 336 + (424 - 336) * t
        d.line([pt(x0, y0), pt(x1, y1)], fill=BLACK, width=sc(8))
    # Subtle chalk dust flecks
    for cx, cy, r in [(100, 178, 12), (144, 124, 16), (218, 110, 10), (368, 382, 12)]:
        d.ellipse([sc(cx - r), sc(cy - r), sc(cx + r), sc(cy + r)], fill=WHITE)
    return im


# ---------------------------------------------------------------------------
# Complete 64-Cell Atlas Table (1-indexed exact vanilla IDs)
# ---------------------------------------------------------------------------
CELL_SPECS: dict[int, tuple[str, Callable[[], Image.Image]]] = {
    1: ("PathStraight", make_path_straight),
    2: ("PathCart", make_path_cart),
    3: ("LineCentre", make_line_centre),
    4: ("DottedCentre", make_dotted_centre),
    5: ("PathCross", make_path_cross),
    6: ("PathPioneer", make_path_pioneer),
    7: ("LineCross", make_line_cross),
    8: ("DottedCross", make_dotted_cross),
    9: ("PathCorner", make_path_corner),
    10: ("PathZebra", make_path_zebra),
    11: ("LineCentreCorner", make_line_centre_corner),
    12: ("DottedCentreCorner", make_dotted_centre_corner),
    13: ("PathSplit", make_path_split),
    14: ("FullZebra", make_full_zebra),
    15: ("LineSplit", make_line_split),
    16: ("DottedSplit", make_dotted_split),
    17: ("ZoneHalf", make_zone_half),
    18: ("DottedDouble", make_dotted_double),
    19: ("DottedSideCorner", make_dotted_side_corner),
    # 20 unused
    21: ("ZoneFull", make_zone_full),
    22: ("LineSideCorner", make_line_side_corner),
    23: ("DottedSide", make_dotted_side),
    # 24 unused
    25: ("ZoneQuarter", make_zone_quarter),
    26: ("LineSide", make_line_side),
    # 27, 28 unused
    29: ("ZoneLine", make_zone_line),
    30: ("LineDouble", make_line_double),
    # 31, 32 unused
    33: ("Icon_Tractor", make_icon_steam_coach),
    34: ("Icon_Storage", make_icon_storage),
    35: ("Icon_Nuclear", make_icon_nuclear),
    36: ("ArrowBack", make_arrow_back),
    37: ("Icon_Explorer", make_icon_explorer),
    38: ("Icon_Power", make_icon_power),
    39: ("Icon_StopCross", make_icon_stop_cross),
    40: ("ArrowRight", make_arrow_right),
    41: ("Icon_Truck", make_icon_cargo_wain),
    42: ("Icon_Factory", make_icon_factory),
    43: ("Icon_Liquid", make_icon_liquid),
    44: ("ArrowLeft", make_arrow_left),
    45: ("Icon_Cart", make_icon_cart),
    46: ("Icon_Pioneer", make_icon_pioneer),
    47: ("ArrowStraight", make_arrow_straight),
    48: ("Icon_Parking", make_icon_parking),
    49: ("Number0", lambda: make_number("0")),
    50: ("Number4", lambda: make_number("4")),
    51: ("Number8", lambda: make_number("8")),
    52: ("NO_Cart", lambda: apply_ban_ring(make_icon_cart())),
    53: ("Number1", lambda: make_number("1")),
    54: ("Number5", lambda: make_number("5")),
    55: ("Number9", lambda: make_number("9")),
    56: ("NO_ArrowLeft", lambda: apply_ban_ring(make_arrow_left())),
    57: ("Number2", lambda: make_number("2")),
    58: ("Number6", lambda: make_number("6")),
    59: ("NO_Parking", lambda: apply_ban_ring(make_icon_parking())),
    60: ("NO_ArrowRight", lambda: apply_ban_ring(make_arrow_right())),
    61: ("Number3", lambda: make_number("3")),
    62: ("Number7", lambda: make_number("7")),
    63: ("NO_Pioneer", lambda: apply_ban_ring(make_icon_pioneer())),
    64: ("NO_ArrowStraight", lambda: apply_ban_ring(make_arrow_straight())),
}


# ---------------------------------------------------------------------------
# Customizer Pattern Preview Icon Builder (RGBA white chalk + subtle drop shadow)
# ---------------------------------------------------------------------------
def build_preview_icon(mask_l: Image.Image, out_size: int = 512, tint: tuple[int, int, int] = (244, 238, 224)) -> Image.Image:
    # Resize mask down to out_size with tight clean margins matching vanilla Customizer cards
    pad = int(round(out_size * 0.08))
    inner = out_size - 2 * pad
    # Preserve full cell framing for lines/zones/paths so edge lines sit cleanly on tile sides!
    small = mask_l.resize((inner, inner), Image.LANCZOS)
    canvas_a = Image.new("L", (out_size, out_size), 0)
    canvas_a.paste(small, (pad, pad))

    # Subtle dark outline halo so white/ivory chalk reads even over bright UI tiles
    shadow_a = canvas_a.filter(ImageFilter.GaussianBlur(radius=max(1, out_size // 96)))
    shadow_a = shadow_a.point(lambda p: min(255, int(p * 0.65)))
    bg = Image.new("RGBA", (out_size, out_size), (18, 16, 14, 0))
    bg.putalpha(shadow_a)

    fg = Image.new("RGBA", (out_size, out_size), (*tint, 255))
    fg.putalpha(canvas_a)
    return Image.alpha_composite(bg, fg)


# ---------------------------------------------------------------------------
# Guild Shop 3D Isometric Foundation Slab Showcase Icons (8 distinct cards!)
# ---------------------------------------------------------------------------
def _perspective_coeffs(dst: list[tuple[float, float]], src: list[tuple[float, float]]) -> list[float]:
    # Solve PIL PERSPECTIVE transform coefficients mapping dst -> src
    matrix = []
    for (x, y), (u, v) in zip(dst, src):
        matrix.append([x, y, 1, 0, 0, 0, -u * x, -u * y])
        matrix.append([0, 0, 0, x, y, 1, -v * x, -v * y])
    A = np.array(matrix, dtype=np.float64)
    B = np.array([c for uv in src for c in uv], dtype=np.float64)
    return np.linalg.solve(A, B).tolist()


def _load_tex_tile(key: str, size: int = 512) -> Image.Image:
    im = Image.open(FOUNDATION_TEX[key]).convert("RGB")
    im = im.resize((size, size), Image.LANCZOS)
    return im


def render_shop_slab_icon(
    tex_key: str,
    overlay_fn: Callable[[], Image.Image],
    chalk_rgb: tuple[int, int, int] = (248, 240, 220),
    chalk_opacity: float = 0.96,
    slab_tint: tuple[float, float, float] = (1.0, 1.0, 1.0),
    out_size: int = 512,
) -> Image.Image:
    """Render an isometric chamfered foundation slab with perspective-mapped medieval stencils."""
    base = Image.new("RGBA", (out_size, out_size), (0, 0, 0, 0))
    sc_s = out_size / 512.0

    # Isometric diamond top face + front-left & front-right chamfered slab sides
    top_n = (256 * sc_s, 68 * sc_s)
    top_e = (470 * sc_s, 198 * sc_s)
    top_s = (256 * sc_s, 332 * sc_s)
    top_w = (42 * sc_s, 198 * sc_s)
    thickness = 104 * sc_s
    bot_e = (top_e[0], top_e[1] + thickness)
    bot_s = (top_s[0], top_s[1] + thickness)
    bot_w = (top_w[0], top_w[1] + thickness)

    # Soft grounded drop shadow
    shad = Image.new("RGBA", (out_size, out_size), (0, 0, 0, 0))
    ds = ImageDraw.Draw(shad)
    ds.polygon(
        [(bot_w[0] + 6 * sc_s, bot_w[1] + 18 * sc_s), (bot_s[0], bot_s[1] + 24 * sc_s),
         (bot_e[0] - 6 * sc_s, bot_e[1] + 18 * sc_s), (top_n[0], top_n[1] + thickness + 12 * sc_s)],
        fill=(0, 0, 0, 125),
    )
    shad = shad.filter(ImageFilter.GaussianBlur(radius=14 * sc_s))
    base = Image.alpha_composite(base, shad)

    # Load stone texture and compose stencil chalk overlay directly onto the flat 512x512 face
    tex = _load_tex_tile(tex_key, 512)
    arr = np.array(tex, dtype=np.float32)
    arr[..., 0] *= slab_tint[0]
    arr[..., 1] *= slab_tint[1]
    arr[..., 2] *= slab_tint[2]
    # Slight top-face warm lighting lift
    top_face = Image.fromarray(np.clip(arr * 1.12, 0, 255).astype(np.uint8), "RGB")

    # Apply chalk stencil overlay onto the flat top texture
    ov_l = overlay_fn().resize((512, 512), Image.LANCZOS)
    ov_arr = np.array(ov_l, dtype=np.float32) / 255.0
    # Add tiny chalk grain so it feels physically chalked onto stone
    rng = np.random.default_rng(42)
    grain = 0.88 + 0.12 * rng.random(ov_arr.shape)
    alpha = np.clip(ov_arr * chalk_opacity * grain, 0.0, 1.0)[..., None]
    tf_arr = np.array(top_face, dtype=np.float32)
    chalk_c = np.array(chalk_rgb, dtype=np.float32)[None, None, :]
    blended = tf_arr * (1.0 - alpha) + chalk_c * alpha
    top_with_stencil = Image.fromarray(np.clip(blended, 0, 255).astype(np.uint8), "RGB")

    # Warp top face into isometric diamond
    src_quad = [(0, 0), (512, 0), (512, 512), (0, 512)]
    dst_top = [top_n, top_e, top_s, top_w]
    coeffs_top = _perspective_coeffs(dst_top, src_quad)
    warped_top = top_with_stencil.transform((out_size, out_size), Image.PERSPECTIVE, coeffs_top, Image.BICUBIC)
    mask_top = Image.new("L", (out_size, out_size), 0)
    ImageDraw.Draw(mask_top).polygon(dst_top, fill=255)
    base.paste(warped_top, (0, 0), mask_top)

    # Side left (warm mid shadow)
    left_tex = Image.fromarray(np.clip(arr * 0.68, 0, 255).astype(np.uint8), "RGB")
    dst_left = [top_w, top_s, bot_s, bot_w]
    src_side = [(0, 220), (512, 220), (512, 340), (0, 340)]
    warped_l = left_tex.transform((out_size, out_size), Image.PERSPECTIVE, _perspective_coeffs(dst_left, src_side), Image.BICUBIC)
    mask_l = Image.new("L", (out_size, out_size), 0)
    ImageDraw.Draw(mask_l).polygon(dst_left, fill=255)
    base.paste(warped_l, (0, 0), mask_l)

    # Side right (cooler deeper shadow)
    right_arr = arr.copy()
    right_arr[..., 0] *= 0.44
    right_arr[..., 1] *= 0.46
    right_arr[..., 2] *= 0.50
    right_tex = Image.fromarray(np.clip(right_arr, 0, 255).astype(np.uint8), "RGB")
    dst_right = [top_s, top_e, bot_e, bot_s]
    warped_r = right_tex.transform((out_size, out_size), Image.PERSPECTIVE, _perspective_coeffs(dst_right, src_side), Image.BICUBIC)
    mask_r = Image.new("L", (out_size, out_size), 0)
    ImageDraw.Draw(mask_r).polygon(dst_right, fill=255)
    base.paste(warped_r, (0, 0), mask_r)

    # Crisp specular bevel rim along top ridges + dark silhouette outline
    edge = Image.new("RGBA", (out_size, out_size), (0, 0, 0, 0))
    de = ImageDraw.Draw(edge)
    de.line([top_w, top_n, top_e], fill=(255, 248, 228, 120), width=max(1, int(2 * sc_s)))
    de.line([top_w, top_s, top_e], fill=(255, 248, 228, 170), width=max(1, int(2.5 * sc_s)))
    de.line([top_s, bot_s], fill=(0, 0, 0, 95), width=max(1, int(2 * sc_s)))
    de.polygon([top_n, top_e, bot_e, bot_s, bot_w, top_w], outline=(24, 20, 16, 175), width=max(1, int(3 * sc_s)))
    base = Image.alpha_composite(base, edge)

    return base


def _compose_quad(tl: Image.Image, tr: Image.Image, bl: Image.Image, br: Image.Image, pad: int = 16) -> Image.Image:
    out = Image.new("L", (S, S), BLACK)
    half = S // 2 - pad
    for im, (px, py) in [
        (tl, (pad // 2, pad // 2)),
        (tr, (S // 2 + pad // 2, pad // 2)),
        (bl, (pad // 2, S // 2 + pad // 2)),
        (br, (S // 2 + pad // 2, S // 2 + pad // 2)),
    ]:
        out.paste(im.resize((half, half), Image.LANCZOS), (px, py))
    return out


def _compose_shop_arrows() -> Image.Image:
    return _compose_quad(make_arrow_straight(), make_arrow_right(), make_arrow_left(), apply_ban_ring(make_arrow_straight()), pad=12)


def _compose_shop_dotlines() -> Image.Image:
    return _compose_quad(make_dotted_cross(), make_dotted_centre(), make_dotted_centre_corner(), make_dotted_double(), pad=8)


def _compose_shop_fulllines() -> Image.Image:
    return _compose_quad(make_line_cross(), make_line_centre(), make_line_split(), make_line_double(), pad=8)


def _compose_shop_pathways() -> Image.Image:
    return _compose_quad(make_path_cross(), make_path_straight(), make_path_corner(), make_path_zebra(), pad=8)


def _compose_shop_zones() -> Image.Image:
    return _compose_quad(make_zone_full(), make_zone_half(), make_zone_quarter(), make_zone_full(), pad=10)


def _compose_shop_numbers() -> Image.Image:
    return _compose_quad(make_number("1"), make_number("2"), make_number("3"), make_number("4"), pad=16)


def _compose_shop_factory_icons() -> Image.Image:
    return _compose_quad(make_icon_factory(), make_icon_power(), make_icon_nuclear(), make_icon_storage(), pad=14)


def _compose_shop_transport_icons() -> Image.Image:
    return _compose_quad(make_icon_steam_coach(), make_icon_cargo_wain(), make_icon_cart(), make_icon_parking(), pad=14)


def main() -> None:
    ATLAS_OUT.parent.mkdir(parents=True, exist_ok=True)
    PAT_ICONS_DIR.mkdir(parents=True, exist_ok=True)
    SHOP_ICONS_DIR.mkdir(parents=True, exist_ok=True)

    atlas = Image.new("L", (4096, 4096), BLACK)
    rendered_cells: dict[int, tuple[str, Image.Image]] = {}

    # 1. Build all 58 active cells into the 4096x4096 atlas + preview icons
    print("Rendering 58 medieval stencil cells...")
    for cid in sorted(CELL_SPECS.keys()):
        name, fn = CELL_SPECS[cid]
        hi = fn()
        rendered_cells[cid] = (name, hi)
        lo = hi.resize((CELL, CELL), Image.LANCZOS)
        r, c = divmod(cid - 1, 8)
        atlas.paste(lo, (c * CELL, r * CELL))

        # Save Customizer UI preview icons (256 & 512)
        for sz in (512, 256):
            ico = build_preview_icon(hi, out_size=sz)
            ico.save(PAT_ICONS_DIR / f"T_Icon_Pat_{name}_{sz}.png")

    # Save Scrub Brush Remover icon (shared by all 7 PatternDesc_Remover* + CBG_PatternRemoval)
    remover_hi = make_icon_remover()
    for sz in (512, 256):
        build_preview_icon(remover_hi, out_size=sz).save(PAT_ICONS_DIR / f"T_Icon_Pat_Remover_{sz}.png")

    atlas.save(ATLAS_OUT, compress_level=6)
    print(f"Saved atlas: {ATLAS_OUT} ({atlas.size}, mode={atlas.mode})")

    # 2. Build 8 distinct Guild Shop Showcase Icons (3D stone slabs with chalked stencils!)
    shop_specs = [
        ("Arrows", "dressed", _compose_shop_arrows, (255, 246, 218), 0.98, (0.90, 0.88, 0.84)),
        ("DotLines", "cobble", _compose_shop_dotlines, (255, 242, 204), 0.98, (0.85, 0.85, 0.88)),
        ("FullLines", "dressed", _compose_shop_fulllines, (245, 248, 255), 0.98, (0.78, 0.80, 0.86)),
        ("Pathways", "cobble", _compose_shop_pathways, (252, 236, 198), 0.98, (0.94, 0.88, 0.80)),
        ("Zones", "marble", _compose_shop_zones, (46, 38, 28), 0.92, (1.02, 1.00, 0.96)),
        ("Number", "timber", _compose_shop_numbers, (255, 240, 196), 0.98, (0.92, 0.86, 0.78)),
        ("IconsFactory", "iron", _compose_shop_factory_icons, (255, 214, 128), 0.98, (0.90, 0.94, 1.00)),
        ("IconsTransport", "dressed", _compose_shop_transport_icons, (255, 248, 230), 0.98, (0.82, 0.76, 0.70)),
    ]
    print("Rendering 8 Guild Shop showcase icons...")
    shop_imgs: list[tuple[str, Image.Image]] = []
    for pack, tex_key, comp_fn, chalk, op, tint in shop_specs:
        im512 = render_shop_slab_icon(tex_key, comp_fn, chalk_rgb=chalk, chalk_opacity=op, slab_tint=tint, out_size=512)
        im512.save(SHOP_ICONS_DIR / f"T_Icon_Shop_Pat_{pack}_512.png")
        im512.resize((256, 256), Image.LANCZOS).save(SHOP_ICONS_DIR / f"T_Icon_Shop_Pat_{pack}_256.png")
        shop_imgs.append((pack, im512))

    # 3. Render QA contact sheets
    # 3a. 8x8 atlas labeled grid
    qa_atlas = atlas.resize((1280, 1280), Image.LANCZOS).convert("RGB")
    da = ImageDraw.Draw(qa_atlas)
    lbl_font = load_serif_font(12)
    step = 160
    for i in range(64):
        r, c = divmod(i, 8)
        x0, y0 = c * step, r * step
        da.rectangle([x0, y0, x0 + step - 1, y0 + step - 1], outline=(180, 48, 48), width=1)
        cid = i + 1
        name = CELL_SPECS[cid][0] if cid in CELL_SPECS else "UNUSED"
        da.text((x0 + 4, y0 + 2), f"{cid}: {name[:16]}", fill=(100, 255, 160), font=lbl_font)
    qa_atlas.save("/tmp/qa_medieval_stencils_grid.png")

    # 3b. 8-card Guild Shop Icons grid on dark slate background
    qa_shop = Image.new("RGBA", (4 * 280, 2 * 300), (42, 46, 54, 255))
    ds = ImageDraw.Draw(qa_shop)
    s_font = load_serif_font(18)
    for idx, (pack, im) in enumerate(shop_imgs):
        r, c = divmod(idx, 4)
        px, py = c * 280 + 12, r * 300 + 8
        thumb = im.resize((256, 256), Image.LANCZOS)
        qa_shop.alpha_composite(thumb, (px, py))
        ds.text((px + 8, py + 260), pack, fill=(240, 232, 210, 255), font=s_font)
    qa_shop.convert("RGB").save("/tmp/qa_shop_stencil_icons.png")

    # 3c. Sample Customizer preview icons grid (all 59 on dark charcoal UI grid)
    cols = 10
    rows = 6
    qa_pat = Image.new("RGBA", (cols * 116, rows * 124), (36, 38, 44, 255))
    dp = ImageDraw.Draw(qa_pat)
    p_font = load_serif_font(10)
    all_names = [CELL_SPECS[k][0] for k in sorted(CELL_SPECS.keys())] + ["Remover"]
    for idx, name in enumerate(all_names):
        r, c = divmod(idx, cols)
        px, py = c * 116 + 8, r * 124 + 6
        dp.rectangle([px, py, px + 100, py + 100], fill=(56, 58, 64, 255), outline=(88, 92, 102, 255))
        ico = Image.open(PAT_ICONS_DIR / f"T_Icon_Pat_{name}_256.png").resize((96, 96), Image.LANCZOS)
        qa_pat.alpha_composite(ico, (px + 2, py + 2))
        dp.text((px + 2, py + 103), name[:16], fill=(220, 220, 220, 255), font=p_font)
    qa_pat.convert("RGB").save("/tmp/qa_pattern_preview_icons.png")

    print("QA grids saved to /tmp/qa_medieval_stencils_grid.png, /tmp/qa_shop_stencil_icons.png, /tmp/qa_pattern_preview_icons.png")


if __name__ == "__main__":
    main()
