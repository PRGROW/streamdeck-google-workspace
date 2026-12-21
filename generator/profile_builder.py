"""Stream Deck v3 .streamDeckProfile builder & visual preview sheet renderer."""

from io import BytesIO
import json
from pathlib import Path
from typing import Dict, List, Tuple
import uuid
import zipfile
from PIL import Image, ImageDraw

from .apps import APPS, KeySpec
from .icons import FONT_BOLD, draw_centered_text, font, render_icon
from .keycodes import EMPTY_HOTKEY, parse_combo

DEVICES = {
    "xl": {
        "name": "XL",
        "full_name": "Stream Deck XL",
        "model": "20GAT9901",
        "cols": 8,
        "rows": 4,
    },
    "mk2": {
        "name": "MK2",
        "full_name": "Stream Deck MK.2 / Classic",
        "model": "20GBA9901",
        "cols": 5,
        "rows": 3,
    },
    "plus": {
        "name": "Plus",
        "full_name": "Stream Deck +",
        "model": "20GBD9901",
        "cols": 4,
        "rows": 2,
    },
    "neo": {
        "name": "Neo",
        "full_name": "Stream Deck Neo",
        "model": "20GBJ9901",
        "cols": 4,
        "rows": 2,
    },
    "mini": {
        "name": "Mini",
        "full_name": "Stream Deck Mini",
        "model": "20GAI9901",
        "cols": 3,
        "rows": 2,
    },
}

OS_TARGETS = {
    "windows": {
        "label": "Windows",
        "pkg_os": "Windows",
        "pkg_os_ver": "10.0.26300",
    },
    "macos": {
        "label": "macOS",
        "pkg_os": "macOS",
        "pkg_os_ver": "15.0.0",
    },
}

NAMESPACE_UUID = uuid.UUID("7a4e8c91-3e20-4f82-9a14-6b2f109e4100")


def _det_uuid(seed: str) -> str:
    return str(uuid.uuid5(NAMESPACE_UUID, seed))


def build_action_json(spec: KeySpec, img_name: str, os_name: str, seed: str) -> dict:
    aid = _det_uuid(f"action:{seed}")
    state = {
        "FontFamily": "",
        "FontSize": 10,
        "FontStyle": "",
        "FontUnderline": False,
        "Image": f"Images/{img_name}",
        "OutlineThickness": 2,
        "ShowTitle": False,
        "Title": spec.label,
        "TitleAlignment": "bottom",
        "TitleColor": "#ffffff",
    }
    act = spec.action
    t = act["type"]
    if t == "hotkey":
        combo = act["win"] if os_name == "windows" else act["mac"]
        hk_obj = parse_combo(combo, os_name)
        return {
            "ActionID": aid,
            "LinkedTitle": True,
            "Name": spec.label,
            "Plugin": {"Name": "Activate a Key Command", "UUID": "com.elgato.streamdeck.system.hotkey", "Version": "1.0"},
            "Resources": None,
            "Settings": {"Coalesce": True, "Hotkeys": [hk_obj, EMPTY_HOTKEY, EMPTY_HOTKEY, EMPTY_HOTKEY]},
            "State": 0,
            "States": [state],
            "UUID": "com.elgato.streamdeck.system.hotkey",
        }
    if t == "website":
        return {
            "ActionID": aid,
            "LinkedTitle": True,
            "Name": spec.label,
            "Plugin": {"Name": "Website", "UUID": "com.elgato.streamdeck.system.website", "Version": "1.0"},
            "Resources": None,
            "Settings": {"openInBrowser": True, "path": act["url"]},
            "State": 0,
            "States": [state],
            "UUID": "com.elgato.streamdeck.system.website",
        }
    if t == "text":
        return {
            "ActionID": aid,
            "LinkedTitle": True,
            "Name": spec.label,
            "Plugin": {"Name": "Text", "UUID": "com.elgato.streamdeck.system.text", "Version": "1.0"},
            "Resources": None,
            "Settings": {"isSendingEnter": False, "pastedText": act["text"]},
            "State": 0,
            "States": [state],
            "UUID": "com.elgato.streamdeck.system.text",
        }
    if t == "page":
        is_next = act["dir"] == "next"
        return {
            "ActionID": aid,
            "LinkedTitle": True,
            "Name": "Next Page" if is_next else "Previous Page",
            "Plugin": {"Name": "Pages", "UUID": "com.elgato.streamdeck.page", "Version": "1.0"},
            "Resources": None,
            "Settings": {},
            "State": 0,
            "States": [state],
            "UUID": "com.elgato.streamdeck.page.next" if is_next else "com.elgato.streamdeck.page.previous",
        }
    raise ValueError(f"Unsupported action type: {t}")


