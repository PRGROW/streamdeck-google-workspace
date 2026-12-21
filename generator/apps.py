"""Declarative Google Workspace key catalogs (Sheets, Docs, Slides, Gmail).

Each key entry is a KeySpec:
  - key_id: unique stable identifier within an app
  - label: short button label shown on the tile
  - glyph: icon renderer glyph id (see generator/icons.py)
  - cat: color category (see generator/icons.py)
  - action: dict describing 'hotkey', 'website', 'text', or 'page'
"""

from dataclasses import dataclass
from typing import Dict, List, Optional


@dataclass(frozen=True)
class KeySpec:
    key_id: str
    label: str
    glyph: str
    cat: str
    action: dict


def hk(combo: str, *, mac: Optional[str] = None) -> dict:
    """Cross-platform hotkey action. Uses `combo` for both unless `mac` is provided."""
    return {"type": "hotkey", "win": combo, "mac": mac if mac is not None else combo}


def web(url: str) -> dict:
    return {"type": "website", "url": url}


def txt(snippet: str) -> dict:
    return {"type": "text", "text": snippet}


def page_next(label: str = "Next →", cat: str = "nav") -> KeySpec:
    return KeySpec("page_next", label, "page_next", cat, {"type": "page", "dir": "next"})


def page_prev(label: str = "← Back", cat: str = "nav") -> KeySpec:
    return KeySpec("page_prev", label, "page_prev", cat, {"type": "page", "dir": "previous"})


def _index(specs: List[KeySpec]) -> Dict[str, KeySpec]:
    out = {}
    for s in specs:
        if s.key_id in out:
            raise ValueError(f"Duplicate key_id: {s.key_id}")
        out[s.key_id] = s
    return out


