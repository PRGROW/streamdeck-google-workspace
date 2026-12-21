"""Generate static data + icon assets for the interactive GitHub Pages showcase."""

from io import BytesIO
import hashlib
import json
from pathlib import Path
from typing import Dict, Tuple

from .apps import APPS
from .icons import COLORS, render_icon
from .keycodes import format_combo_display
from .profile_builder import DEVICES, OS_TARGETS

REPO_SLUG = "PRGROW/streamdeck-google-workspace"
RELEASE_DL_BASE = f"https://github.com/{REPO_SLUG}/releases/latest/download"


def _github_asset_filename(app_slug: str, dev_name: str, os_label: str) -> str:
    # Matches GitHub Releases asset normalization (spaces -> '.', parens stripped)
    return f"{app_slug.replace(' ', '.')}.{dev_name}.{os_label}.streamDeckProfile"


def _describe_action(spec) -> str:
    act = spec.action
    t = act["type"]
    if t == "website":
        return f"Opens {act['url']} in your default browser."
    if t == "text":
        return f"Types `{act['text']}` directly into the active cell or editor."
    if t == "page":
        return "Switches to the next page on your Stream Deck." if act["dir"] == "next" else "Returns to the previous page on your Stream Deck."
    return f"Triggers the native Google Workspace shortcut for {spec.label}."


def build_site_assets(docs_dir: Path, icon_cache: Dict[Tuple[str, str, str], bytes]) -> Path:
    icons_dir = docs_dir / "icons"
    icons_dir.mkdir(parents=True, exist_ok=True)

    # Clear stale icons so docs/icons stays clean
    for old in icons_dir.glob("*.png"):
        old.unlink()

    icon_files: Dict[Tuple[str, str, str], str] = {}
    apps_payload = {}

    for app_id, app in APPS.items():
        accent_rgb = COLORS[app["accent"]]
        accent_hex = "#{:02x}{:02x}{:02x}".format(*accent_rgb)
        layouts_payload = {}

        for dev_id, pages in app["layouts"].items():
            dev = DEVICES[dev_id]
            pages_payload = []
            for page_name, specs in pages:
                keys_payload = []
                for spec in specs:
                    cache_key = (spec.label, spec.glyph, spec.cat)
                    if cache_key not in icon_cache:
                        im = render_icon(spec.label, spec.glyph, spec.cat)
                        buf = BytesIO()
                        im.save(buf, format="PNG", optimize=True)
                        icon_cache[cache_key] = buf.getvalue()
                    if cache_key not in icon_files:
                        digest = hashlib.sha1(repr(cache_key).encode("utf-8")).hexdigest()[:12]
                        fname = f"{digest}.png"
                        (icons_dir / fname).write_bytes(icon_cache[cache_key])
                        icon_files[cache_key] = f"icons/{fname}"

                    act = spec.action
                    entry = {
                        "id": spec.key_id,
                        "label": spec.label,
                        "icon": icon_files[cache_key],
                        "cat": spec.cat,
                        "type": act["type"],
                        "desc": _describe_action(spec),
                    }
                    if act["type"] == "hotkey":
                        entry["win"] = format_combo_display(act["win"], "windows")
                        entry["mac"] = format_combo_display(act["mac"], "macos")
                    elif act["type"] == "website":
                        entry["url"] = act["url"]
                    elif act["type"] == "text":
                        entry["text"] = act["text"]
                    elif act["type"] == "page":
                        entry["dir"] = act["dir"]
                    keys_payload.append(entry)

                pages_payload.append({"name": page_name, "keys": keys_payload})

            downloads = {}
            for os_name, os_cfg in OS_TARGETS.items():
                asset_name = _github_asset_filename(app["slug"], dev["name"], os_cfg["label"])
                downloads[os_name] = {
                    "filename": f"{app['slug']} {dev['name']} ({os_cfg['label']}).streamDeckProfile",
                    "url": f"{RELEASE_DL_BASE}/{asset_name}",
                }

            layouts_payload[dev_id] = {
                "pages": pages_payload,
                "downloads": downloads,
            }

        apps_payload[app_id] = {
            "id": app_id,
            "name": app["name"],
            "accent": accent_hex,
            "note": (
                "Requires Gmail Settings → See all settings → General → Keyboard shortcuts: ON."
                if app_id == "gmail"
                else (
                    "Requires Calendar Settings → General → Keyboard shortcuts → Enable keyboard shortcuts."
                    if app_id == "calendar"
                    else "Works out of the box with native Google Workspace browser shortcuts — no plugins required."
                )
            ),
            "layouts": layouts_payload,
        }

    data = {
        "repo": f"https://github.com/{REPO_SLUG}",
        "releases": f"https://github.com/{REPO_SLUG}/releases/latest",
        "bundles": {
            "windows": {
                "filename": "Google-Workspace-StreamDeck-Windows.zip",
                "url": f"{RELEASE_DL_BASE}/Google-Workspace-StreamDeck-Windows.zip",
            },
            "macos": {
                "filename": "Google-Workspace-StreamDeck-macOS.zip",
                "url": f"{RELEASE_DL_BASE}/Google-Workspace-StreamDeck-macOS.zip",
            },
        },
        "devices": {
            dev_id: {
                "id": dev_id,
                "name": dev["name"],
                "fullName": dev["full_name"],
                "model": dev["model"],
                "cols": dev["cols"],
                "rows": dev["rows"],
            }
            for dev_id, dev in DEVICES.items()
        },
        "apps": apps_payload,
    }

    data_path = docs_dir / "data.json"
    data_path.write_text(json.dumps(data, indent=2), encoding="utf-8")
    return data_path
