"""Cross-platform 1-Tap Workspace Hub profile generator and return-key wirer."""

from dataclasses import dataclass
from datetime import datetime
from io import BytesIO
import json
import os
from pathlib import Path
import platform
import shutil
from typing import Dict, List, Optional, Tuple
import uuid
import zipfile

from .apps import APPS
from .icons import render_icon
from .keycodes import EMPTY_HOTKEY, parse_combo
from .profile_builder import DEVICES, OS_TARGETS

# Map official Elgato hardware model revisions -> logical device_id
MODEL_TO_DEVICE = {
    "20GAT9901": "xl",
    "20GAT9902": "xl",
    "20GBA9901": "mk2",
    "20GAA9901": "mk2",
    "20GAA9902": "mk2",
    "20GBD9901": "plus",
    "20GBJ9901": "neo",
    "20GAI9901": "mini",
    "20GAI9902": "mini",
}

WORKSPACE_APP_ORDER = ["sheets", "docs", "slides", "gmail", "calendar", "drive", "meet"]

APP_FALLBACK_URLS = {
    "sheets":   ("Sheets",   "sheets_home", "sheets", "https://docs.google.com/spreadsheets"),
    "docs":     ("Docs",     "docs_home",   "docs",   "https://docs.google.com/document"),
    "slides":   ("Slides",   "slides_home", "slides", "https://docs.google.com/presentation"),
    "gmail":    ("Gmail",    "gmail_home",  "gmail",  "https://mail.google.com"),
    "calendar": ("Calendar", "date",        "cal",    "https://calendar.google.com"),
    "drive":    ("Drive",    "drive",       "drive",  "https://drive.google.com/drive/my-drive"),
    "meet":     ("Meet",     "camera",      "meet",   "https://meet.google.com"),
}


@dataclass(frozen=True)
class InstalledProfile:
    uuid: str
    name: str
    device_id: str
    model: str
    path: Path
    pages: List[str]


def detect_os() -> str:
    return "macos" if platform.system().lower() == "darwin" else "windows"


def default_profiles_dir(os_name: Optional[str] = None) -> Path:
    target_os = os_name or detect_os()
    if target_os == "macos":
        return Path.home() / "Library" / "Application Support" / "com.elgato.StreamDeck" / "ProfilesV3"
    appdata = os.environ.get("APPDATA")
    if appdata:
        return Path(appdata) / "Elgato" / "StreamDeck" / "ProfilesV3"
    return Path.home() / "AppData" / "Roaming" / "Elgato" / "StreamDeck" / "ProfilesV3"