def _required_plugins(pages: List[Tuple[str, List[KeySpec]]]) -> List[str]:
    plugins = set()
    for _, specs in pages:
        for spec in specs:
            t = spec.action["type"]
            if t == "hotkey":
                plugins.add("com.elgato.streamdeck.system.hotkey")
            elif t == "website":
                plugins.add("com.elgato.streamdeck.system.website")
            elif t == "text":
                plugins.add("com.elgato.streamdeck.system.text")
            elif t == "page":
                plugins.add("com.elgato.streamdeck.page")
    return sorted(plugins)


def build_single_profile(
    app_id: str,
    device_id: str,
    os_name: str,
    out_dir: Path,
    icon_cache: Dict[Tuple[str, str, str], bytes],
    preview_dir: Path = None,
) -> Path:
    app = APPS[app_id]
    dev = DEVICES[device_id]
    os_cfg = OS_TARGETS[os_name]
    cols, rows = dev["cols"], dev["rows"]
    slots = cols * rows
    pages = app["layouts"][device_id]

    profile_name = f"{app['name']} {dev['name']}"
    filename = f"{app['slug']} {dev['name']} ({os_cfg['label']}).streamDeckProfile"
    target_dir = out_dir / os_name / device_id
    target_dir.mkdir(parents=True, exist_ok=True)
    out_path = target_dir / filename

    seed_prefix = f"{app_id}:{device_id}:{os_name}"
    profile_uuid = _det_uuid(f"{seed_prefix}:profile").upper()
    device_uuid = _det_uuid(f"{seed_prefix}:device")
    default_uuid = _det_uuid(f"{seed_prefix}:default")
    page_uuids = [_det_uuid(f"{seed_prefix}:page:{i}") for i in range(len(pages))]

    pkg_json = {
        "AppVersion": "8.0.0.24582",
        "DeviceModel": dev["model"],
        "DeviceSettings": None,
        "FormatVersion": 1,
        "OSType": os_cfg["pkg_os"],
        "OSVersion": os_cfg["pkg_os_ver"],
        "RequiredPlugins": _required_plugins(pages),
    }

    root_manifest = {
        "Device": {"Model": dev["model"], "UUID": device_uuid},
        "Name": profile_name,
        "Pages": {
            "Current": "00000000-0000-0000-0000-000000000000",
            "Default": default_uuid.lower(),
            "Pages": [u.lower() for u in page_uuids],
        },
        "Version": "3.0",
    }

    base = f"Profiles/{profile_uuid}.sdProfile"
    page_images_for_preview: List[Tuple[str, Image.Image]] = []

    with zipfile.ZipFile(out_path, "w", zipfile.ZIP_DEFLATED) as zf:
        def add_dir(path: str):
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

        for p_idx, ((p_name, specs), p_uuid) in enumerate(zip(pages, page_uuids), start=1):
            if len(specs) != slots:
                raise ValueError(
                    f"{app_id}/{device_id} page {p_idx} ({p_name}) has {len(specs)} keys, expected {slots}"
                )
            add_dir(f"{base}/Profiles/{p_uuid.upper()}/")
            add_dir(f"{base}/Profiles/{p_uuid.upper()}/Images/")

            actions = {}
            gap = 12
            sheet_img = None
            if preview_dir is not None:
                sheet_img = Image.new("RGBA", (cols * 144 + (cols + 1) * gap, rows * 144 + (rows + 1) * gap), (8, 10, 12, 255))

            for idx, spec in enumerate(specs):
                col = idx % cols
                row = idx // cols
                cache_key = (spec.label, spec.glyph, spec.cat)
                if cache_key not in icon_cache:
                    icon_img = render_icon(spec.label, spec.glyph, spec.cat)
                    buf = BytesIO()
                    icon_img.save(buf, format="PNG", optimize=True)
                    icon_cache[cache_key] = buf.getvalue()

                png_bytes = icon_cache[cache_key]
                img_name = f"p{p_idx}_{col}_{row}.png"
                zf.writestr(f"{base}/Profiles/{p_uuid.upper()}/Images/{img_name}", png_bytes)
                actions[f"{col},{row}"] = build_action_json(
                    spec, img_name, os_name, f"{seed_prefix}:p{p_idx}:{col},{row}"
                )

                if sheet_img is not None:
                    tile = Image.open(BytesIO(png_bytes))
                    sheet_img.paste(tile, (gap + col * (144 + gap), gap + row * (144 + gap)))

            page_manifest = {
                "Controllers": [{"Actions": actions, "Type": "Keypad"}],
                "Icon": "",
                "Name": p_name,
            }
            zf.writestr(
                f"{base}/Profiles/{p_uuid.upper()}/manifest.json",
                json.dumps(page_manifest, indent=2),
            )

            if sheet_img is not None:
                page_images_for_preview.append((p_name, sheet_img))

    if preview_dir is not None:
        preview_dir.mkdir(parents=True, exist_ok=True)
        for p_idx, (_, sheet_img) in enumerate(page_images_for_preview, start=1):
            sheet_img.save(preview_dir / f"{app_id}-{device_id}-page{p_idx}.png", optimize=True)

    return out_path


