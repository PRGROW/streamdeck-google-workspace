# Google Workspace — Elgato Stream Deck Profile Pack

[![Build & Release](https://github.com/PRGROW/streamdeck-google-workspace/actions/workflows/release.yml/badge.svg)](https://github.com/PRGROW/streamdeck-google-workspace/actions/workflows/release.yml)
[![Latest Release](https://img.shields.io/github/v/release/PRGROW/streamdeck-google-workspace?color=22c55e)](https://github.com/PRGROW/streamdeck-google-workspace/releases/latest)
[![Interactive Preview](https://img.shields.io/badge/Interactive_Preview-GitHub_Pages-3b82f6)](https://prgrow.github.io/streamdeck-google-workspace/)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

A free, open-source **Google Workspace** profile suite for **Elgato Stream Deck** featuring custom 144×144 dark-glass icons across **7 apps**, **5 Stream Deck models**, and **both Windows & macOS** (70 ready-to-import profiles) — plus a modular Python generator so you can customize any key, formula, snippet, or color and rebuild in seconds.

> **[Try the Interactive Virtual Stream Deck Preview →](https://prgrow.github.io/streamdeck-google-workspace/)**
> Click any button on the virtual **XL, MK.2, +, Neo, or Mini** deck to inspect Windows & macOS shortcuts, flip pages live, and download directly.

## What's Included (70 Profiles)

| App | XL (8×4) | MK.2 / Classic (5×3) | Stream Deck + (4×2) | Stream Deck Neo (4×2) | Mini (3×2) | OS Support |
| --- | --- | --- | --- | --- | --- | --- |
| **Google Sheets** | 2 pages (64 keys) | 3 pages (45 keys) | 4 pages (32 keys) | 4 pages (32 keys) | 4 pages (24 keys) | Windows & macOS |
| **Google Docs** | 2 pages (64 keys) | 3 pages (45 keys) | 4 pages (32 keys) | 4 pages (32 keys) | 4 pages (24 keys) | Windows & macOS |
| **Google Slides** | 2 pages (64 keys) | 3 pages (45 keys) | 4 pages (32 keys) | 4 pages (32 keys) | 4 pages (24 keys) | Windows & macOS |
| **Gmail** | 2 pages (64 keys) | 3 pages (45 keys) | 4 pages (32 keys) | 4 pages (32 keys) | 4 pages (24 keys) | Windows & macOS |
| **Google Calendar** | 2 pages (64 keys) | 3 pages (45 keys) | 4 pages (32 keys) | 4 pages (32 keys) | 4 pages (24 keys) | Windows & macOS |
| **Google Drive** | 2 pages (64 keys) | 3 pages (45 keys) | 4 pages (32 keys) | 4 pages (32 keys) | 4 pages (24 keys) | Windows & macOS |
| **Google Meet** | 2 pages (64 keys) | 3 pages (45 keys) | 4 pages (32 keys) | 4 pages (32 keys) | 4 pages (24 keys) | Windows & macOS |

## Quick Install

1. Open the **[Latest Release](https://github.com/PRGROW/streamdeck-google-workspace/releases/latest)** or use the **[Interactive Preview](https://prgrow.github.io/streamdeck-google-workspace/)**.
2. Download either a **full OS pack** (`Google-Workspace-StreamDeck-Windows.zip` or `Google-Workspace-StreamDeck-macOS.zip`) or any individual **`.streamDeckProfile`** file for your device (`XL`, `MK2`, `Plus`, `Neo`, or `Mini`) and OS (`Windows` or `macOS`).
3. Double-click the `.streamDeckProfile` file (or go to **Stream Deck → Settings → Profiles → Import**) and confirm the prompt.
4. **One-time browser toggle (Gmail & Calendar only):** Enable keyboard shortcuts in **Gmail → Settings (⚙️) → See all settings → General → Keyboard shortcuts on → Save Changes**, and **Google Calendar → Settings (⚙️) → General → Keyboard shortcuts → Enable**.

> **Requirements:** Elgato Stream Deck software **v7.3 or later** (XL `20GAT9901`, MK.2 / Classic `20GBA9901`, Plus `20GBD9901`, Neo `20GBJ9901`, or Mini `20GAI9901`). Zero third-party Stream Deck plugins required.

## 1-Tap Workspace Hub Installer

Because Stream Deck's native **Switch Profile** button references each machine's local profile UUIDs, this repository includes **`install_hub.py`** — a cross-platform tool (Windows & macOS, all 5 Stream Deck models) that scans your installed Google Workspace profiles, builds a custom **Workspace Hub** wired to your local UUIDs, and optionally adds a 1-tap **Hub** return key to every Google Workspace profile and your Default Profile (with automatic manifest backups in `hub_backups/`).

```bash
pip install -r requirements.txt

# 1. Detect installed Google Workspace profiles, build your custom Hub, and open it in Stream Deck
python install_hub.py --open

# 2. After confirming the import in Stream Deck, wire 1-tap Hub return keys onto every Workspace profile
python install_hub.py --wire-return --restart-streamdeck
```

**Handy flags:**
- `--dry-run` — Preview detected profiles and planned changes without touching any files.
- `--extra "StarDeck XL"` — Pin any extra installed Stream Deck profile onto your Hub's top row.
- `--no-default` — Skip adding a Hub button to your `Default Profile`.

---

## Visual Previews

### Multi-Device Layouts (MK.2, Stream Deck + / Neo, Mini)
![Stream Deck MK.2, Plus/Neo, and Mini Layouts](assets/multi-device-preview.png)

### Google Sheets XL
![Google Sheets XL Page 1](assets/sheets-xl-page1.png)
![Google Sheets XL Page 2](assets/sheets-xl-page2.png)

### Google Docs XL
![Google Docs XL Page 1](assets/docs-xl-page1.png)
![Google Docs XL Page 2](assets/docs-xl-page2.png)

### Google Slides XL
![Google Slides XL Page 1](assets/slides-xl-page1.png)
![Google Slides XL Page 2](assets/slides-xl-page2.png)

### Gmail XL
![Gmail XL Page 1](assets/gmail-xl-page1.png)
![Gmail XL Page 2](assets/gmail-xl-page2.png)

### Google Calendar XL
![Google Calendar XL Page 1](assets/calendar-xl-page1.png)
![Google Calendar XL Page 2](assets/calendar-xl-page2.png)

### Google Drive XL
![Google Drive XL Page 1](assets/drive-xl-page1.png)
![Google Drive XL Page 2](assets/drive-xl-page2.png)

### Google Meet XL
![Google Meet XL Page 1](assets/meet-xl-page1.png)
![Google Meet XL Page 2](assets/meet-xl-page2.png)

---

## Customizing & Building from Source

Every icon, `.streamDeckProfile` archive, and GitHub Pages dataset is generated programmatically with Python and Pillow:

```bash
pip install -r requirements.txt

# Build all 70 profiles, preview sheets, Windows/macOS bundles, and docs/ site data
python build_profile.py

# Or build a specific app/device/OS
python build_profile.py --app meet --device plus --os macos

# Run automated structural & hotkey validation tests
python -m unittest discover -s tests -v
```

### Project Layout
- [`build_profile.py`](build_profile.py) — CLI entry point & OS ZIP bundler
- [`install_hub.py`](install_hub.py) — Cross-platform 1-Tap Workspace Hub generator & return-key wirer
- [`generator/apps.py`](generator/apps.py) — Declarative key catalogs & XL / MK.2 / Plus / Neo / Mini page layouts for all 7 Google Workspace apps
- [`generator/hub_builder.py`](generator/hub_builder.py) — Local Stream Deck `ProfilesV3` scanner, Hub packager, and idempotent manifest wirer
- [`generator/keycodes.py`](generator/keycodes.py) — Windows Win32 `VK_*` & macOS Carbon `kVK_*` hotkey encoder
- [`generator/icons.py`](generator/icons.py) — 4× supersampled 144×144 dark-glass icon renderer
- [`generator/profile_builder.py`](generator/profile_builder.py) — Stream Deck v3 `.streamDeckProfile` packager
- [`generator/site_builder.py`](generator/site_builder.py) — Interactive GitHub Pages showcase exporter
- [`tests/test_profiles.py`](tests/test_profiles.py) & [`tests/test_hub.py`](tests/test_hub.py) — Automated validation suite verifying all 70 profiles and Hub installer across all 5 devices & both OSes
- [`.github/workflows/release.yml`](.github/workflows/release.yml) — Automated CI/CD workflow that tests, builds, and attaches all 72 release assets whenever a `v*` tag is pushed

## License

## More Local-First Tools from PRGROW

Explore the full [PRGROW Software Suite](https://prgrow.github.io/prgrow-marketplace-docs/) at [github.com/PRGROW](https://github.com/PRGROW):

- **Want automatic browser-tab switching?** Install **[WorkspaceDeck](https://github.com/PRGROW/workspacedeck)** (Free, MIT) to automatically flip your Stream Deck across Sheets, Docs, Slides, Gmail, Calendar, Drive & Meet without browser extensions.
- **Need Microsoft 365 / Excel power shortcuts?** Check out **[OfficeDeck Pro](https://prgrow.github.io/prgrow-marketplace-docs/officedeck-pro/)** plus **[CallDeck](https://prgrow.github.io/calldeck/)** (Free universal mic mute & meeting controller).
- **Windows 11 Productivity Suite (7-Day Free Trials):** **[ClipVault](https://prgrow.github.io/prgrow-marketplace-docs/clipvault/)** (searchable persistent clipboard & snippets) · **[SnapDesk](https://prgrow.github.io/prgrow-marketplace-docs/snapdesk/)** (multi-monitor window layouts) · **[DeskSwitch](https://prgrow.github.io/prgrow-marketplace-docs/deskswitch/)** · **[MixTray](https://prgrow.github.io/prgrow-marketplace-docs/mixtray/)** · **[VitalsBar](https://prgrow.github.io/prgrow-marketplace-docs/vitalsbar/)**.

## License

MIT — see [LICENSE](LICENSE).
