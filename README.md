# Google Workspace — Elgato Stream Deck Profile Pack

[![Build & Release](https://github.com/PRGROW/streamdeck-google-workspace/actions/workflows/release.yml/badge.svg)](https://github.com/PRGROW/streamdeck-google-workspace/actions/workflows/release.yml)
[![Latest Release](https://img.shields.io/github/v/release/PRGROW/streamdeck-google-workspace?color=22c55e)](https://github.com/PRGROW/streamdeck-google-workspace/releases/latest)
[![Interactive Preview](https://img.shields.io/badge/Interactive_Preview-GitHub_Pages-3b82f6)](https://prgrow.github.io/streamdeck-google-workspace/)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

A free, open-source **Google Workspace** profile suite for **Elgato Stream Deck** featuring **191 custom 144×144 dark-glass icons** across **4 apps**, **3 Stream Deck sizes**, and **both Windows & macOS** — plus a modular Python generator so you can customize any key, formula, snippet, or color and rebuild in seconds.

> **[Try the Interactive Virtual Stream Deck Preview →](https://prgrow.github.io/streamdeck-google-workspace/)**
> Click any button on the virtual XL, MK.2, or Mini deck to inspect Windows & macOS shortcuts and flip pages live before downloading.

## What's Included (24 Profiles)

| App | Stream Deck XL (8×4) | Stream Deck MK.2 / Classic (5×3) | Stream Deck Mini (3×2) | OS Support |
| --- | --- | --- | --- | --- |
| **Google Sheets** | 2 pages (64 keys) | 3 pages (45 keys) | 4 pages (24 keys) | Windows & macOS |
| **Google Docs** | 2 pages (64 keys) | 3 pages (45 keys) | 4 pages (24 keys) | Windows & macOS |
| **Google Slides** | 2 pages (64 keys) | 3 pages (45 keys) | 4 pages (24 keys) | Windows & macOS |
| **Gmail** | 2 pages (64 keys) | 3 pages (45 keys) | 4 pages (24 keys) | Windows & macOS |

## Quick Install

1. Open the **[Latest Release](https://github.com/PRGROW/streamdeck-google-workspace/releases/latest)** or use the **[Interactive Preview](https://prgrow.github.io/streamdeck-google-workspace/)**.
2. Either download a **full OS pack** (`Google-Workspace-StreamDeck-Windows.zip` or `Google-Workspace-StreamDeck-macOS.zip`) or pick any individual **`.streamDeckProfile`** file for your device (`XL`, `MK2`, or `Mini`) and OS (`Windows` or `macOS`).
3. Double-click the `.streamDeckProfile` file (or go to **Stream Deck → Settings → Profiles → Import**) and confirm the prompt.
4. **Gmail one-time setup:** Turn on Gmail shortcuts under **Gmail → Settings (⚙️) → See all settings → General → Keyboard shortcuts on → Save Changes**.

> **Requirements:** Elgato Stream Deck software **v7.3 or later** (Stream Deck XL `20GAT9901`, MK.2 / Classic `20GBA9901`, or Mini `20GAI9901`). All profiles use native Google Workspace browser shortcuts — no third-party Stream Deck plugins required.

---

## Visual Previews

### Multi-Device Layouts (MK.2 & Mini)
![Stream Deck MK.2 and Mini Layouts](assets/multi-device-preview.png)

### Google Sheets XL
**Page 1 — Essentials**
![Google Sheets XL Page 1](assets/sheets-xl-page1.png)

**Page 2 — Borders & Tools**
![Google Sheets XL Page 2](assets/sheets-xl-page2.png)

### Google Docs XL
**Page 1 — Essentials**
![Google Docs XL Page 1](assets/docs-xl-page1.png)

**Page 2 — Structure & Tools**
![Google Docs XL Page 2](assets/docs-xl-page2.png)

### Google Slides XL
**Page 1 — Essentials**
![Google Slides XL Page 1](assets/slides-xl-page1.png)

**Page 2 — Arrange & Present**
![Google Slides XL Page 2](assets/slides-xl-page2.png)

### Gmail XL
**Page 1 — Inbox & Triage**
![Gmail XL Page 1](assets/gmail-xl-page1.png)

**Page 2 — Compose & Views**
![Gmail XL Page 2](assets/gmail-xl-page2.png)

---

## Highlights by App

- **Google Sheets:** One-tap `sheets.new`, Paste Values / Paste Format, Currency / Percent / Decimal formatting (macOS-safe `Ctrl+Shift+1..5` bindings included), all border controls, row/column insert/delete/hide, tab switching, filter menu, timestamps, and instant formula starters (`=SUM(`, `=AVERAGE(`, `=XLOOKUP(`, `=IF(`, `=COUNTIF(`, `=SUMIF(`).
- **Google Docs:** `docs.new`, Paste Plain Text, Copy/Paste Formatting, Headings 1–6 + Normal, Bullets / Numbered / Checklist, Word Count, Voice Typing, Footnotes, Page Break, Indent/Outdent, Zoom, and quick text snippets (`TODO:`, `NOTE:`, checkmark, arrow, em dash, divider).
- **Google Slides:** `slides.new`, New / Duplicate Slide, Present from Current or Start, Exit Show, Speaker Notes, Group / Ungroup, Bring Forward / Send Backward / To Front / To Back, Zoom, and full text formatting.
- **Gmail:** Compose, Send, Reply, Reply All, Forward, Archive, Delete, Snooze, Star, Mark Read/Unread, Spam, Mute, Label, Move To, CC/BCC, one-click Inbox/Starred/Snoozed/Sent/Drafts/All Mail views, and search operator snippets (`has:attachment `, `is:unread `, `from:`).

---

## Customizing & Building from Source

Every icon and `.streamDeckProfile` archive is built programmatically with Python and Pillow:

```bash
pip install -r requirements.txt

# Build all 24 profiles, preview sheets, and Windows/macOS bundles
python build_profile.py

# Or build a single profile
python build_profile.py --app docs --device mk2 --os macos

# Run automated structural & hotkey validation tests
python -m unittest discover -s tests -v
```

### Project Layout
- [`build_profile.py`](build_profile.py) — CLI entry point & OS ZIP bundler
- [`generator/apps.py`](generator/apps.py) — Declarative key catalogs & XL / MK.2 / Mini page layouts for Sheets, Docs, Slides, and Gmail
- [`generator/keycodes.py`](generator/keycodes.py) — Windows Win32 `VK_*` & macOS Carbon `kVK_*` hotkey encoder
- [`generator/icons.py`](generator/icons.py) — 4× supersampled 144×144 dark-glass icon renderer
- [`generator/profile_builder.py`](generator/profile_builder.py) — Stream Deck v3 `.streamDeckProfile` packager
- [`tests/test_profiles.py`](tests/test_profiles.py) — Automated validation suite run on every push and release
- [`.github/workflows/release.yml`](.github/workflows/release.yml) — Automated CI/CD workflow that tests, builds, and attaches all 26 release assets whenever a `v*` tag is pushed

## License

MIT — see [LICENSE](LICENSE).
