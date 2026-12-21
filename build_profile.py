"""CLI entry point to build Google Workspace Stream Deck profiles and bundles.

Usage:
  python build_profile.py                            # Build all 24 profiles + bundles + previews
  python build_profile.py --app sheets --device xl   # Build a subset
  python build_profile.py --no-previews              # Skip regenerating assets/*.png
"""

import argparse
from pathlib import Path
import zipfile

from generator.apps import APPS
from generator.profile_builder import (
    DEVICES,
    OS_TARGETS,
    build_single_profile,
    render_multidevice_showcase,
)
from generator.site_builder import build_site_assets

ROOT_DIR = Path(__file__).resolve().parent
DIST_DIR = ROOT_DIR / "dist"
ASSETS_DIR = ROOT_DIR / "assets"
DOCS_DIR = ROOT_DIR / "docs"


def create_release_bundles(built_paths: dict, out_dir: Path):
    """Create per-OS and full-suite ZIP bundles inside dist/bundles/ for 1-click downloads."""
    bundle_dir = out_dir / "bundles"
    bundle_dir.mkdir(parents=True, exist_ok=True)

    # Per-OS bundles (contains XL, MK2, Mini folders for all 4 apps)
    for os_name, paths in built_paths.items():
        if not paths:
            continue
        os_label = OS_TARGETS[os_name]["label"]
        bundle_path = bundle_dir / f"Google-Workspace-StreamDeck-{os_label}.zip"
        with zipfile.ZipFile(bundle_path, "w", zipfile.ZIP_DEFLATED) as zf:
            for p in sorted(paths):
                rel = p.relative_to(out_dir / os_name)
                zf.write(p, arcname=str(rel))
        print(f"Bundle: {bundle_path.name} ({len(paths)} profiles, {bundle_path.stat().st_size:,} bytes)")


def main():
    parser = argparse.ArgumentParser(description="Build Google Workspace Stream Deck profiles.")
    parser.add_argument("--app", choices=list(APPS.keys()), action="append", help="App(s) to build (default: all)")
    parser.add_argument("--device", choices=list(DEVICES.keys()), action="append", help="Device(s) to build (default: all)")
    parser.add_argument("--os", choices=list(OS_TARGETS.keys()), action="append", dest="oses", help="OS target(s) to build (default: all)")
    parser.add_argument("--out-dir", type=Path, default=DIST_DIR, help="Output directory for .streamDeckProfile files")
    parser.add_argument("--no-previews", action="store_true", help="Skip generating assets/*.png preview sheets")
    parser.add_argument("--no-bundles", action="store_true", help="Skip creating dist/bundles/*.zip packs")
    parser.add_argument("--no-site", action="store_true", help="Skip updating docs/data.json and docs/icons/ for GitHub Pages")
    args = parser.parse_args()

    apps = args.app or list(APPS.keys())
    devices = args.device or list(DEVICES.keys())
    oses = args.oses or list(OS_TARGETS.keys())

    icon_cache = {}
    built_by_os = {o: [] for o in oses}

    for os_name in oses:
        for device_id in devices:
            for app_id in apps:
                gen_preview = (
                    not args.no_previews
                    and os_name == oses[0]
                    and (device_id == "xl" or (app_id == "sheets" and device_id in ("mk2", "plus", "mini")))
                )
                out_path = build_single_profile(
                    app_id=app_id,
                    device_id=device_id,
                    os_name=os_name,
                    out_dir=args.out_dir,
                    icon_cache=icon_cache,
                    preview_dir=ASSETS_DIR if gen_preview else None,
                )
                built_by_os[os_name].append(out_path)
                print(f"Built {out_path.relative_to(args.out_dir)} ({out_path.stat().st_size:,} bytes)")

    if not args.no_previews and "sheets" in apps and "mk2" in devices and "plus" in devices and "mini" in devices:
        for extra in ASSETS_DIR.glob("sheets-mk2-page[23].png"):
            extra.unlink(missing_ok=True)
        for extra in ASSETS_DIR.glob("sheets-plus-page[234].png"):
            extra.unlink(missing_ok=True)
        for extra in ASSETS_DIR.glob("sheets-mini-page[234].png"):
            extra.unlink(missing_ok=True)
        showcase = render_multidevice_showcase(ASSETS_DIR)
        print(f"Saved {showcase.relative_to(ROOT_DIR)}")

    if not args.no_bundles:
        create_release_bundles(built_by_os, args.out_dir)

    if not args.no_site and apps == list(APPS.keys()) and devices == list(DEVICES.keys()):
        data_path = build_site_assets(DOCS_DIR, icon_cache)
        print(f"Updated interactive site data: {data_path.relative_to(ROOT_DIR)}")

    total = sum(len(v) for v in built_by_os.values())
    print(f"\nDone! Generated {total} profiles ({len(icon_cache)} unique custom icons).")


if __name__ == "__main__":
    main()
