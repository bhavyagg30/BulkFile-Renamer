#  Bulk File Renamer

![Python](https://img.shields.io/badge/Python-3.10+-3572A5?style=flat-square) ![GUI](https://img.shields.io/badge/GUI-tkinter-ff9800?style=flat-square&labelColor=000) ![License](https://img.shields.io/badge/License-MIT-2ea043?style=flat-square) ![Platform](https://img.shields.io/badge/Platform-Windows%20%7C%20macOS%20%7C%20Linux-1f6feb?style=flat-square)

A lightweight Python desktop app to **rename hundreds of files at once** using customizable rules  with a live preview before any changes are made.

---

##  Features

- Add custom **prefix** or **suffix** to filenames
- **Sequential numbering** with configurable start, padding & separator
- **Find & Replace** text within filenames
- Convert filenames to `UPPER`, `lower`, or `Title` case
- **Live preview** of all changes before applying
- **Duplicate-safe**  auto-resolves conflicts with `(2)`, `(3)` suffixes
- Filter files by **extension** (e.g. `.jpg, .png`)
- Rename **summary** with per-file error reporting


## Tech Stack

| Module | Purpose |
|---|---|
| `tkinter` | Desktop GUI |
| `pathlib` | Cross-platform path handling |
| `os` | File system operations |

---

##  How It Works

1. Select a folder → configure rules → hit **Preview**
2. Review the before/after table with rename status
3. Hit **Apply** to execute — uses two-pass renaming to prevent conflicts

---

##  Roadmap

- [ ] Drag-and-drop folder selection
- [ ] Undo last rename operation
- [ ] Rename by file date / metadata
- [ ] Dark / light mode toggle