def discover_installed_profiles(profiles_dir: Path) -> Dict[str, List[InstalledProfile]]:
    """Scan Stream Deck ProfilesV3 and group profiles by logical device_id."""
    grouped: Dict[str, List[InstalledProfile]] = {}
    if not profiles_dir.exists():
        return grouped

    for entry in sorted(profiles_dir.iterdir()):
        if not entry.is_dir() or not entry.name.endswith(".sdProfile"):
            continue
        manifest_path = entry / "manifest.json"
        if not manifest_path.exists():
            continue
        try:
            data = json.loads(manifest_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue

        model = (data.get("Device") or {}).get("Model", "")
        device_id = MODEL_TO_DEVICE.get(model)
        if not device_id:
            continue

        name = data.get("Name", "")
        pages = [p.upper() for p in (data.get("Pages") or {}).get("Pages", [])]
        prof = InstalledProfile(
            uuid=entry.name[: -len(".sdProfile")],
            name=name,
            device_id=device_id,
            model=model,
            path=entry,
            pages=pages,
        )
        grouped.setdefault(device_id, []).append(prof)

    return grouped


def match_workspace_profiles(
    profiles: List[InstalledProfile], device_id: str
) -> Tuple[Dict[str, InstalledProfile], Optional[InstalledProfile], Optional[InstalledProfile]]:
    """Return (app_id -> InstalledProfile, default_profile, existing_hub_profile)."""
    dev_name = DEVICES[device_id]["name"]
    by_name = {p.name.lower(): p for p in profiles}

    matched: Dict[str, InstalledProfile] = {}
    for app_id in WORKSPACE_APP_ORDER:
        expected = f"{APPS[app_id]['name']} {dev_name}".lower()
        if expected in by_name:
            matched[app_id] = by_name[expected]

    default_prof = by_name.get("default profile")
    hub_prof = by_name.get(f"workspace hub {dev_name}".lower())
    return matched, default_prof, hub_prof


def _switch_spec(profile_uuid: str) -> dict:
    return {"type": "switch", "profile_uuid": profile_uuid}


def _web_spec(url: str) -> dict:
    return {"type": "website", "url": url}


def _hk_spec(win_combo: str, mac_combo: Optional[str] = None) -> dict:
    return {"type": "hotkey", "win": win_combo, "mac": mac_combo or win_combo}


def _page_spec(direction: str) -> dict:
    return {"type": "page", "dir": direction}


def _app_button(app_id: str, dev_name: str, matched: Dict[str, InstalledProfile]):
    short, glyph, cat, url = APP_FALLBACK_URLS[app_id]
    if app_id in matched:
        label = f"{short} {dev_name}" if dev_name == "XL" else short
        return (label, glyph, cat, _switch_spec(matched[app_id].uuid))
    return (short, glyph, cat, _web_spec(url))


def _make_action_json(label: str, img_name: str, spec: dict, os_name: str) -> dict:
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
    if t == "switch":
        return {
            "ActionID": aid,
            "LinkedTitle": True,
            "Name": f"Switch to {label}",
            "Plugin": {"Name": "Switch Profile", "UUID": "com.elgato.streamdeck.profile.rotate", "Version": "1.0"},
            "Resources": None,
            "Settings": {
                "DeviceUUID": "",
                "PageIndex": 0,
                "ProfileUUID": spec["profile_uuid"],
            },
            "State": 0,
            "States": [state],
            "UUID": "com.elgato.streamdeck.profile.rotate",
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
    if t == "hotkey":
        combo = spec["win"] if os_name == "windows" else spec["mac"]
        return {
            "ActionID": aid,
            "LinkedTitle": True,
            "Name": label,
            "Plugin": {"Name": "Activate a Key Command", "UUID": "com.elgato.streamdeck.system.hotkey", "Version": "1.0"},
            "Resources": None,
            "Settings": {"Coalesce": True, "Hotkeys": [parse_combo(combo, os_name), EMPTY_HOTKEY, EMPTY_HOTKEY, EMPTY_HOTKEY]},
            "State": 0,
            "States": [state],
            "UUID": "com.elgato.streamdeck.system.hotkey",
        }
    if t == "page":
        is_next = spec["dir"] == "next"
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
    raise ValueError(f"Unsupported hub action type: {t}")


def _build_hub_pages(
    device_id: str,
    matched: Dict[str, InstalledProfile],
    default_prof: Optional[InstalledProfile],
    extra_prof: Optional[InstalledProfile] = None,
) -> List[Tuple[str, List[tuple]]]:
    dev_name = DEVICES[device_id]["name"]
    app_btns = [_app_button(aid, dev_name, matched) for aid in WORKSPACE_APP_ORDER]

    if extra_prof is not None:
        is_stardeck = "stardeck" in extra_prof.name.lower()
        slot8 = (
            extra_prof.name[:12],
            "stardeck" if is_stardeck else "grid_view",
            "text" if is_stardeck else "hub",
            _switch_spec(extra_prof.uuid),
        )
    elif default_prof is not None:
        slot8 = ("Default", "grid_view", "nav", _switch_spec(default_prof.uuid))
    else:
        slot8 = ("Workspace", "hub", "hub", _web_spec("https://workspace.google.com"))

    default_btn = (
        ("Default", "grid_view", "nav", _switch_spec(default_prof.uuid))
        if default_prof is not None
        else ("GitHub Pack", "hub", "hub", _web_spec("https://prgrow.github.io/streamdeck-google-workspace/"))
    )

    if device_id == "xl":
        return [(
            "Workspace Hub",
            app_btns + [slot8] + [
                ("New Sheet",   "new_sheet",   "sheets", _web_spec("https://sheets.new")),
                ("New Doc",     "new_doc",     "docs",   _web_spec("https://docs.new")),
                ("New Deck",    "new_deck",    "slides", _web_spec("https://slides.new")),
                ("New Form",    "checklist",   "num",    _web_spec("https://forms.new")),
                ("New Event",   "cal_event",   "cal",    _web_spec("https://cal.new")),
                ("New Meet",    "meet_new",    "meet",   _web_spec("https://meet.new")),
                ("Open Gmail",  "gmail_home",  "gmail",  _web_spec("https://mail.google.com")),
                ("My Drive",    "drive",       "drive",  _web_spec("https://drive.google.com/drive/my-drive")),

                ("Sheets Home", "sheets_home", "sheets", _web_spec("https://docs.google.com/spreadsheets")),
                ("Docs Home",   "docs_home",   "docs",   _web_spec("https://docs.google.com/document")),
                ("Slides Home", "slides_home", "slides", _web_spec("https://docs.google.com/presentation")),
                ("Calendar",    "cal_today",   "cal",    _web_spec("https://calendar.google.com")),
                ("Google Keep", "note",        "paste",  _web_spec("https://keep.google.com")),
                ("Tasks",       "checklist",   "sheets", _web_spec("https://tasks.google.com")),
                ("Contacts",    "people",      "blue",   _web_spec("https://contacts.google.com")),
                ("GitHub Pack", "hub",         "hub",    _web_spec("https://prgrow.github.io/streamdeck-google-workspace/")),

                ("Undo",        "undo",        "blue",   _hk_spec("Primary+Z")),
                ("Redo",        "redo",        "blue",   _hk_spec("Primary+Y", "Cmd+Shift+Z")),
                ("Copy",        "copy",        "paste",  _hk_spec("Primary+C")),
                ("Paste",       "paste",       "paste",  _hk_spec("Primary+V")),
                ("Paste Plain", "paste_plain", "paste",  _hk_spec("Primary+Shift+V")),
                ("Screenshot",  "screenshot",  "indigo", _hk_spec("Win+Shift+S", "Cmd+Shift+4")),
                ("Lock",        "lock",        "danger", _hk_spec("Win+L", "Ctrl+Cmd+Q")),
                default_btn,
            ],
        )]

    if device_id == "mk2":
        return [
            ("Switch App", app_btns + [
                slot8,
                ("New Sheet",   "new_sheet",   "sheets", _web_spec("https://sheets.new")),
                ("New Doc",     "new_doc",     "docs",   _web_spec("https://docs.new")),
                ("New Deck",    "new_deck",    "slides", _web_spec("https://slides.new")),
                ("New Event",   "cal_event",   "cal",    _web_spec("https://cal.new")),
                ("New Meet",    "meet_new",    "meet",   _web_spec("https://meet.new")),
                ("Open Gmail",  "gmail_home",  "gmail",  _web_spec("https://mail.google.com")),
                ("Tools →",     "page_next",   "nav",    _page_spec("next")),
            ]),
            ("Quick Tools", [
                ("My Drive",    "drive",       "drive",  _web_spec("https://drive.google.com/drive/my-drive")),
                ("Google Keep", "note",        "paste",  _web_spec("https://keep.google.com")),
                ("Tasks",       "checklist",   "sheets", _web_spec("https://tasks.google.com")),
                ("New Form",    "checklist",   "num",    _web_spec("https://forms.new")),
                ("GitHub Pack", "hub",         "hub",    _web_spec("https://prgrow.github.io/streamdeck-google-workspace/")),
                ("Undo",        "undo",        "blue",   _hk_spec("Primary+Z")),
                ("Redo",        "redo",        "blue",   _hk_spec("Primary+Y", "Cmd+Shift+Z")),
                ("Copy",        "copy",        "paste",  _hk_spec("Primary+C")),
                ("Paste",       "paste",       "paste",  _hk_spec("Primary+V")),
                ("Paste Plain", "paste_plain", "paste",  _hk_spec("Primary+Shift+V")),
                ("Screenshot",  "screenshot",  "indigo", _hk_spec("Win+Shift+S", "Cmd+Shift+4")),
                ("Lock",        "lock",        "danger", _hk_spec("Win+L", "Ctrl+Cmd+Q")),
                ("Contacts",    "people",      "blue",   _web_spec("https://contacts.google.com")),
                default_btn,
                ("← Hub",       "page_prev",   "nav",    _page_spec("previous")),
            ]),
        ]

    if device_id in ("plus", "neo"):
        return [
            ("Switch App", app_btns + [
                ("More →", "page_next", "nav", _page_spec("next")),
            ]),
            ("Quick Create", [
                ("New Sheet",   "new_sheet",   "sheets", _web_spec("https://sheets.new")),
                ("New Doc",     "new_doc",     "docs",   _web_spec("https://docs.new")),
                ("New Deck",    "new_deck",    "slides", _web_spec("https://slides.new")),
                ("New Meet",    "meet_new",    "meet",   _web_spec("https://meet.new")),
                ("New Event",   "cal_event",   "cal",    _web_spec("https://cal.new")),
                ("Paste Plain", "paste_plain", "paste",  _hk_spec("Primary+Shift+V")),
                slot8,
                ("← Hub",       "page_prev",   "nav",    _page_spec("previous")),
            ]),
        ]

    if device_id == "mini":
        return [
            ("Apps 1", app_btns[:5] + [
                ("More →", "page_next", "nav", _page_spec("next")),
            ]),
            ("Apps 2", app_btns[5:] + [
                slot8,
                ("New Sheet", "new_sheet", "sheets", _web_spec("https://sheets.new")),
                ("New Doc",   "new_doc",   "docs",   _web_spec("https://docs.new")),
                ("← Hub",     "page_prev", "nav",    _page_spec("previous")),
            ]),
        ]

    raise ValueError(f"Unsupported device_id: {device_id}")


def build_hub_profile(
    device_id: str,
    os_name: str,
    installed_for_device: List[InstalledProfile],
    out_dir: Path,
    extra_profile_name: Optional[str] = None,
) -> Path:
    """Build a tailored `Workspace Hub <Device> (<OS>).streamDeckProfile` wired to local UUIDs."""
    dev = DEVICES[device_id]
    os_cfg = OS_TARGETS[os_name]
    cols, rows = dev["cols"], dev["rows"]
    matched, default_prof, _ = match_workspace_profiles(installed_for_device, device_id)

    extra_prof = None
    if extra_profile_name:
        target_low = extra_profile_name.strip().lower()
        for p in installed_for_device:
            if p.name.lower() == target_low:
                extra_prof = p
                break

    pages = _build_hub_pages(device_id, matched, default_prof, extra_prof=extra_prof)

    out_dir.mkdir(parents=True, exist_ok=True)
    profile_name = f"Workspace Hub {dev['name']}"
    filename = f"{profile_name} ({os_cfg['label']}).streamDeckProfile"
    out_path = out_dir / filename

    profile_uuid = str(uuid.uuid4()).upper()
    device_uuid = str(uuid.uuid4())
    default_uuid = str(uuid.uuid4())
    page_uuids = [str(uuid.uuid4()) for _ in pages]

    # Use hardware revision from installed profile if present so it matches user's exact model
    target_model = installed_for_device[0].model if installed_for_device else dev["model"]

    req_plugins = {
        "com.elgato.streamdeck.profile.rotate",
        "com.elgato.streamdeck.system.hotkey",
        "com.elgato.streamdeck.system.website",
    }
    if len(pages) > 1:
        req_plugins.add("com.elgato.streamdeck.page")

    pkg_json = {
        "AppVersion": "8.0.0.24582",
        "DeviceModel": target_model,
        "DeviceSettings": None,
        "FormatVersion": 1,
        "OSType": os_cfg["pkg_os"],
        "OSVersion": os_cfg["pkg_os_ver"],
        "RequiredPlugins": sorted(req_plugins),
    }

    root_manifest = {
        "Device": {"Model": target_model, "UUID": device_uuid},
        "Name": profile_name,
        "Pages": {
            "Current": "00000000-0000-0000-0000-000000000000",
            "Default": default_uuid.lower(),
            "Pages": [u.lower() for u in page_uuids],
        },
        "Version": "3.0",
    }

    base = f"Profiles/{profile_uuid}.sdProfile"
    with zipfile.ZipFile(out_path, "w", zipfile.ZIP_DEFLATED) as zf:
        def add_dir(path: str):
            zi = zipfile.ZipInfo(path if path.endswith("/") else path + "/")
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

        for p_idx, ((p_name, items), p_uuid) in enumerate(zip(pages, page_uuids), start=1):
            if len(items) != cols * rows:
                raise ValueError(f"Hub {device_id} page {p_name} has {len(items)} keys, expected {cols * rows}")
            add_dir(f"{base}/Profiles/{p_uuid.upper()}/")
            add_dir(f"{base}/Profiles/{p_uuid.upper()}/Images/")
            actions = {}
            for idx, (label, glyph, cat, spec) in enumerate(items):
                col, row = idx % cols, idx // cols
                icon = render_icon(label, glyph, cat)
                buf = BytesIO()
                icon.save(buf, format="PNG", optimize=True)
                img_name = f"hub_p{p_idx}_{col}_{row}.png"
                zf.writestr(f"{base}/Profiles/{p_uuid.upper()}/Images/{img_name}", buf.getvalue())
                actions[f"{col},{row}"] = _make_action_json(label, img_name, spec, os_name)

            zf.writestr(
                f"{base}/Profiles/{p_uuid.upper()}/manifest.json",
                json.dumps({"Controllers": [{"Actions": actions, "Type": "Keypad"}], "Icon": "", "Name": p_name}, indent=2),
            )

    return out_path


def _make_hub_return_action(hub_uuid: str) -> dict:
    return {
        "ActionID": str(uuid.uuid4()),
        "LinkedTitle": True,
        "Name": "Workspace Hub",
        "Plugin": {"Name": "Switch Profile", "UUID": "com.elgato.streamdeck.profile.rotate", "Version": "1.0"},
        "Resources": None,
        "Settings": {"DeviceUUID": "", "PageIndex": 0, "ProfileUUID": hub_uuid},
        "State": 0,
        "States": [{
            "FontFamily": "",
            "FontSize": 10,
            "FontStyle": "",
            "FontUnderline": False,
            "Image": "Images/hub_back.png",
            "OutlineThickness": 2,
            "ShowTitle": False,
            "Title": "Hub",
            "TitleAlignment": "bottom",
            "TitleColor": "#ffffff",
        }],
        "UUID": "com.elgato.streamdeck.profile.rotate",
    }


def wire_hub_return_keys(
    installed_for_device: List[InstalledProfile],
    device_id: str,
    hub_uuid: str,
    backup_dir: Optional[Path] = None,
    include_default: bool = True,
    dry_run: bool = False,
) -> List[str]:
    """Wire a 1-tap `Hub` return button onto all installed Workspace profiles + Default Profile."""
    dev = DEVICES[device_id]
    cols, rows = dev["cols"], dev["rows"]
    matched, default_prof, _ = match_workspace_profiles(installed_for_device, device_id)
    changes: List[str] = []

    hub_icon_bytes = BytesIO()
    render_icon("Hub", "hub", "hub").save(hub_icon_bytes, format="PNG", optimize=True)
    png_data = hub_icon_bytes.getvalue()

    timestamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    if backup_dir is not None and not dry_run:
        (backup_dir / timestamp).mkdir(parents=True, exist_ok=True)

    # Slot next to bottom-right page nav key on the last page of each Workspace profile
    target_slot = f"{cols - 2},{rows - 1}"

    for app_id in WORKSPACE_APP_ORDER:
        prof = matched.get(app_id)
        if not prof or not prof.pages:
            continue
        last_page_dir = prof.path / "Profiles" / prof.pages[-1]
        pm_path = last_page_dir / "manifest.json"
        if not pm_path.exists():
            continue

        pm = json.loads(pm_path.read_text(encoding="utf-8"))
        actions = pm["Controllers"][0].get("Actions") or {}

        # Idempotent check: skip if already wired to this hub_uuid
        existing = actions.get(target_slot)
        if (
            existing
            and existing.get("UUID") == "com.elgato.streamdeck.profile.rotate"
            and (existing.get("Settings") or {}).get("ProfileUUID") == hub_uuid
        ):
            changes.append(f"[unchanged] {prof.name} (already wired at {target_slot})")
            continue

        changes.append(f"[wire] {prof.name} -> last page ({target_slot})")
        if not dry_run:
            if backup_dir is not None:
                shutil.copyfile(pm_path, backup_dir / timestamp / f"{prof.uuid}_lastpage_manifest.json")
            img_dir = last_page_dir / "Images"
            img_dir.mkdir(parents=True, exist_ok=True)
            (img_dir / "hub_back.png").write_bytes(png_data)
            actions[target_slot] = _make_hub_return_action(hub_uuid)
            pm["Controllers"][0]["Actions"] = actions
            pm_path.write_text(json.dumps(pm, indent=2), encoding="utf-8")

    # Wire first free slot on Default Profile Page 1 (never overwrite existing user buttons)
    if include_default and default_prof and default_prof.pages:
        p1_dir = default_prof.path / "Profiles" / default_prof.pages[0]
        dpm_path = p1_dir / "manifest.json"
        if dpm_path.exists():
            dpm = json.loads(dpm_path.read_text(encoding="utf-8"))
            actions = dpm["Controllers"][0].get("Actions") or {}

            already = any(
                a.get("UUID") == "com.elgato.streamdeck.profile.rotate"
                and (a.get("Settings") or {}).get("ProfileUUID") == hub_uuid
                for a in actions.values()
            )
            if already:
                changes.append(f"[unchanged] {default_prof.name} (already has Hub key)")
            else:
                free_slot = None
                for r in range(rows):
                    for c in range(cols):
                        if f"{c},{r}" not in actions:
                            free_slot = f"{c},{r}"
                            break
                    if free_slot:
                        break
                if free_slot:
                    changes.append(f"[wire] {default_prof.name} -> page 1 ({free_slot})")
                    if not dry_run:
                        if backup_dir is not None:
                            shutil.copyfile(dpm_path, backup_dir / timestamp / f"{default_prof.uuid}_default_manifest.json")
                        img_dir = p1_dir / "Images"
                        img_dir.mkdir(parents=True, exist_ok=True)
                        (img_dir / "hub_back.png").write_bytes(png_data)
                        actions[free_slot] = _make_hub_return_action(hub_uuid)
                        dpm["Controllers"][0]["Actions"] = actions
                        dpm_path.write_text(json.dumps(dpm, indent=2), encoding="utf-8")

    return changes
