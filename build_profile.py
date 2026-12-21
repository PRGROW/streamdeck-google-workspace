"""Generate the Google Sheets XL Stream Deck profile and visual preview sheets.

Outputs:
  - dist/Google Sheets XL.streamDeckProfile
  - assets/page1-essentials.png
  - assets/page2-borders-tools.png
"""

from io import BytesIO
import json
import math
import os
from pathlib import Path
import uuid
import zipfile
from PIL import Image, ImageDraw, ImageFont

ROOT_DIR = Path(__file__).resolve().parent
DIST_DIR = ROOT_DIR / "dist"
ASSETS_DIR = ROOT_DIR / "assets"
PROFILE_PATH = DIST_DIR / "Google Sheets XL.streamDeckProfile"
PREVIEW_P1 = ASSETS_DIR / "page1-essentials.png"
PREVIEW_P2 = ASSETS_DIR / "page2-borders-tools.png"

S = 4  # 4x supersampling (576x576 -> 144x144)
W = 144 * S
H = 144 * S


def pick_font(candidates):
    for path in candidates:
        if os.path.exists(path):
            return path
    return None


FONT_BOLD = pick_font([
    r"C:\Windows\Fonts\segoeuib.ttf",
    r"C:\Windows\Fonts\arialbd.ttf",
    "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
])
FONT_ITALIC = pick_font([
    r"C:\Windows\Fonts\georgiai.ttf",
    r"C:\Windows\Fonts\segoeuii.ttf",
    "/System/Library/Fonts/Supplemental/Georgia Italic.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Italic.ttf",
]) or FONT_BOLD
FONT_MONO = pick_font([
    r"C:\Windows\Fonts\consolab.ttf",
    r"C:\Windows\Fonts\courbd.ttf",
    "/System/Library/Fonts/Supplemental/Courier New Bold.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf",
]) or FONT_BOLD

# Category colors (RGB)
COLORS = {
    "sheets":  (34, 197, 94),    # Emerald green
    "paste":   (245, 158, 11),   # Amber gold
    "blue":    (59, 130, 246),   # Bright blue
    "text":    (6, 182, 212),    # Cyan
    "num":     (168, 85, 247),   # Violet
    "border":  (20, 184, 166),   # Teal
    "danger":  (244, 63, 94),    # Coral red
    "collab":  (251, 146, 60),   # Warm orange
    "formula": (236, 72, 153),   # Magenta-pink
    "nav":     (52, 211, 153),   # Mint green
}


def font(path, px):
    if path is None:
        return ImageFont.load_default()
    return ImageFont.truetype(path, int(px * S))


def tint(accent, alpha=0.22, bg=(16, 22, 28)):
    return (
        int(accent[0] * alpha + bg[0] * (1 - alpha)),
        int(accent[1] * alpha + bg[1] * (1 - alpha)),
        int(accent[2] * alpha + bg[2] * (1 - alpha)),
        255,
    )


def draw_centered_text(draw, text, cx, cy, fnt, fill):
    bbox = draw.textbbox((0, 0), text, font=fnt)
    tw = bbox[2] - bbox[0]
    th = bbox[3] - bbox[1]
    draw.text((cx - tw / 2 - bbox[0], cy - th / 2 - bbox[1]), text, font=fnt, fill=fill)