# =============================================================================
# 1. GOOGLE SHEETS
# =============================================================================
SHEETS_KEYS = _index([
    # Essentials
    KeySpec("new_sheet",     "New Sheet",     "new_sheet",    "sheets",  web("https://sheets.new")),
    KeySpec("sheets_home",   "Sheets Home",   "sheets_home",  "sheets",  web("https://docs.google.com/spreadsheets")),
    KeySpec("undo",          "Undo",          "undo",         "blue",    hk("Primary+Z")),
    KeySpec("redo",          "Redo",          "redo",         "blue",    hk("Primary+Y", mac="Cmd+Shift+Z")),
    KeySpec("paste_val",     "Paste Values",  "paste_val",    "paste",   hk("Primary+Shift+V")),
    KeySpec("paste_fmt",     "Paste Format",  "paste_fmt",    "paste",   hk("Primary+Secondary+V")),
    KeySpec("find_replace",  "Find & Repl",   "find_replace", "blue",    hk("Primary+H", mac="Cmd+Shift+H")),
    KeySpec("menu_search",   "Menu Search",   "menu_search",  "blue",    hk("Secondary+/")),

    KeySpec("bold",          "Bold",          "bold",         "text",    hk("Primary+B")),
    KeySpec("italic",        "Italic",        "italic",       "text",    hk("Primary+I")),
    KeySpec("underline",     "Underline",     "underline",    "text",    hk("Primary+U")),
    KeySpec("strike",        "Strike",        "strike",       "text",    hk("Alt+Shift+5", mac="Cmd+Shift+X")),
    KeySpec("currency",      "Currency",      "currency",     "num",     hk("Ctrl+Shift+4")),  # Ctrl+Shift+4 on both Win & Mac
    KeySpec("percent",       "Percent",       "percent",      "num",     hk("Ctrl+Shift+5")),
    KeySpec("decimal",       "Decimal",       "decimal",      "num",     hk("Ctrl+Shift+1")),
    KeySpec("clear_fmt",     "Clear Fmt",     "clear_fmt",    "danger",  hk("Primary+\\")),

    KeySpec("align_left",    "Align Left",    "align_left",   "text",    hk("Primary+Shift+L")),
    KeySpec("align_center",  "Center",        "align_center", "text",    hk("Primary+Shift+E")),
    KeySpec("align_right",   "Align Right",   "align_right",  "text",    hk("Primary+Shift+R")),
    KeySpec("fill_down",     "Fill Down",     "fill_down",    "paste",   hk("Primary+D")),
    KeySpec("fill_right",    "Fill Right",    "fill_right",   "paste",   hk("Primary+R")),
    KeySpec("insert_date",   "Insert Date",   "date",         "sheets",  hk("Primary+;")),
    KeySpec("show_formulas", "Formulas",      "formulas",     "formula", hk("Ctrl+`")),
    KeySpec("insert_link",   "Insert Link",   "link",         "blue",    hk("Primary+K")),

    KeySpec("sel_row",       "Select Row",    "sel_row",      "collab",  hk("Shift+SPACE")),
    KeySpec("sel_col",       "Select Col",    "sel_col",      "collab",  hk("Ctrl+SPACE")),
    KeySpec("insert_rc",     "Insert R/C",    "insert_rc",    "sheets",  hk("Ctrl+Alt+Shift+=", mac="Cmd+Option+=")),
    KeySpec("delete_rc",     "Delete R/C",    "delete_rc",    "danger",  hk("Ctrl+Alt+-", mac="Cmd+Option+-")),
    KeySpec("comment",       "Comment",       "comment",      "collab",  hk("Primary+Secondary+M")),
    KeySpec("prev_tab",      "Prev Tab",      "prev_tab",     "sheets",  hk("Secondary+UP")),
    KeySpec("next_tab",      "Next Tab",      "next_tab",     "sheets",  hk("Secondary+DOWN")),

    # Borders & Tools
    KeySpec("border_outer",  "Outer Bdr",     "border_outer",  "border", hk("Secondary+Shift+7")),
    KeySpec("border_top",    "Top Border",    "border_top",    "border", hk("Secondary+Shift+1")),
    KeySpec("border_bottom", "Bottom Bdr",    "border_bottom", "border", hk("Secondary+Shift+3")),
    KeySpec("border_left",   "Left Border",   "border_left",   "border", hk("Secondary+Shift+4")),
    KeySpec("border_right",  "Right Bdr",     "border_right",  "border", hk("Secondary+Shift+2")),
    KeySpec("border_clear",  "Clear Bdr",     "border_clear",  "danger", hk("Secondary+Shift+6")),
    KeySpec("fmt_date",      "Fmt Date",      "date",          "num",    hk("Ctrl+Shift+3")),
    KeySpec("fmt_time",      "Fmt Time",      "time",          "num",    hk("Ctrl+Shift+2")),

    KeySpec("hide_row",      "Hide Row",      "hide_row",      "danger", hk("Primary+Secondary+9")),
    KeySpec("hide_col",      "Hide Col",      "hide_col",      "danger", hk("Primary+Secondary+0")),
    KeySpec("insert_note",   "Insert Note",   "note",          "collab", hk("Shift+F2")),
    KeySpec("comment_list",  "Comments",      "thread",        "collab", hk("Primary+Secondary+Shift+A")),
    KeySpec("filter_menu",   "Filter Menu",   "filter",        "collab", hk("Primary+Secondary+R")),
    KeySpec("insert_time",   "Insert Time",   "time",          "sheets", hk("Primary+Shift+;")),
    KeySpec("insert_dt",     "Date & Time",   "datetime",      "sheets", hk("Primary+Secondary+Shift+;")),
    KeySpec("fill_range",    "Fill Range",    "fill_range",    "paste",  hk("Primary+ENTER")),

    KeySpec("new_tab",       "New Tab",       "new_tab",       "sheets", hk("Shift+F11")),
    KeySpec("all_tabs",      "All Tabs",      "list_sheets",   "sheets", hk("Secondary+Shift+K")),
    KeySpec("top_sheet",     "Top of Sheet",  "top_sheet",     "blue",   hk("Ctrl+HOME", mac="Cmd+HOME")),
    KeySpec("end_data",      "End of Data",   "end_data",      "blue",   hk("Ctrl+END", mac="Cmd+END")),
    KeySpec("find",          "Find",          "find",          "blue",   hk("Primary+F")),
    KeySpec("shortcuts",     "Shortcuts",     "shortcuts",     "blue",   hk("Primary+/")),

    KeySpec("fn_sum",        "SUM",           "fn:=SUM(",      "formula", txt("=SUM(")),
    KeySpec("fn_avg",        "AVERAGE",       "fn:=AVG(",      "formula", txt("=AVERAGE(")),
    KeySpec("fn_xlookup",    "XLOOKUP",       "fn:=XLKP",      "formula", txt("=XLOOKUP(")),
    KeySpec("fn_if",         "IF",            "fn:=IF(",       "formula", txt("=IF(")),
    KeySpec("fn_countif",    "COUNTIF",       "fn:=CNTIF",     "formula", txt("=COUNTIF(")),
    KeySpec("fn_sumif",      "SUMIF",         "fn:=SUMIF",     "formula", txt("=SUMIF(")),
    KeySpec("print",         "Print",         "print",         "blue",   hk("Primary+P")),
])