def render_multidevice_showcase(assets_dir: Path) -> Path:
    """Create a side-by-side preview of Stream Deck MK.2 (5x3), Plus/Neo (4x2), and Mini (3x2)."""
    mk2_path = assets_dir / "sheets-mk2-page1.png"
    plus_path = assets_dir / "sheets-plus-page1.png"
    mini_path = assets_dir / "sheets-mini-page1.png"
    mk2 = Image.open(mk2_path).convert("RGBA")
    plus = Image.open(plus_path).convert("RGBA")
    mini = Image.open(mini_path).convert("RGBA")

    pad = 24
    header_h = 42
    right_w = max(plus.width, mini.width)
    right_h = plus.height + mini.height + header_h + pad
    total_w = mk2.width + right_w + pad * 3
    total_h = max(mk2.height + header_h, right_h) + pad * 2

    canvas = Image.new("RGBA", (total_w, total_h), (10, 14, 18, 255))
    draw = ImageDraw.Draw(canvas)
    title_font = font(FONT_BOLD, 5.5)

    draw_centered_text(draw, "Stream Deck MK.2 (5x3)", pad + mk2.width / 2, pad + 14, title_font, (236, 244, 250, 255))
    mk2_y = pad + header_h + max(0, (right_h - header_h - mk2.height) // 2)
    canvas.paste(mk2, (pad, mk2_y))

    rx = pad * 2 + mk2.width
    draw_centered_text(draw, "Stream Deck + / Neo (4x2)", rx + right_w / 2, pad + 14, title_font, (236, 244, 250, 255))
    canvas.paste(plus, (rx + (right_w - plus.width) // 2, pad + header_h))

    mini_top = pad + header_h + plus.height + pad
    draw_centered_text(draw, "Stream Deck Mini (3x2)", rx + right_w / 2, mini_top + 14, title_font, (236, 244, 250, 255))
    canvas.paste(mini, (rx + (right_w - mini.width) // 2, mini_top + header_h))

    out = assets_dir / "multi-device-preview.png"
    canvas.save(out, optimize=True)
    for p in (mk2_path, plus_path, mini_path):
        p.unlink(missing_ok=True)
    return out
