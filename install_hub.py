"""1-Tap Workspace Hub Installer for Elgato Stream Deck (Windows & macOS).

Scans your local Elgato Stream Deck ProfilesV3 directory, detects every installed
Google Workspace profile (XL, MK.2, +, Neo, or Mini), builds a tailored
`Workspace Hub <Device>.streamDeckProfile` wired directly to your local profile
UUIDs, and optionally wires a 1-tap `Hub` return button onto every Google
Workspace profile + Default Profile.

Usage:
  # Step 1: Build your custom Workspace Hub profile(s) (and open in Stream Deck)
  python install_hub.py --open

  # Step 2: After confirming import in Stream Deck, wire 1-tap Hub return keys
  python install_hub.py --wire-return --restart-streamdeck

  # Preview what will be detected/modified without changing any files:
  python install_hub.py --dry-run

  # Include an extra profile (e.g. StarDeck XL) on the Hub top row:
  python install_hub.py --extra "StarDeck XL" --open
"""

import argparse
from pathlib import Path
import subprocess
import sys
import time

from generator.hub_builder import (
    build_hub_profile,
    default_profiles_dir,
    detect_os,
    discover_installed_profiles,
    match_workspace_profiles,
    wire_hub_return_keys,
)
from generator.profile_builder import DEVICES, OS_TARGETS

ROOT_DIR = Path(__file__).resolve().parent
HUB_OUT_DIR = ROOT_DIR / "dist" / "hub"
BACKUP_DIR = ROOT_DIR / "hub_backups"


def open_in_streamdeck(profile_path: Path, os_name: str):
    if os_name == "macos":
        subprocess.run(["open", str(profile_path)], check=False)
    else:
        sd_exe = Path(r"C:\Program Files\Elgato\StreamDeck\StreamDeck.exe")
        if sd_exe.exists():
            subprocess.Popen([str(sd_exe), str(profile_path)])
        else:
            subprocess.run(["cmd", "/c", "start", "", str(profile_path)], check=False)


def stop_streamdeck(os_name: str):
    if os_name == "macos":
        subprocess.run(["osascript", "-e", 'quit app "Elgato Stream Deck"'], check=False)
        time.sleep(2)
    else:
        subprocess.run(["taskkill", "/IM", "StreamDeck.exe", "/F"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=False)
        time.sleep(1.5)


def start_streamdeck(os_name: str):
    if os_name == "macos":
        subprocess.run(["open", "-a", "Elgato Stream Deck"], check=False)
    else:
        sd_exe = Path(r"C:\Program Files\Elgato\StreamDeck\StreamDeck.exe")
        if sd_exe.exists():
            subprocess.Popen(["explorer.exe", str(sd_exe)])


def main():
    parser = argparse.ArgumentParser(description="Generate and wire a 1-Tap Google Workspace Hub for Elgato Stream Deck.")
    parser.add_argument("--profiles-dir", type=Path, default=None, help="Override Stream Deck ProfilesV3 directory")
    parser.add_argument("--device", choices=list(DEVICES.keys()), action="append", help="Limit to specific device(s)")
    parser.add_argument("--os", choices=list(OS_TARGETS.keys()), default=None, dest="os_name", help="Override target OS")
    parser.add_argument("--out-dir", type=Path, default=HUB_OUT_DIR, help="Where to save generated Hub .streamDeckProfile")
    parser.add_argument("--extra", type=str, default=None, help='Optional extra profile name to pin on the Hub (e.g. "StarDeck XL")')
    parser.add_argument("--open", action="store_true", help="Automatically open generated Hub profile(s) in Stream Deck")
    parser.add_argument("--wire-return", action="store_true", help="Wire 1-tap Hub return buttons onto installed Google Workspace profiles")
    parser.add_argument("--no-default", action="store_true", help="Do not add a Hub button to Default Profile when using --wire-return")
    parser.add_argument("--restart-streamdeck", action="store_true", help="Safely stop and relaunch Stream Deck around --wire-return")
    parser.add_argument("--dry-run", action="store_true", help="Show detected profiles and planned changes without writing files")
    args = parser.parse_args()

    os_name = args.os_name or detect_os()
    profiles_dir = args.profiles_dir or default_profiles_dir(os_name)

    print(f"Scanning Stream Deck profiles in: {profiles_dir}")
    grouped = discover_installed_profiles(profiles_dir)
    if not grouped:
        print("No Stream Deck ProfilesV3 found. Install at least one Google Workspace profile first, or pass --profiles-dir.")
        sys.exit(1)

    target_devices = args.device or list(grouped.keys())
    found_any = False

    if args.wire_return and args.restart_streamdeck and not args.dry_run:
        print("Stopping Stream Deck before updating manifests...")
        stop_streamdeck(os_name)

    try:
        for dev_id in target_devices:
            profs = grouped.get(dev_id, [])
            if not profs:
                continue
            matched, default_prof, hub_prof = match_workspace_profiles(profs, dev_id)
            if not matched and not hub_prof:
                continue

            found_any = True
            dev_label = DEVICES[dev_id]["full_name"]
            print(f"\n=== {dev_label} ({len(matched)} Google Workspace profiles detected) ===")
            for app_id, p in matched.items():
                print(f"  - {p.name} ({p.uuid})")

            if args.wire_return:
                if not hub_prof:
                    print(f"  ! Workspace Hub {DEVICES[dev_id]['name']} is not imported yet.")
                    print("    Run `python install_hub.py --open` first, confirm the import in Stream Deck, then re-run `--wire-return`.")
                    continue
                changes = wire_hub_return_keys(
                    installed_for_device=profs,
                    device_id=dev_id,
                    hub_uuid=hub_prof.uuid,
                    backup_dir=BACKUP_DIR,
                    include_default=not args.no_default,
                    dry_run=args.dry_run,
                )
                for line in changes:
                    print(f"  {line}")
            else:
                if args.dry_run:
                    print(f"  [dry-run] Would generate Workspace Hub {DEVICES[dev_id]['name']} ({OS_TARGETS[os_name]['label']}).streamDeckProfile")
                else:
                    hub_path = build_hub_profile(
                        device_id=dev_id,
                        os_name=os_name,
                        installed_for_device=profs,
                        out_dir=args.out_dir,
                        extra_profile_name=args.extra,
                    )
                    print(f"  Built: {hub_path}")
                    if args.open:
                        print("  Opening in Stream Deck — click Confirm/Add when prompted...")
                        open_in_streamdeck(hub_path, os_name)
                    else:
                        print("  Next: Double-click the file above to import it, then run `python install_hub.py --wire-return --restart-streamdeck`.")
    finally:
        if args.wire_return and args.restart_streamdeck and not args.dry_run:
            print("\nRestarting Stream Deck...")
            start_streamdeck(os_name)

    if not found_any:
        print("No installed Google Workspace profiles were matched (e.g., 'Google Sheets XL', 'Google Docs MK2').")
        print("Import the .streamDeckProfile files from GitHub Releases first, then re-run this script.")
        sys.exit(1)


if __name__ == "__main__":
    main()