# =============================================================================
# 2. GOOGLE DOCS
# =============================================================================
DOCS_KEYS = _index([
    # Essentials
    KeySpec("new_doc",       "New Doc",       "new_doc",       "docs",   web("https://docs.new")),
    KeySpec("docs_home",     "Docs Home",     "docs_home",     "docs",   web("https://docs.google.com/document")),
    KeySpec("undo",          "Undo",          "undo",          "blue",   hk("Primary+Z")),
    KeySpec("redo",          "Redo",          "redo",          "blue",   hk("Primary+Y", mac="Cmd+Shift+Z")),
    KeySpec("paste_plain",   "Paste Plain",   "paste_plain",   "paste",  hk("Primary+Shift+V")),
    KeySpec("copy_fmt",      "Copy Format",   "copy_fmt",      "paste",  hk("Primary+Secondary+C")),
    KeySpec("paste_fmt",     "Paste Format",  "paste_fmt",     "paste",  hk("Primary+Secondary+V")),
    KeySpec("menu_search",   "Menu Search",   "menu_search",   "blue",   hk("Secondary+/")),

    KeySpec("bold",          "Bold",          "bold",          "text",   hk("Primary+B")),
    KeySpec("italic",        "Italic",        "italic",        "text",   hk("Primary+I")),
    KeySpec("underline",     "Underline",     "underline",     "text",   hk("Primary+U")),
    KeySpec("strike",        "Strike",        "strike",        "text",   hk("Alt+Shift+5", mac="Cmd+Shift+X")),
    KeySpec("align_left",    "Align Left",    "align_left",    "text",   hk("Primary+Shift+L")),
    KeySpec("align_center",  "Center",        "align_center",  "text",   hk("Primary+Shift+E")),
    KeySpec("align_right",   "Align Right",   "align_right",   "text",   hk("Primary+Shift+R")),
    KeySpec("align_justify", "Justify",       "align_justify", "text",   hk("Primary+Shift+J")),

    KeySpec("normal_txt",    "Normal",        "badge:Aa",      "docs",   hk("Primary+Secondary+0")),
    KeySpec("h1",            "Heading 1",     "badge:H1",      "docs",   hk("Primary+Secondary+1")),
    KeySpec("h2",            "Heading 2",     "badge:H2",      "docs",   hk("Primary+Secondary+2")),
    KeySpec("h3",            "Heading 3",     "badge:H3",      "docs",   hk("Primary+Secondary+3")),
    KeySpec("bullets",       "Bullets",       "bullets",       "num",    hk("Primary+Shift+8")),
    KeySpec("numbered",      "Numbered",      "numbered",      "num",    hk("Primary+Shift+7")),
    KeySpec("checklist",     "Checklist",     "checklist",     "num",    hk("Primary+Shift+9")),
    KeySpec("clear_fmt",     "Clear Fmt",     "clear_fmt",     "danger", hk("Primary+\\")),

    KeySpec("insert_link",   "Insert Link",   "link",          "blue",   hk("Primary+K")),
    KeySpec("comment",       "Comment",       "comment",       "collab", hk("Primary+Secondary+M")),
    KeySpec("find_replace",  "Find & Repl",   "find_replace",  "blue",   hk("Primary+H", mac="Cmd+Shift+H")),
    KeySpec("word_count",    "Word Count",    "word_count",    "indigo", hk("Primary+Shift+C")),
    KeySpec("size_down",     "Size -",        "size_down",     "text",   hk("Primary+Shift+,")),
    KeySpec("size_up",       "Size +",        "size_up",       "text",   hk("Primary+Shift+.")),
    KeySpec("page_break",    "Page Break",    "page_break",    "border", hk("Primary+ENTER")),

    # Structure & Tools
    KeySpec("h4",            "Heading 4",     "badge:H4",      "docs",   hk("Primary+Secondary+4")),
    KeySpec("h5",            "Heading 5",     "badge:H5",      "docs",   hk("Primary+Secondary+5")),
    KeySpec("h6",            "Heading 6",     "badge:H6",      "docs",   hk("Primary+Secondary+6")),
    KeySpec("outdent",       "Outdent",       "outdent",       "text",   hk("Primary+[")),
    KeySpec("indent",        "Indent",        "indent",        "text",   hk("Primary+]")),
    KeySpec("superscript",   "Superscript",   "superscript",   "num",    hk("Primary+.")),
    KeySpec("subscript",     "Subscript",     "subscript",     "num",    hk("Primary+,")),
    KeySpec("footnote",      "Footnote",      "footnote",      "indigo", hk("Primary+Secondary+F")),

    KeySpec("find",          "Find",          "find",          "blue",   hk("Primary+F")),
    KeySpec("next_match",    "Next Match",    "next_tab",      "blue",   hk("Primary+G")),
    KeySpec("prev_match",    "Prev Match",    "prev_tab",      "blue",   hk("Primary+Shift+G")),
    KeySpec("comment_list",  "Comments",      "thread",        "collab", hk("Primary+Secondary+Shift+A")),
    KeySpec("voice_type",    "Voice Type",    "voice",         "collab", hk("Primary+Shift+S")),
    KeySpec("select_all",    "Select All",    "select_all",    "blue",   hk("Primary+A")),
    KeySpec("copy",          "Copy",          "copy",          "paste",  hk("Primary+C")),
    KeySpec("cut",           "Cut",           "cut",           "danger", hk("Primary+X")),

    KeySpec("doc_top",       "Doc Top",       "top_sheet",     "blue",   hk("Ctrl+HOME", mac="Cmd+UP")),
    KeySpec("doc_end",       "Doc End",       "end_data",      "blue",   hk("Ctrl+END", mac="Cmd+DOWN")),
    KeySpec("paste",         "Paste",         "paste",         "paste",  hk("Primary+V")),
    KeySpec("zoom_in",       "Zoom In",       "zoom_in",       "border", hk("Primary+=")),
    KeySpec("zoom_out",      "Zoom Out",      "zoom_out",      "border", hk("Primary+-")),
    KeySpec("zoom_100",      "Zoom 100%",     "zoom_100",      "border", hk("Primary+0")),
    KeySpec("print",         "Print",         "print",         "blue",   hk("Primary+P")),
    KeySpec("shortcuts",     "Shortcuts",     "shortcuts",     "blue",   hk("Primary+/")),

    KeySpec("snip_todo",     "TODO Tag",      "fn:TODO:",      "formula", txt("TODO: ")),
    KeySpec("snip_note",     "NOTE Tag",      "fn:NOTE:",      "formula", txt("NOTE: ")),
    KeySpec("snip_check",    "Checkmark",     "check_box",     "formula", txt("✓ ")),
    KeySpec("snip_arrow",    "Arrow",         "fn:→",          "formula", txt("→ ")),
    KeySpec("snip_emdash",   "Em Dash",       "fn:—",          "formula", txt("—")),
    KeySpec("snip_divider",  "Divider",       "fn:---",        "formula", txt("────────────────────────────────")),
    KeySpec("drive",         "Google Drive",  "drive",         "sheets",  web("https://drive.google.com")),
])