def make_base_tile(accent):
    img = Image.new("RGBA", (W, H), (14, 19, 24, 255))
    draw = ImageDraw.Draw(img)

    # Subtle vertical gradient
    for y in range(H):
        t = y / (H - 1)
        r = int(22 * (1 - t) + 12 * t)
        g = int(28 * (1 - t) + 16 * t)
        b = int(34 * (1 - t) + 21 * t)
        draw.line([(0, y), (W, y)], fill=(r, g, b, 255))

    # Subtle top accent glow
    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    gdraw = ImageDraw.Draw(glow)
    for r_i in range(18, 0, -1):
        alpha = int(14 * (1 - r_i / 18))
        rad = r_i * 5 * S
        gdraw.ellipse([W // 2 - rad, -rad // 2, W // 2 + rad, rad], fill=(*accent, alpha))
    img = Image.alpha_composite(img, glow)
    draw = ImageDraw.Draw(img, "RGBA")

    # Inner rounded border
    pad = 5 * S
    draw.rounded_rectangle(
        [pad, pad, W - pad, H - pad],
        radius=16 * S,
        outline=(44, 56, 68, 255),
        width=2 * S,
    )

    # Top colored accent bar
    bar_w = 56 * S
    bar_h = 5 * S
    draw.rounded_rectangle(
        [(W - bar_w) // 2, 10 * S, (W + bar_w) // 2, 10 * S + bar_h],
        radius=3 * S,
        fill=(*accent, 255),
    )
    return img, draw


def draw_label(draw, label):
    lines = label.split("\n")
    if len(lines) == 1:
        f_sz = 17 if len(label) <= 10 else (15 if len(label) <= 13 else 13)
        draw_centered_text(draw, label, W / 2, 117 * S, font(FONT_BOLD, f_sz), (244, 248, 252, 255))
    else:
        draw_centered_text(draw, lines[0], W / 2, 108 * S, font(FONT_BOLD, 15), (244, 248, 252, 255))
        draw_centered_text(draw, lines[1], W / 2, 126 * S, font(FONT_BOLD, 15), (210, 224, 236, 255))


def draw_arrow(draw, x1, y1, x2, y2, color, width=5, head=13):
    x1, y1, x2, y2 = x1 * S, y1 * S, x2 * S, y2 * S
    draw.line([(x1, y1), (x2, y2)], fill=color, width=int(width * S))
    ang = math.atan2(y2 - y1, x2 - x1)
    h = head * S
    p1 = (x2 - h * math.cos(ang - 0.65), y2 - h * math.sin(ang - 0.65))
    p2 = (x2 - h * math.cos(ang + 0.65), y2 - h * math.sin(ang + 0.65))
    draw.line([p1, (x2, y2), p2], fill=color, width=int(width * S), joint="curve")


def draw_sheet_grid(draw, x, y, w, h, color, dim=(75, 92, 108, 255), hl_row=None, hl_col=None, hl_fill=None):
    xs, ys, ws, hs = x * S, y * S, w * S, h * S
    cols, rows = 3, 3
    cw, rh = ws / cols, hs / rows
    if hl_row is not None and hl_fill:
        draw.rectangle([xs, ys + hl_row * rh, xs + ws, ys + (hl_row + 1) * rh], fill=hl_fill)
    if hl_col is not None and hl_fill:
        draw.rectangle([xs + hl_col * cw, ys, xs + (hl_col + 1) * cw, ys + hs], fill=hl_fill)
    for c in range(1, cols):
        draw.line([(xs + c * cw, ys), (xs + c * cw, ys + hs)], fill=dim, width=2 * S)
    for r in range(1, rows):
        draw.line([(xs, ys + r * rh), (xs + ws, ys + r * rh)], fill=dim, width=2 * S)
    draw.rounded_rectangle([xs, ys, xs + ws, ys + hs], radius=6 * S, outline=color, width=3 * S)


def draw_glyph(draw, kind, accent):
    fg = (242, 247, 252, 255)
    ac = (*accent, 255)
    muted = (115, 134, 152, 255)
    cx = 72

    if kind == "new_sheet":
        draw_sheet_grid(draw, 44, 30, 50, 54, ac, dim=(60, 110, 82, 255))
        bx, by, br = 93 * S, 76 * S, 16 * S
        draw.ellipse([bx - br, by - br, bx + br, by + br], fill=ac)
        draw.line([(bx - 8 * S, by), (bx + 8 * S, by)], fill=(12, 20, 16, 255), width=4 * S)
        draw.line([(bx, by - 8 * S), (bx, by + 8 * S)], fill=(12, 20, 16, 255), width=4 * S)

    elif kind == "sheets_home":
        draw_sheet_grid(draw, 44, 32, 56, 52, ac, dim=(68, 128, 92, 255), hl_row=0, hl_fill=tint(accent, 0.45))

    elif kind == "undo":
        draw.arc([58 * S, 46 * S, 96 * S, 82 * S], 270, 90, fill=fg, width=6 * S)
        draw.line([(46 * S, 46 * S), (78 * S, 46 * S)], fill=fg, width=6 * S)
        draw.line([(54 * S, 82 * S), (78 * S, 82 * S)], fill=fg, width=6 * S)
        draw.polygon([(35 * S, 46 * S), (53 * S, 33 * S), (53 * S, 59 * S)], fill=ac)

    elif kind == "redo":
        draw.arc([48 * S, 46 * S, 86 * S, 82 * S], 90, 270, fill=fg, width=6 * S)
        draw.line([(66 * S, 46 * S), (98 * S, 46 * S)], fill=fg, width=6 * S)
        draw.line([(66 * S, 82 * S), (90 * S, 82 * S)], fill=fg, width=6 * S)
        draw.polygon([(109 * S, 46 * S), (91 * S, 33 * S), (91 * S, 59 * S)], fill=ac)

    elif kind == "paste_val":
        draw.rounded_rectangle([46 * S, 33 * S, 98 * S, 86 * S], radius=7 * S, outline=fg, width=3 * S)
        draw.rounded_rectangle([58 * S, 26 * S, 86 * S, 39 * S], radius=4 * S, fill=ac)
        draw_centered_text(draw, "123", cx * S, 62 * S, font(FONT_BOLD, 24), ac)

    elif kind == "paste_fmt":
        draw.rounded_rectangle([46 * S, 33 * S, 98 * S, 86 * S], radius=7 * S, outline=fg, width=3 * S)
        draw.rounded_rectangle([58 * S, 26 * S, 86 * S, 39 * S], radius=4 * S, fill=ac)
        draw.rounded_rectangle([56 * S, 49 * S, 86 * S, 61 * S], radius=3 * S, fill=ac)
        draw.line([(86 * S, 55 * S), (91 * S, 55 * S), (91 * S, 67 * S), (72 * S, 67 * S), (72 * S, 78 * S)], fill=fg, width=3 * S)

    elif kind == "find_replace":
        draw.ellipse([38 * S, 28 * S, 68 * S, 58 * S], outline=ac, width=5 * S)
        draw.line([(64 * S, 54 * S), (72 * S, 62 * S)], fill=ac, width=6 * S)
        draw_centered_text(draw, "A→B", 82 * S, 76 * S, font(FONT_BOLD, 18), fg)

    elif kind == "find":
        draw.ellipse([46 * S, 32 * S, 84 * S, 70 * S], outline=ac, width=5 * S)
        draw.line([(79 * S, 65 * S), (96 * S, 82 * S)], fill=fg, width=7 * S)

    elif kind == "menu_search":
        draw.rounded_rectangle([38 * S, 36 * S, 106 * S, 80 * S], radius=10 * S, outline=ac, width=4 * S)
        draw_centered_text(draw, "Alt /", cx * S, 58 * S, font(FONT_BOLD, 22), fg)

    elif kind == "bold":
        draw_centered_text(draw, "B", cx * S, 58 * S, font(FONT_BOLD, 54), fg)

    elif kind == "italic":
        draw_centered_text(draw, "I", cx * S, 58 * S, font(FONT_ITALIC, 54), fg)

    elif kind == "underline":
        draw_centered_text(draw, "U", cx * S, 53 * S, font(FONT_BOLD, 46), fg)
        draw.line([(50 * S, 82 * S), (94 * S, 82 * S)], fill=ac, width=5 * S)

    elif kind == "strike":
        draw_centered_text(draw, "S", cx * S, 57 * S, font(FONT_BOLD, 48), fg)
        draw.line([(44 * S, 58 * S), (100 * S, 58 * S)], fill=ac, width=5 * S)

    elif kind == "currency":
        draw_centered_text(draw, "$", cx * S, 58 * S, font(FONT_BOLD, 54), ac)

    elif kind == "percent":
        draw_centered_text(draw, "%", cx * S, 58 * S, font(FONT_BOLD, 48), ac)

    elif kind == "decimal":
        draw_centered_text(draw, ".00", cx * S, 58 * S, font(FONT_BOLD, 40), ac)

    elif kind == "clear_fmt":
        draw_centered_text(draw, "Tx", cx * S, 56 * S, font(FONT_BOLD, 42), fg)
        draw.line([(46 * S, 78 * S), (98 * S, 36 * S)], fill=(244, 63, 94, 255), width=5 * S)

    elif kind == "align_left":
        for y, w in zip([38, 51, 64, 77], [56, 36, 52, 30]):
            draw.rounded_rectangle([44 * S, y * S, (44 + w) * S, (y + 6) * S], radius=3 * S, fill=ac if w > 45 else fg)

    elif kind == "align_center":
        for y, w in zip([38, 51, 64, 77], [56, 36, 52, 32]):
            x0 = 72 - w / 2
            draw.rounded_rectangle([x0 * S, y * S, (x0 + w) * S, (y + 6) * S], radius=3 * S, fill=ac if w > 45 else fg)

    elif kind == "align_right":
        for y, w in zip([38, 51, 64, 77], [56, 36, 52, 30]):
            draw.rounded_rectangle([(100 - w) * S, y * S, 100 * S, (y + 6) * S], radius=3 * S, fill=ac if w > 45 else fg)

    elif kind == "fill_down":
        draw.rounded_rectangle([46 * S, 30 * S, 98 * S, 48 * S], radius=4 * S, fill=ac)
        draw_arrow(draw, 72, 52, 72, 84, fg, width=5, head=12)

    elif kind == "fill_right":
        draw.rounded_rectangle([38 * S, 36 * S, 56 * S, 80 * S], radius=4 * S, fill=ac)
        draw_arrow(draw, 62, 58, 102, 58, fg, width=5, head=12)

    elif kind == "fill_range":
        draw_sheet_grid(draw, 44, 32, 56, 52, ac, dim=muted)
        draw.rounded_rectangle([50 * S, 46 * S, 94 * S, 70 * S], radius=5 * S, fill=(14, 19, 24, 230), outline=ac, width=2 * S)
        draw_centered_text(draw, "ALL", cx * S, 58 * S, font(FONT_BOLD, 17), fg)

    elif kind == "date":
        draw.rounded_rectangle([44 * S, 34 * S, 100 * S, 84 * S], radius=7 * S, outline=fg, width=3 * S)
        draw.rectangle([44 * S, 34 * S, 100 * S, 48 * S], fill=ac)
        draw.line([(57 * S, 27 * S), (57 * S, 39 * S)], fill=fg, width=4 * S)
        draw.line([(87 * S, 27 * S), (87 * S, 39 * S)], fill=fg, width=4 * S)
        draw_centered_text(draw, "20", cx * S, 66 * S, font(FONT_BOLD, 24), fg)

    elif kind == "time":
        draw.ellipse([44 * S, 30 * S, 100 * S, 86 * S], outline=ac, width=4 * S)
        draw.line([(72 * S, 58 * S), (72 * S, 42 * S)], fill=fg, width=4 * S)
        draw.line([(72 * S, 58 * S), (86 * S, 58 * S)], fill=ac, width=4 * S)

    elif kind == "datetime":
        draw.rounded_rectangle([38 * S, 34 * S, 86 * S, 80 * S], radius=6 * S, outline=fg, width=3 * S)
        draw.rectangle([38 * S, 34 * S, 86 * S, 46 * S], fill=ac)
        draw.ellipse([68 * S, 52 * S, 106 * S, 90 * S], fill=(16, 22, 28, 255), outline=ac, width=4 * S)
        draw.line([(87 * S, 71 * S), (87 * S, 61 * S)], fill=fg, width=3 * S)
        draw.line([(87 * S, 71 * S), (95 * S, 71 * S)], fill=ac, width=3 * S)

    elif kind == "formulas":
        draw_centered_text(draw, "fx", cx * S, 56 * S, font(FONT_BOLD, 46), ac)

    elif kind == "link":
        draw.rounded_rectangle([38 * S, 48 * S, 72 * S, 68 * S], radius=10 * S, outline=fg, width=4 * S)
        draw.rounded_rectangle([72 * S, 48 * S, 106 * S, 68 * S], radius=10 * S, outline=ac, width=4 * S)
        draw.line([(58 * S, 58 * S), (86 * S, 58 * S)], fill=fg, width=4 * S)

    elif kind == "sel_row":
        draw_sheet_grid(draw, 42, 32, 60, 52, muted, dim=muted, hl_row=1, hl_fill=tint(accent, 0.55))
        draw.rectangle([42 * S, 49 * S, 102 * S, 67 * S], outline=fg, width=3 * S)

    elif kind == "sel_col":
        draw_sheet_grid(draw, 42, 32, 60, 52, muted, dim=muted, hl_col=1, hl_fill=tint(accent, 0.55))
        draw.rectangle([62 * S, 32 * S, 82 * S, 84 * S], outline=fg, width=3 * S)

    elif kind == "insert_rc":
        draw_sheet_grid(draw, 38, 32, 48, 52, muted, dim=muted, hl_row=1, hl_fill=tint(accent, 0.40))
        bx, by, br = 94 * S, 58 * S, 16 * S
        draw.ellipse([bx - br, by - br, bx + br, by + br], fill=ac)
        draw.line([(bx - 8 * S, by), (bx + 8 * S, by)], fill=(12, 20, 16, 255), width=4 * S)
        draw.line([(bx, by - 8 * S), (bx, by + 8 * S)], fill=(12, 20, 16, 255), width=4 * S)

    elif kind == "delete_rc":
        draw_sheet_grid(draw, 38, 32, 48, 52, muted, dim=muted, hl_row=1, hl_fill=tint(accent, 0.40))
        bx, by, br = 94 * S, 58 * S, 16 * S
        draw.ellipse([bx - br, by - br, bx + br, by + br], fill=ac)
        draw.line([(bx - 8 * S, by), (bx + 8 * S, by)], fill=(255, 255, 255, 255), width=4 * S)

    elif kind == "hide_row":
        draw_sheet_grid(draw, 42, 32, 60, 52, muted, dim=muted, hl_row=1, hl_fill=tint(accent, 0.35))
        draw.line([(38 * S, 78 * S), (106 * S, 38 * S)], fill=ac, width=5 * S)

    elif kind == "hide_col":
        draw_sheet_grid(draw, 42, 32, 60, 52, muted, dim=muted, hl_col=1, hl_fill=tint(accent, 0.35))
        draw.line([(38 * S, 78 * S), (106 * S, 38 * S)], fill=ac, width=5 * S)

    elif kind == "comment":
        draw.rounded_rectangle([42 * S, 32 * S, 102 * S, 72 * S], radius=10 * S, outline=ac, width=4 * S)
        draw.polygon([(54 * S, 72 * S), (54 * S, 86 * S), (70 * S, 72 * S)], fill=ac)
        draw.line([(54 * S, 47 * S), (90 * S, 47 * S)], fill=fg, width=3 * S)
        draw.line([(54 * S, 58 * S), (80 * S, 58 * S)], fill=fg, width=3 * S)

    elif kind == "note":
        draw.rounded_rectangle([46 * S, 32 * S, 98 * S, 84 * S], radius=6 * S, outline=ac, width=4 * S)
        draw.polygon([(80 * S, 32 * S), (98 * S, 32 * S), (98 * S, 50 * S)], fill=ac)
        draw.line([(56 * S, 54 * S), (86 * S, 54 * S)], fill=fg, width=3 * S)
        draw.line([(56 * S, 66 * S), (82 * S, 66 * S)], fill=fg, width=3 * S)

    elif kind == "thread":
        draw.rounded_rectangle([38 * S, 30 * S, 86 * S, 62 * S], radius=8 * S, outline=muted, width=3 * S)
        draw.rounded_rectangle([54 * S, 48 * S, 106 * S, 82 * S], radius=8 * S, fill=(16, 22, 28, 255), outline=ac, width=4 * S)
        draw.line([(64 * S, 62 * S), (96 * S, 62 * S)], fill=fg, width=3 * S)
        draw.line([(64 * S, 71 * S), (88 * S, 71 * S)], fill=fg, width=3 * S)

    elif kind == "filter":
        pts = [(42 * S, 34 * S), (102 * S, 34 * S), (79 * S, 60 * S), (79 * S, 84 * S), (65 * S, 77 * S), (65 * S, 60 * S)]
        draw.polygon(pts, outline=ac, fill=tint(accent, 0.28))
        draw.line(pts + [pts[0]], fill=ac, width=4 * S)

    elif kind == "prev_tab":
        draw.rounded_rectangle([40 * S, 38 * S, 104 * S, 78 * S], radius=8 * S, outline=muted, width=3 * S)
        draw_arrow(draw, 86, 58, 56, 58, ac, width=6, head=14)

    elif kind == "next_tab":
        draw.rounded_rectangle([40 * S, 38 * S, 104 * S, 78 * S], radius=8 * S, outline=muted, width=3 * S)
        draw_arrow(draw, 58, 58, 88, 58, ac, width=6, head=14)

    elif kind == "new_tab":
        draw.rounded_rectangle([40 * S, 42 * S, 104 * S, 80 * S], radius=8 * S, outline=ac, width=4 * S)
        draw.line([(62 * S, 61 * S), (82 * S, 61 * S)], fill=fg, width=5 * S)
        draw.line([(72 * S, 51 * S), (72 * S, 71 * S)], fill=fg, width=5 * S)

    elif kind == "list_sheets":
        for y in [38, 54, 70]:
            draw.ellipse([44 * S, (y - 3) * S, 52 * S, (y + 5) * S], fill=ac)
            draw.rounded_rectangle([60 * S, (y - 2) * S, 100 * S, (y + 4) * S], radius=3 * S, fill=fg)

    elif kind == "page_next":
        draw.rounded_rectangle([38 * S, 32 * S, 106 * S, 84 * S], radius=12 * S, fill=tint(accent, 0.22), outline=ac, width=4 * S)
        draw_arrow(draw, 52, 58, 92, 58, fg, width=6, head=15)

    elif kind == "page_prev":
        draw.rounded_rectangle([38 * S, 32 * S, 106 * S, 84 * S], radius=12 * S, fill=tint(accent, 0.22), outline=ac, width=4 * S)
        draw_arrow(draw, 92, 58, 52, 58, fg, width=6, head=15)

    elif kind.startswith("border_"):
        x0, y0, x1, y1 = 44 * S, 30 * S, 100 * S, 86 * S
        draw.rectangle([x0, y0, x1, y1], outline=(55, 70, 84, 255), width=2 * S)
        draw.line([(72 * S, y0), (72 * S, y1)], fill=(55, 70, 84, 255), width=2 * S)
        draw.line([(x0, 58 * S), (x1, 58 * S)], fill=(55, 70, 84, 255), width=2 * S)
        w_hi = 6 * S
        if kind == "border_outer":
            draw.rectangle([x0, y0, x1, y1], outline=ac, width=w_hi)
        elif kind == "border_top":
            draw.line([(x0, y0), (x1, y0)], fill=ac, width=w_hi)
        elif kind == "border_bottom":
            draw.line([(x0, y1), (x1, y1)], fill=ac, width=w_hi)
        elif kind == "border_left":
            draw.line([(x0, y0), (x0, y1)], fill=ac, width=w_hi)
        elif kind == "border_right":
            draw.line([(x1, y0), (x1, y1)], fill=ac, width=w_hi)
        elif kind == "border_clear":
            draw.line([(46 * S, 82 * S), (98 * S, 34 * S)], fill=(244, 63, 94, 255), width=5 * S)

    elif kind == "top_sheet":
        draw.line([(46 * S, 34 * S), (98 * S, 34 * S)], fill=ac, width=5 * S)
        draw_arrow(draw, 72, 82, 72, 44, fg, width=5, head=13)

    elif kind == "end_data":
        draw.line([(46 * S, 82 * S), (98 * S, 82 * S)], fill=ac, width=5 * S)
        draw_arrow(draw, 72, 34, 72, 72, fg, width=5, head=13)

    elif kind == "shortcuts":
        draw_centered_text(draw, "?", cx * S, 58 * S, font(FONT_BOLD, 54), ac)

    elif kind == "print":
        draw.rounded_rectangle([42 * S, 46 * S, 102 * S, 74 * S], radius=6 * S, outline=fg, width=4 * S)
        draw.rectangle([52 * S, 32 * S, 92 * S, 46 * S], outline=ac, width=3 * S)
        draw.rectangle([54 * S, 64 * S, 90 * S, 84 * S], fill=(16, 22, 28, 255), outline=ac, width=3 * S)

    elif kind.startswith("fn:"):
        txt = kind[3:]
        f_sz = 25 if len(txt) <= 4 else (21 if len(txt) <= 6 else 18)
        draw.rounded_rectangle([28 * S, 36 * S, 116 * S, 78 * S], radius=10 * S, fill=tint(accent, 0.20), outline=ac, width=3 * S)
        draw_centered_text(draw, txt, cx * S, 57 * S, font(FONT_MONO, f_sz), fg)


def render_icon(label, glyph, cat):
    accent = COLORS[cat]
    img, draw = make_base_tile(accent)
    draw_glyph(draw, glyph, accent)
    draw_label(draw, label)
    return img.resize((144, 144), Image.Resampling.LANCZOS)


EMPTY_HK = {
    "KeyCmd": False, "KeyCtrl": False, "KeyModifiers": 0,
    "KeyOption": False, "KeyShift": False,
    "NativeCode": 146, "QTKeyCode": 33554431, "VKeyCode": -1,
}


def hk(vk, qt=None, ctrl=False, shift=False, alt=False, win=False):
    if qt is None:
        qt = vk
    mods = (1 if shift else 0) | (2 if ctrl else 0) | (4 if alt else 0) | (8 if win else 0)
    return {
        "type": "hotkey",
        "hotkey": {
            "KeyCmd": win,
            "KeyCtrl": ctrl,
            "KeyModifiers": mods,
            "KeyOption": alt,
            "KeyShift": shift,
            "NativeCode": vk,
            "QTKeyCode": qt,
            "VKeyCode": vk,
        },
    }


def web(url):
    return {"type": "website", "url": url}


def txt(snippet):
    return {"type": "text", "text": snippet}


def page_action(direction):
    return {"type": "page", "dir": direction}


# Win32 VK & Qt Key constants
VK_SPACE = 32; QT_SPACE = 32
VK_RETURN = 13; QT_RETURN = 16777220
VK_HOME = 36; QT_HOME = 16777232
VK_END = 35; QT_END = 16777233
VK_UP = 38; QT_UP = 16777235
VK_DOWN = 40; QT_DOWN = 16777237
VK_F2 = 113; QT_F2 = 16777265
VK_F11 = 122; QT_F11 = 16777274
VK_OEM_1 = 186; QT_SEMICOLON = 59
VK_OEM_PLUS = 187; QT_EQUAL = 61
VK_OEM_MINUS = 189; QT_MINUS = 45
VK_OEM_2 = 191; QT_SLASH = 47
VK_OEM_3 = 192; QT_QUOTELEFT = 96
VK_OEM_5 = 220; QT_BACKSLASH = 92

PAGE1 = [
    # Row 0: Open, Undo/Redo, Paste Special, Search
    (0, 0, "New Sheet",      "new_sheet",    "sheets",  web("https://sheets.new")),
    (1, 0, "Sheets Home",    "sheets_home",  "sheets",  web("https://docs.google.com/spreadsheets")),
    (2, 0, "Undo",           "undo",         "blue",    hk(ord("Z"), ctrl=True)),
    (3, 0, "Redo",           "redo",         "blue",    hk(ord("Y"), ctrl=True)),
    (4, 0, "Paste Values",   "paste_val",    "paste",   hk(ord("V"), ctrl=True, shift=True)),
    (5, 0, "Paste Format",   "paste_fmt",    "paste",   hk(ord("V"), ctrl=True, alt=True)),
    (6, 0, "Find & Repl",    "find_replace", "blue",    hk(ord("H"), ctrl=True)),
    (7, 0, "Menu Search",    "menu_search",  "blue",    hk(VK_OEM_2, QT_SLASH, alt=True)),

    # Row 1: Text & Number Formatting
    (0, 1, "Bold",           "bold",         "text",    hk(ord("B"), ctrl=True)),
    (1, 1, "Italic",         "italic",       "text",    hk(ord("I"), ctrl=True)),
    (2, 1, "Underline",      "underline",    "text",    hk(ord("U"), ctrl=True)),
    (3, 1, "Strike",         "strike",       "text",    hk(ord("5"), alt=True, shift=True)),
    (4, 1, "Currency",       "currency",     "num",     hk(ord("4"), ctrl=True, shift=True)),
    (5, 1, "Percent",        "percent",      "num",     hk(ord("5"), ctrl=True, shift=True)),
    (6, 1, "Decimal",        "decimal",      "num",     hk(ord("1"), ctrl=True, shift=True)),
    (7, 1, "Clear Fmt",      "clear_fmt",    "danger",  hk(VK_OEM_5, QT_BACKSLASH, ctrl=True)),

    # Row 2: Align, Fill, Date, Formulas, Link
    (0, 2, "Align Left",     "align_left",   "text",    hk(ord("L"), ctrl=True, shift=True)),
    (1, 2, "Center",         "align_center", "text",    hk(ord("E"), ctrl=True, shift=True)),
    (2, 2, "Align Right",    "align_right",  "text",    hk(ord("R"), ctrl=True, shift=True)),
    (3, 2, "Fill Down",      "fill_down",    "paste",   hk(ord("D"), ctrl=True)),
    (4, 2, "Fill Right",     "fill_right",   "paste",   hk(ord("R"), ctrl=True)),
    (5, 2, "Insert Date",    "date",         "sheets",  hk(VK_OEM_1, QT_SEMICOLON, ctrl=True)),
    (6, 2, "Formulas",       "formulas",     "formula", hk(VK_OEM_3, QT_QUOTELEFT, ctrl=True)),
    (7, 2, "Insert Link",    "link",         "blue",    hk(ord("K"), ctrl=True)),

    # Row 3: Selection, Rows/Cols, Comment, Tabs, Page 2
    (0, 3, "Select Row",     "sel_row",      "collab",  hk(VK_SPACE, QT_SPACE, shift=True)),
    (1, 3, "Select Col",     "sel_col",      "collab",  hk(VK_SPACE, QT_SPACE, ctrl=True)),
    (2, 3, "Insert R/C",     "insert_rc",    "sheets",  hk(VK_OEM_PLUS, QT_EQUAL, ctrl=True, alt=True, shift=True)),
    (3, 3, "Delete R/C",     "delete_rc",    "danger",  hk(VK_OEM_MINUS, QT_MINUS, ctrl=True, alt=True)),
    (4, 3, "Comment",        "comment",      "collab",  hk(ord("M"), ctrl=True, alt=True)),
    (5, 3, "Prev Tab",       "prev_tab",     "sheets",  hk(VK_UP, QT_UP, alt=True)),
    (6, 3, "Next Tab",       "next_tab",     "sheets",  hk(VK_DOWN, QT_DOWN, alt=True)),
    (7, 3, "Tools →",        "page_next",    "nav",     page_action("next")),
]

PAGE2 = [
    # Row 0: Borders & Date/Time Formats
    (0, 0, "Outer Bdr",      "border_outer",  "border",  hk(ord("7"), alt=True, shift=True)),
    (1, 0, "Top Border",     "border_top",    "border",  hk(ord("1"), alt=True, shift=True)),
    (2, 0, "Bottom Bdr",     "border_bottom", "border",  hk(ord("3"), alt=True, shift=True)),
    (3, 0, "Left Border",    "border_left",   "border",  hk(ord("4"), alt=True, shift=True)),
    (4, 0, "Right Bdr",      "border_right",  "border",  hk(ord("2"), alt=True, shift=True)),
    (5, 0, "Clear Bdr",      "border_clear",  "danger",  hk(ord("6"), alt=True, shift=True)),
    (6, 0, "Fmt Date",       "date",          "num",     hk(ord("3"), ctrl=True, shift=True)),
    (7, 0, "Fmt Time",       "time",          "num",     hk(ord("2"), ctrl=True, shift=True)),

    # Row 1: Hide, Notes, Comments, Filter, Timestamps, Fill Range
    (0, 1, "Hide Row",       "hide_row",      "danger",  hk(ord("9"), ctrl=True, alt=True)),
    (1, 1, "Hide Col",       "hide_col",      "danger",  hk(ord("0"), ctrl=True, alt=True)),
    (2, 1, "Insert Note",    "note",          "collab",  hk(VK_F2, QT_F2, shift=True)),
    (3, 1, "Comments",       "thread",        "collab",  hk(ord("A"), ctrl=True, alt=True, shift=True)),
    (4, 1, "Filter Menu",    "filter",        "collab",  hk(ord("R"), ctrl=True, alt=True)),
    (5, 1, "Insert Time",    "time",          "sheets",  hk(VK_OEM_1, QT_SEMICOLON, ctrl=True, shift=True)),
    (6, 1, "Date & Time",    "datetime",      "sheets",  hk(VK_OEM_1, QT_SEMICOLON, ctrl=True, alt=True, shift=True)),
    (7, 1, "Fill Range",     "fill_range",    "paste",   hk(VK_RETURN, QT_RETURN, ctrl=True)),

    # Row 2: Sheet Tabs & Navigation
    (0, 2, "New Tab",        "new_tab",       "sheets",  hk(VK_F11, QT_F11, shift=True)),
    (1, 2, "All Tabs",       "list_sheets",   "sheets",  hk(ord("K"), alt=True, shift=True)),
    (2, 2, "Prev Tab",       "prev_tab",      "sheets",  hk(VK_UP, QT_UP, alt=True)),
    (3, 2, "Next Tab",       "next_tab",      "sheets",  hk(VK_DOWN, QT_DOWN, alt=True)),
    (4, 2, "Top of Sheet",   "top_sheet",     "blue",    hk(VK_HOME, QT_HOME, ctrl=True)),
    (5, 2, "End of Data",    "end_data",      "blue",    hk(VK_END, QT_END, ctrl=True)),
    (6, 2, "Find",           "find",          "blue",    hk(ord("F"), ctrl=True)),
    (7, 2, "Shortcuts",      "shortcuts",     "blue",    hk(VK_OEM_2, QT_SLASH, ctrl=True)),

    # Row 3: Quick Formula Starters, Print, Back to Page 1
    (0, 3, "SUM",            "fn:=SUM(",      "formula", txt("=SUM(")),
    (1, 3, "AVERAGE",        "fn:=AVG(",      "formula", txt("=AVERAGE(")),
    (2, 3, "XLOOKUP",        "fn:=XLKP",      "formula", txt("=XLOOKUP(")),
    (3, 3, "IF",             "fn:=IF(",       "formula", txt("=IF(")),
    (4, 3, "COUNTIF",        "fn:=CNTIF",     "formula", txt("=COUNTIF(")),
    (5, 3, "SUMIF",          "fn:=SUMIF",     "formula", txt("=SUMIF(")),
    (6, 3, "Print",          "print",         "blue",    hk(ord("P"), ctrl=True)),
    (7, 3, "← Main",         "page_prev",     "nav",     page_action("previous")),
]


def build_action_json(label, img_name, spec):
    aid = str(uuid.uuid4())
    state = {
        "FontFamily": "",
        "FontSize": 10,
        "FontStyle": "",
        "FontUnderline": False,
        "Image": f"Images/{img_name}",
        "OutlineThickness": 2,
        "ShowTitle": False,
        "Title": label,
        "TitleAlignment": "bottom",
        "TitleColor": "#ffffff",
    }
    t = spec["type"]
    if t == "hotkey":
        return {
            "ActionID": aid,
            "LinkedTitle": True,
            "Name": label,
            "Plugin": {"Name": "Activate a Key Command", "UUID": "com.elgato.streamdeck.system.hotkey", "Version": "1.0"},
            "Resources": None,
            "Settings": {"Coalesce": True, "Hotkeys": [spec["hotkey"], EMPTY_HK, EMPTY_HK, EMPTY_HK]},
            "State": 0,
            "States": [state],
            "UUID": "com.elgato.streamdeck.system.hotkey",
        }
    if t == "website":
        return {
            "ActionID": aid,
            "LinkedTitle": True,
            "Name": label,
            "Plugin": {"Name": "Website", "UUID": "com.elgato.streamdeck.system.website", "Version": "1.0"},
            "Resources": None,
            "Settings": {"openInBrowser": True, "path": spec["url"]},
            "State": 0,
            "States": [state],
            "UUID": "com.elgato.streamdeck.system.website",
        }
    if t == "text":
        return {
            "ActionID": aid,
            "LinkedTitle": True,
            "Name": label,
            "Plugin": {"Name": "Text", "UUID": "com.elgato.streamdeck.system.text", "Version": "1.0"},
            "Resources": None,
            "Settings": {"isSendingEnter": False, "pastedText": spec["text"]},
            "State": 0,
            "States": [state],
            "UUID": "com.elgato.streamdeck.system.text",
        }
    if t == "page":
        u = "com.elgato.streamdeck.page.next" if spec["dir"] == "next" else "com.elgato.streamdeck.page.previous"
        return {
            "ActionID": aid,
            "LinkedTitle": True,
            "Name": "Next Page" if spec["dir"] == "next" else "Previous Page",
            "Plugin": {"Name": "Pages", "UUID": "com.elgato.streamdeck.page", "Version": "1.0"},
            "Resources": None,
            "Settings": {},
            "State": 0,
            "States": [state],
            "UUID": u,
        }
    raise ValueError(f"Unsupported action type: {t}")


def build_profile():
    DIST_DIR.mkdir(parents=True, exist_ok=True)
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)

    # Deterministic namespace UUIDs keep rebuilds tidy and diff-friendly
    ns = uuid.UUID("7a4e8c91-3e20-4f82-9a14-6b2f109e4100")
    profile_uuid = str(uuid.uuid5(ns, "profile")).upper()
    device_uuid = str(uuid.uuid5(ns, "device"))
    default_uuid = str(uuid.uuid5(ns, "default-page"))
    page1_uuid = str(uuid.uuid5(ns, "page-1-essentials"))
    page2_uuid = str(uuid.uuid5(ns, "page-2-borders-tools"))

    pkg_json = {
        "AppVersion": "8.0.0.24582",
        "DeviceModel": "20GAT9901",
        "DeviceSettings": None,
        "FormatVersion": 1,
        "OSType": "Windows",
        "OSVersion": "10.0.26300",
        "RequiredPlugins": [
            "com.elgato.streamdeck.system.hotkey",
            "com.elgato.streamdeck.system.website",
            "com.elgato.streamdeck.system.text",
            "com.elgato.streamdeck.page",
        ],
    }

    root_manifest = {
        "Device": {"Model": "20GAT9901", "UUID": device_uuid},
        "Name": "Google Sheets XL",
        "Pages": {
            "Current": "00000000-0000-0000-0000-000000000000",
            "Default": default_uuid.lower(),
            "Pages": [page1_uuid.lower(), page2_uuid.lower()],
        },
        "Version": "3.0",
    }

    base = f"Profiles/{profile_uuid}.sdProfile"

    with zipfile.ZipFile(PROFILE_PATH, "w", zipfile.ZIP_DEFLATED) as zf:
        def add_dir(path):
            if not path.endswith("/"):
                path += "/"
            zi = zipfile.ZipInfo(path)
            zi.external_attr = 0x10
            zf.writestr(zi, b"")

        zf.writestr("package.json", json.dumps(pkg_json, separators=(",", ":")))
        add_dir("Profiles/")
        add_dir(f"{base}/")
        zf.writestr(f"{base}/manifest.json", json.dumps(root_manifest, separators=(",", ":")))
        add_dir(f"{base}/Profiles/")
        add_dir(f"{base}/Profiles/{default_uuid.upper()}/")
        add_dir(f"{base}/Profiles/{default_uuid.upper()}/Images/")
        zf.writestr(
            f"{base}/Profiles/{default_uuid.upper()}/manifest.json",
            json.dumps({"Controllers": [{"Actions": None, "Type": "Keypad"}], "Icon": "", "Name": ""}, separators=(",", ":")),
        )

        for p_idx, (p_uuid, p_name, items, preview_path) in enumerate([
            (page1_uuid, "Essentials", PAGE1, PREVIEW_P1),
            (page2_uuid, "Borders & Tools", PAGE2, PREVIEW_P2),
        ], start=1):
            add_dir(f"{base}/Profiles/{p_uuid.upper()}/")
            add_dir(f"{base}/Profiles/{p_uuid.upper()}/Images/")
            actions = {}
            gap = 12
            sheet_img = Image.new("RGBA", (8 * 144 + 9 * gap, 4 * 144 + 5 * gap), (8, 10, 12, 255))
            for col, row, label, glyph, cat, spec in items:
                icon = render_icon(label, glyph, cat)
                img_name = f"p{p_idx}_{col}_{row}.png"
                buf = BytesIO()
                icon.save(buf, format="PNG", optimize=True)
                zf.writestr(f"{base}/Profiles/{p_uuid.upper()}/Images/{img_name}", buf.getvalue())
                actions[f"{col},{row}"] = build_action_json(label, img_name, spec)
                sheet_img.paste(icon, (gap + col * (144 + gap), gap + row * (144 + gap)))

            page_manifest = {
                "Controllers": [{"Actions": actions, "Type": "Keypad"}],
                "Icon": "",
                "Name": p_name,
            }
            zf.writestr(
                f"{base}/Profiles/{p_uuid.upper()}/manifest.json",
                json.dumps(page_manifest, indent=2),
            )
            sheet_img.save(preview_path, optimize=True)

    print(f"Built {PROFILE_PATH} ({PROFILE_PATH.stat().st_size:,} bytes)")
    print(f"Saved {PREVIEW_P1}")
    print(f"Saved {PREVIEW_P2}")


if __name__ == "__main__":
    build_profile()