# =============================================================================
# 3. GOOGLE SLIDES
# =============================================================================
SLIDES_KEYS = _index([
    # Essentials
    KeySpec("new_deck",      "New Deck",      "new_deck",      "slides", web("https://slides.new")),
    KeySpec("slides_home",   "Slides Home",   "slides_home",   "slides", web("https://docs.google.com/presentation")),
    KeySpec("undo",          "Undo",          "undo",          "blue",   hk("Primary+Z")),
    KeySpec("redo",          "Redo",          "redo",          "blue",   hk("Primary+Y", mac="Cmd+Shift+Z")),
    KeySpec("new_slide",     "New Slide",     "new_slide",     "slides", hk("Primary+M")),
    KeySpec("dup_slide",     "Duplicate",     "dup_slide",     "slides", hk("Primary+D")),
    KeySpec("present_cur",   "Present",       "present",       "sheets", hk("Primary+Secondary+P")),
    KeySpec("present_start", "From Start",    "present_start", "sheets", hk("Primary+Secondary+Shift+P")),

    KeySpec("bold",          "Bold",          "bold",          "text",   hk("Primary+B")),
    KeySpec("italic",        "Italic",        "italic",        "text",   hk("Primary+I")),
    KeySpec("underline",     "Underline",     "underline",     "text",   hk("Primary+U")),
    KeySpec("strike",        "Strike",        "strike",        "text",   hk("Alt+Shift+5", mac="Cmd+Shift+X")),
    KeySpec("size_down",     "Size -",        "size_down",     "text",   hk("Primary+Shift+,")),
    KeySpec("size_up",       "Size +",        "size_up",       "text",   hk("Primary+Shift+.")),
    KeySpec("copy_fmt",      "Copy Format",   "copy_fmt",      "paste",  hk("Primary+Secondary+C")),
    KeySpec("paste_fmt",     "Paste Format",  "paste_fmt",     "paste",  hk("Primary+Secondary+V")),

    KeySpec("align_left",    "Align Left",    "align_left",    "text",   hk("Primary+Shift+L")),
    KeySpec("align_center",  "Center",        "align_center",  "text",   hk("Primary+Shift+E")),
    KeySpec("align_right",   "Align Right",   "align_right",   "text",   hk("Primary+Shift+R")),
    KeySpec("align_justify", "Justify",       "align_justify", "text",   hk("Primary+Shift+J")),
    KeySpec("bullets",       "Bullets",       "bullets",       "num",    hk("Primary+Shift+8")),
    KeySpec("numbered",      "Numbered",      "numbered",      "num",    hk("Primary+Shift+7")),
    KeySpec("clear_fmt",     "Clear Fmt",     "clear_fmt",     "danger", hk("Primary+\\")),
    KeySpec("insert_link",   "Insert Link",   "link",          "blue",   hk("Primary+K")),

    KeySpec("group",         "Group",         "group",         "border", hk("Primary+Secondary+G")),
    KeySpec("ungroup",       "Ungroup",       "ungroup",       "border", hk("Primary+Secondary+Shift+G")),
    KeySpec("bring_front",   "To Front",      "bring_front",   "indigo", hk("Primary+Shift+UP")),
    KeySpec("send_back",     "To Back",       "send_back",     "indigo", hk("Primary+Shift+DOWN")),
    KeySpec("comment",       "Comment",       "comment",       "collab", hk("Primary+Secondary+M")),
    KeySpec("speaker_notes", "Notes Panel",   "note",          "collab", hk("Primary+Secondary+Shift+S")),
    KeySpec("menu_search",   "Menu Search",   "menu_search",   "blue",   hk("Secondary+/")),

    # Arrange & Present
    KeySpec("bring_fwd",     "Bring Fwd",     "up_arrow",      "indigo", hk("Primary+UP")),
    KeySpec("send_bwd",      "Send Bwd",      "down_arrow",    "indigo", hk("Primary+DOWN")),
    KeySpec("paste_plain",   "Paste Plain",   "paste_plain",   "paste",  hk("Primary+Shift+V")),
    KeySpec("select_all",    "Select All",    "select_all",    "blue",   hk("Primary+A")),

    KeySpec("prev_slide",    "Prev Slide",    "prev_tab",      "slides", hk("PGUP")),
    KeySpec("next_slide",    "Next Slide",    "next_tab",      "slides", hk("PGDN")),
    KeySpec("first_slide",   "First Slide",   "top_sheet",     "slides", hk("HOME")),
    KeySpec("last_slide",    "Last Slide",    "end_data",      "slides", hk("END")),
    KeySpec("exit_show",     "Exit Show",     "exit_show",     "danger", hk("ESC")),
    KeySpec("find_replace",  "Find & Repl",   "find_replace",  "blue",   hk("Primary+H", mac="Cmd+Shift+H")),

    KeySpec("zoom_in",       "Zoom In",       "zoom_in",       "border", hk("Primary+=")),
    KeySpec("zoom_out",      "Zoom Out",      "zoom_out",      "border", hk("Primary+-")),
    KeySpec("zoom_100",      "Zoom 100%",     "zoom_100",      "border", hk("Primary+0")),
    KeySpec("outdent",       "Outdent",       "outdent",       "text",   hk("Primary+[")),
    KeySpec("indent",        "Indent",        "indent",        "text",   hk("Primary+]")),
    KeySpec("superscript",   "Superscript",   "superscript",   "num",    hk("Primary+.")),
    KeySpec("subscript",     "Subscript",     "subscript",     "num",    hk("Primary+,")),
    KeySpec("shortcuts",     "Shortcuts",     "shortcuts",     "blue",   hk("Primary+/")),

    KeySpec("copy",          "Copy",          "copy",          "paste",  hk("Primary+C")),
    KeySpec("cut",           "Cut",           "cut",           "danger", hk("Primary+X")),
    KeySpec("paste",         "Paste",         "paste",         "paste",  hk("Primary+V")),
    KeySpec("find",          "Find",          "find",          "blue",   hk("Primary+F")),
    KeySpec("comment_list",  "Comments",      "thread",        "collab", hk("Primary+Secondary+Shift+A")),
    KeySpec("print",         "Print",         "print",         "blue",   hk("Primary+P")),
    KeySpec("drive",         "Google Drive",  "drive",         "sheets", web("https://drive.google.com")),
])

# =============================================================================
# 4. GMAIL (requires Gmail Settings -> Keyboard shortcuts: ON)
# =============================================================================
GMAIL_KEYS = _index([
    # Inbox & Triage
    KeySpec("open_gmail",    "Open Gmail",    "gmail_home",    "gmail",  web("https://mail.google.com")),
    KeySpec("compose",       "Compose",       "compose",       "gmail",  hk("C")),
    KeySpec("send_mail",     "Send",          "send",          "sheets", hk("Primary+ENTER")),
    KeySpec("reply",         "Reply",         "reply",         "blue",   hk("R")),
    KeySpec("reply_all",     "Reply All",     "reply_all",     "blue",   hk("A")),
    KeySpec("forward",       "Forward",       "forward",       "blue",   hk("F")),
    KeySpec("search_mail",   "Search Mail",   "find",          "blue",   hk("/")),
    KeySpec("undo",          "Undo",          "undo",          "collab", hk("Z")),

    KeySpec("archive",       "Archive",       "archive",       "sheets", hk("E")),
    KeySpec("delete",        "Delete",        "trash",         "danger", hk("Shift+3")),
    KeySpec("snooze",        "Snooze",        "time",          "paste",  hk("B")),
    KeySpec("star",          "Star",          "star",          "paste",  hk("S")),
    KeySpec("mark_read",     "Mark Read",     "mark_read",     "text",   hk("Shift+I")),
    KeySpec("mark_unread",   "Mark Unread",   "mark_unread",   "text",   hk("Shift+U")),
    KeySpec("spam",          "Report Spam",   "spam",          "danger", hk("Shift+1")),
    KeySpec("mute",          "Mute",          "mute",          "indigo", hk("M")),

    KeySpec("prev_email",    "Prev Email",    "up_arrow",      "blue",   hk("K")),
    KeySpec("next_email",    "Next Email",    "down_arrow",    "blue",   hk("J")),
    KeySpec("open_thread",   "Open",          "badge:OPEN",    "blue",   hk("O")),
    KeySpec("back_list",     "Back to List",  "prev_tab",      "blue",   hk("U")),
    KeySpec("select_row",    "Select",        "check_box",     "collab", hk("X")),
    KeySpec("label_as",      "Label",         "label",         "num",    hk("L")),
    KeySpec("move_to",       "Move To",       "move_folder",   "num",    hk("V")),
    KeySpec("important_up",  "Important",     "badge:+IMP",    "paste",  hk("Shift+=")),

    KeySpec("add_cc",        "Add Cc",        "badge:CC",      "text",   hk("Primary+Shift+C")),
    KeySpec("add_bcc",       "Add Bcc",       "badge:BCC",     "text",   hk("Primary+Shift+B")),
    KeySpec("insert_link",   "Insert Link",   "link",          "blue",   hk("Primary+K")),
    KeySpec("bold",          "Bold",          "bold",          "text",   hk("Primary+B")),
    KeySpec("italic",        "Italic",        "italic",        "text",   hk("Primary+I")),
    KeySpec("bullets",       "Bullets",       "bullets",       "num",    hk("Primary+Shift+8")),
    KeySpec("shortcuts",     "Shortcuts",     "shortcuts",     "blue",   hk("Shift+/")),

    # Compose & Views
    KeySpec("view_inbox",    "Inbox",         "gmail_home",    "gmail",  web("https://mail.google.com/mail/u/0/#inbox")),
    KeySpec("view_starred",  "Starred",       "star",          "paste",  web("https://mail.google.com/mail/u/0/#starred")),
    KeySpec("view_snoozed",  "Snoozed",       "time",          "paste",  web("https://mail.google.com/mail/u/0/#snoozed")),
    KeySpec("view_sent",     "Sent",          "send",          "sheets", web("https://mail.google.com/mail/u/0/#sent")),
    KeySpec("view_drafts",   "Drafts",        "note",          "collab", web("https://mail.google.com/mail/u/0/#drafts")),
    KeySpec("view_all",      "All Mail",      "archive",       "blue",   web("https://mail.google.com/mail/u/0/#all")),
    KeySpec("calendar",      "Calendar",      "date",          "blue",   web("https://calendar.google.com")),
    KeySpec("drive",         "Google Drive",  "drive",         "sheets", web("https://drive.google.com")),

    KeySpec("underline",     "Underline",     "underline",     "text",   hk("Primary+U")),
    KeySpec("numbered",      "Numbered",      "numbered",      "num",    hk("Primary+Shift+7")),
    KeySpec("outdent",       "Outdent",       "outdent",       "text",   hk("Primary+[")),
    KeySpec("indent",        "Indent",        "indent",        "text",   hk("Primary+]")),
    KeySpec("quote",         "Quote",         "quote",         "indigo", hk("Primary+Shift+9")),
    KeySpec("clear_fmt",     "Clear Fmt",     "clear_fmt",     "danger", hk("Primary+\\")),
    KeySpec("paste_plain",   "Paste Plain",   "paste_plain",   "paste",  hk("Primary+Shift+V")),
    KeySpec("discard",       "Discard",       "trash",         "danger", hk("Primary+Shift+D")),

    KeySpec("newer_msg",     "Newer Msg",     "up_arrow",      "border", hk("P")),
    KeySpec("older_msg",     "Older Msg",     "down_arrow",    "border", hk("N")),
    KeySpec("expand_all",    "Expand All",    "badge:ALL+",    "border", hk(";")),
    KeySpec("collapse_all",  "Collapse",      "badge:ALL-",    "border", hk(",")),
    KeySpec("not_imp",       "Not Imp",       "badge:-IMP",    "danger", hk("-")),
    KeySpec("add_task",      "Add Task",      "checklist",     "sheets", hk("Shift+T")),
    KeySpec("pop_compose",   "New Tab Msg",   "new_tab",       "gmail",  hk("D")),
    KeySpec("find",          "Find",          "find",          "blue",   hk("Primary+F")),

    KeySpec("op_attach",     "Has Attach",    "fn:attach",     "formula", txt("has:attachment ")),
    KeySpec("op_unread",     "Is Unread",     "fn:unread",     "formula", txt("is:unread ")),
    KeySpec("op_from",       "From Filter",   "fn:from:",      "formula", txt("from:")),
    KeySpec("snip_thanks",   "Thanks,",       "fn:Thanks",     "formula", txt("Thanks,\n")),
    KeySpec("snip_sounds",   "Sounds Good",   "fn:Good!",      "formula", txt("Sounds good — thanks!")),
    KeySpec("print",         "Print",         "print",         "blue",   hk("Primary+P")),
])


def _resolve(catalog: Dict[str, KeySpec], layout_ids: List[object]) -> List[KeySpec]:
    out = []
    for item in layout_ids:
        if isinstance(item, KeySpec):
            out.append(item)
        else:
            out.append(catalog[item])
    return out


# =============================================================================
# APP DEFINITIONS (XL 8x4, MK.2 5x3, Mini 3x2)
# =============================================================================
APPS = {
    "sheets": {
        "name": "Google Sheets",
        "slug": "Google Sheets",
        "accent": "sheets",
        "keys": SHEETS_KEYS,
        "layouts": {
            "xl": [
                ("Essentials", _resolve(SHEETS_KEYS, [
                    "new_sheet", "sheets_home", "undo", "redo", "paste_val", "paste_fmt", "find_replace", "menu_search",
                    "bold", "italic", "underline", "strike", "currency", "percent", "decimal", "clear_fmt",
                    "align_left", "align_center", "align_right", "fill_down", "fill_right", "insert_date", "show_formulas", "insert_link",
                    "sel_row", "sel_col", "insert_rc", "delete_rc", "comment", "prev_tab", "next_tab", page_next("Tools →"),
                ])),
                ("Borders & Tools", _resolve(SHEETS_KEYS, [
                    "border_outer", "border_top", "border_bottom", "border_left", "border_right", "border_clear", "fmt_date", "fmt_time",
                    "hide_row", "hide_col", "insert_note", "comment_list", "filter_menu", "insert_time", "insert_dt", "fill_range",
                    "new_tab", "all_tabs", "prev_tab", "next_tab", "top_sheet", "end_data", "find", "shortcuts",
                    "fn_sum", "fn_avg", "fn_xlookup", "fn_if", "fn_countif", "fn_sumif", "print", page_prev("← Main"),
                ])),
            ],
            "mk2": [
                ("Essentials", _resolve(SHEETS_KEYS, [
                    "new_sheet", "undo", "redo", "paste_val", "paste_fmt",
                    "bold", "currency", "percent", "decimal", "clear_fmt",
                    "fill_down", "insert_rc", "delete_rc", "menu_search", page_next("Format →"),
                ])),
                ("Format & Borders", _resolve(SHEETS_KEYS, [
                    "italic", "underline", "strike", "align_left", "align_center",
                    "align_right", "border_outer", "border_bottom", "border_clear", "fmt_date",
                    "sel_row", "sel_col", "comment", page_prev("← Main"), page_next("Tools →"),
                ])),
                ("Tabs & Formulas", _resolve(SHEETS_KEYS, [
                    "prev_tab", "next_tab", "new_tab", "insert_date", "show_formulas",
                    "fn_sum", "fn_avg", "fn_xlookup", "fn_if", "fn_countif",
                    "find_replace", "filter_menu", "insert_link", page_prev("← Format"), page_next("Main →"),
                ])),
            ],
            "mini": [
                ("Core", _resolve(SHEETS_KEYS, [
                    "paste_val", "paste_fmt", "undo",
                    "fill_down", "menu_search", page_next("Format →"),
                ])),
                ("Format", _resolve(SHEETS_KEYS, [
                    "bold", "currency", "percent",
                    "border_outer", "clear_fmt", page_next("Rows →"),
                ])),
                ("Rows & Tabs", _resolve(SHEETS_KEYS, [
                    "insert_rc", "delete_rc", "sel_row",
                    "prev_tab", "next_tab", page_next("Tools →"),
                ])),
                ("Tools", _resolve(SHEETS_KEYS, [
                    "new_sheet", "insert_date", "show_formulas",
                    "comment", "find_replace", page_next("Core →"),
                ])),
            ],
        },
    },
    "docs": {
        "name": "Google Docs",
        "slug": "Google Docs",
        "accent": "docs",
        "keys": DOCS_KEYS,
        "layouts": {
            "xl": [
                ("Essentials", _resolve(DOCS_KEYS, [
                    "new_doc", "docs_home", "undo", "redo", "paste_plain", "copy_fmt", "paste_fmt", "menu_search",
                    "bold", "italic", "underline", "strike", "align_left", "align_center", "align_right", "align_justify",
                    "normal_txt", "h1", "h2", "h3", "bullets", "numbered", "checklist", "clear_fmt",
                    "insert_link", "comment", "find_replace", "word_count", "size_down", "size_up", "page_break", page_next("Tools →"),
                ])),
                ("Structure & Tools", _resolve(DOCS_KEYS, [
                    "h4", "h5", "h6", "outdent", "indent", "superscript", "subscript", "footnote",
                    "find", "next_match", "prev_match", "comment_list", "voice_type", "select_all", "copy", "cut",
                    "doc_top", "doc_end", "paste", "zoom_in", "zoom_out", "zoom_100", "print", "shortcuts",
                    "snip_todo", "snip_note", "snip_check", "snip_arrow", "snip_emdash", "snip_divider", "drive", page_prev("← Main"),
                ])),
            ],
            "mk2": [
                ("Essentials", _resolve(DOCS_KEYS, [
                    "new_doc", "undo", "redo", "paste_plain", "menu_search",
                    "bold", "italic", "underline", "copy_fmt", "paste_fmt",
                    "bullets", "numbered", "checklist", "clear_fmt", page_next("Headings →"),
                ])),
                ("Headings & Align", _resolve(DOCS_KEYS, [
                    "normal_txt", "h1", "h2", "h3", "page_break",
                    "align_left", "align_center", "align_right", "align_justify", "strike",
                    "size_down", "size_up", "insert_link", page_prev("← Main"), page_next("Tools →"),
                ])),
                ("Tools & Review", _resolve(DOCS_KEYS, [
                    "comment", "comment_list", "find_replace", "word_count", "voice_type",
                    "outdent", "indent", "superscript", "subscript", "footnote",
                    "doc_top", "doc_end", "print", page_prev("← Styles"), page_next("Main →"),
                ])),
            ],
            "mini": [
                ("Core", _resolve(DOCS_KEYS, [
                    "paste_plain", "undo", "redo",
                    "bold", "menu_search", page_next("Styles →"),
                ])),
                ("Styles", _resolve(DOCS_KEYS, [
                    "h1", "h2", "normal_txt",
                    "bullets", "checklist", page_next("Format →"),
                ])),
                ("Format", _resolve(DOCS_KEYS, [
                    "copy_fmt", "paste_fmt", "clear_fmt",
                    "align_left", "align_center", page_next("Tools →"),
                ])),
                ("Tools", _resolve(DOCS_KEYS, [
                    "new_doc", "comment", "insert_link",
                    "find_replace", "word_count", page_next("Core →"),
                ])),
            ],
        },
    },
    "slides": {
        "name": "Google Slides",
        "slug": "Google Slides",
        "accent": "slides",
        "keys": SLIDES_KEYS,
        "layouts": {
            "xl": [
                ("Essentials", _resolve(SLIDES_KEYS, [
                    "new_deck", "slides_home", "undo", "redo", "new_slide", "dup_slide", "present_cur", "present_start",
                    "bold", "italic", "underline", "strike", "size_down", "size_up", "copy_fmt", "paste_fmt",
                    "align_left", "align_center", "align_right", "align_justify", "bullets", "numbered", "clear_fmt", "insert_link",
                    "group", "ungroup", "bring_front", "send_back", "comment", "speaker_notes", "menu_search", page_next("Arrange →"),
                ])),
                ("Arrange & Present", _resolve(SLIDES_KEYS, [
                    "bring_fwd", "send_bwd", "bring_front", "send_back", "group", "ungroup", "paste_plain", "select_all",
                    "prev_slide", "next_slide", "first_slide", "last_slide", "present_cur", "present_start", "exit_show", "find_replace",
                    "zoom_in", "zoom_out", "zoom_100", "outdent", "indent", "superscript", "subscript", "shortcuts",
                    "copy", "cut", "paste", "find", "comment_list", "print", "drive", page_prev("← Main"),
                ])),
            ],
            "mk2": [
                ("Essentials", _resolve(SLIDES_KEYS, [
                    "new_deck", "new_slide", "dup_slide", "present_cur", "present_start",
                    "undo", "redo", "bold", "size_down", "size_up",
                    "copy_fmt", "paste_fmt", "clear_fmt", "menu_search", page_next("Arrange →"),
                ])),
                ("Arrange & Align", _resolve(SLIDES_KEYS, [
                    "group", "ungroup", "bring_front", "send_back", "bring_fwd",
                    "send_bwd", "align_left", "align_center", "align_right", "bullets",
                    "numbered", "insert_link", "comment", page_prev("← Main"), page_next("Present →"),
                ])),
                ("Present & Zoom", _resolve(SLIDES_KEYS, [
                    "prev_slide", "next_slide", "first_slide", "last_slide", "exit_show",
                    "speaker_notes", "zoom_in", "zoom_out", "zoom_100", "paste_plain",
                    "find_replace", "print", "shortcuts", page_prev("← Arrange"), page_next("Main →"),
                ])),
            ],
            "mini": [
                ("Slides", _resolve(SLIDES_KEYS, [
                    "new_slide", "dup_slide", "undo",
                    "present_cur", "present_start", page_next("Arrange →"),
                ])),
                ("Arrange", _resolve(SLIDES_KEYS, [
                    "group", "ungroup", "bring_front",
                    "send_back", "copy_fmt", page_next("Text →"),
                ])),
                ("Text", _resolve(SLIDES_KEYS, [
                    "bold", "size_up", "size_down",
                    "align_center", "clear_fmt", page_next("Present →"),
                ])),
                ("Present", _resolve(SLIDES_KEYS, [
                    "prev_slide", "next_slide", "exit_show",
                    "speaker_notes", "menu_search", page_next("Slides →"),
                ])),
            ],
        },
    },
    "gmail": {
        "name": "Gmail",
        "slug": "Gmail",
        "accent": "gmail",
        "keys": GMAIL_KEYS,
        "layouts": {
            "xl": [
                ("Inbox & Triage", _resolve(GMAIL_KEYS, [
                    "open_gmail", "compose", "send_mail", "reply", "reply_all", "forward", "search_mail", "undo",
                    "archive", "delete", "snooze", "star", "mark_read", "mark_unread", "spam", "mute",
                    "prev_email", "next_email", "open_thread", "back_list", "select_row", "label_as", "move_to", "important_up",
                    "add_cc", "add_bcc", "insert_link", "bold", "italic", "bullets", "shortcuts", page_next("Views →"),
                ])),
                ("Compose & Views", _resolve(GMAIL_KEYS, [
                    "view_inbox", "view_starred", "view_snoozed", "view_sent", "view_drafts", "view_all", "calendar", "drive",
                    "underline", "numbered", "outdent", "indent", "quote", "clear_fmt", "paste_plain", "discard",
                    "newer_msg", "older_msg", "expand_all", "collapse_all", "not_imp", "add_task", "pop_compose", "find",
                    "op_attach", "op_unread", "op_from", "snip_thanks", "snip_sounds", "print", "shortcuts", page_prev("← Inbox"),
                ])),
            ],
            "mk2": [
                ("Triage", _resolve(GMAIL_KEYS, [
                    "compose", "send_mail", "reply", "reply_all", "forward",
                    "archive", "delete", "snooze", "star", "undo",
                    "mark_read", "mark_unread", "search_mail", "back_list", page_next("Organize →"),
                ])),
                ("Organize", _resolve(GMAIL_KEYS, [
                    "prev_email", "next_email", "open_thread", "select_row", "mute",
                    "label_as", "move_to", "spam", "important_up", "add_task",
                    "add_cc", "add_bcc", "insert_link", page_prev("← Triage"), page_next("Views →"),
                ])),
                ("Views & Compose", _resolve(GMAIL_KEYS, [
                    "view_inbox", "view_starred", "view_snoozed", "view_sent", "view_drafts",
                    "bold", "italic", "bullets", "paste_plain", "clear_fmt",
                    "op_attach", "op_unread", "shortcuts", page_prev("← Organize"), page_next("Triage →"),
                ])),
            ],
            "mini": [
                ("Core", _resolve(GMAIL_KEYS, [
                    "compose", "reply", "reply_all",
                    "archive", "delete", page_next("Triage →"),
                ])),
                ("Triage", _resolve(GMAIL_KEYS, [
                    "star", "snooze", "mark_read",
                    "mark_unread", "undo", page_next("Nav →"),
                ])),
                ("Navigate", _resolve(GMAIL_KEYS, [
                    "prev_email", "next_email", "open_thread",
                    "back_list", "search_mail", page_next("Send →"),
                ])),
                ("Send & Views", _resolve(GMAIL_KEYS, [
                    "send_mail", "forward", "label_as",
                    "view_inbox", "view_sent", page_next("Core →"),
                ])),
            ],
        },
    },
}
