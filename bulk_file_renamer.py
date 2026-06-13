"""
Bulk File Renamer - A Python application to rename multiple files
using customizable naming rules with a Tkinter GUI.
"""

import os
import re
import shutil
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from pathlib import Path
from datetime import datetime


# ─────────────────────────────────────────────
#  RENAMING ENGINE
# ─────────────────────────────────────────────

def apply_rules(filename: str, rules: dict, index: int) -> str:
    """Apply all enabled renaming rules to a single filename (stem only)."""
    stem = Path(filename).stem
    ext  = Path(filename).suffix

    # 1. Replace text
    if rules.get("replace_enabled") and rules["replace_from"]:
        stem = stem.replace(rules["replace_from"], rules["replace_to"])

    # 2. Prefix
    if rules.get("prefix"):
        stem = rules["prefix"] + stem

    # 3. Suffix
    if rules.get("suffix"):
        stem = stem + rules["suffix"]

    # 4. Case conversion
    case = rules.get("case", "none")
    if case == "upper":
        stem = stem.upper()
    elif case == "lower":
        stem = stem.lower()
    elif case == "title":
        stem = stem.title()

    # 5. Sequential numbering
    if rules.get("numbering_enabled"):
        pad   = int(rules.get("num_padding", 2))
        start = int(rules.get("num_start", 1))
        sep   = rules.get("num_separator", "_")
        num   = str(start + index).zfill(pad)
        pos   = rules.get("num_position", "suffix")
        if pos == "prefix":
            stem = num + sep + stem
        else:
            stem = stem + sep + num

    return stem + ext


def collect_files(folder: str, ext_filter: str = "") -> list[Path]:
    """Return sorted list of files in folder, optionally filtered by extension."""
    p = Path(folder)
    files = sorted([f for f in p.iterdir() if f.is_file()])
    if ext_filter.strip():
        exts = {e.strip().lower() if e.startswith(".") else "." + e.strip().lower()
                for e in ext_filter.split(",")}
        files = [f for f in files if f.suffix.lower() in exts]
    return files


def safe_name(target_dir: Path, name: str, used: set) -> str:
    """Resolve duplicate filenames by appending (2), (3), etc."""
    if name not in used and not (target_dir / name).exists():
        used.add(name)
        return name
    stem, ext = Path(name).stem, Path(name).suffix
    counter = 2
    while True:
        candidate = f"{stem} ({counter}){ext}"
        if candidate not in used and not (target_dir / candidate).exists():
            used.add(candidate)
            return candidate
        counter += 1


def build_preview(folder: str, rules: dict, ext_filter: str = "") -> list[tuple]:
    """
    Return list of (old_name, new_name, status) tuples.
    status: 'rename' | 'skip' | 'conflict'
    """
    files = collect_files(folder, ext_filter)
    used  = set()
    rows  = []
    for i, f in enumerate(files):
        new_name = apply_rules(f.name, rules, i)
        new_name = safe_name(Path(folder), new_name, used)
        if new_name == f.name:
            status = "skip"
        else:
            status = "rename"
        rows.append((f.name, new_name, status))
    return rows


def execute_rename(folder: str, preview: list[tuple]) -> tuple[int, int, list]:
    """
    Perform renames from preview list.
    Returns (success_count, skip_count, errors).
    """
    p = Path(folder)
    success, skipped, errors = 0, 0, []
    # Two-pass with temp names to avoid chain collisions
    temp_map = {}
    for old, new, status in preview:
        if status == "skip":
            skipped += 1
            continue
        try:
            tmp = p / (old + ".__tmp__")
            (p / old).rename(tmp)
            temp_map[str(tmp)] = p / new
        except Exception as e:
            errors.append(f"{old}: {e}")

    for tmp_str, final_path in temp_map.items():
        try:
            Path(tmp_str).rename(final_path)
            success += 1
        except Exception as e:
            errors.append(f"{tmp_str} → {final_path.name}: {e}")

    return success, skipped, errors


# ─────────────────────────────────────────────
#  GUI
# ─────────────────────────────────────────────

DARK_BG    = "#1a1a2e"
PANEL_BG   = "#16213e"
CARD_BG    = "#0f3460"
ACCENT     = "#e94560"
ACCENT2    = "#533483"
FG         = "#e0e0e0"
FG_DIM     = "#8888aa"
GREEN      = "#00d4aa"
YELLOW     = "#ffd166"
FONT_MAIN  = ("Segoe UI", 10)
FONT_BOLD  = ("Segoe UI", 10, "bold")
FONT_TITLE = ("Segoe UI", 14, "bold")
FONT_SMALL = ("Segoe UI", 9)


class BulkRenamerApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Bulk File Renamer")
        self.geometry("1100x740")
        self.minsize(900, 600)
        self.configure(bg=DARK_BG)
        self._preview_data = []
        self._build_ui()
        self._apply_theme()

    # ── UI construction ──────────────────────

    def _build_ui(self):
        # Header bar
        hdr = tk.Frame(self, bg=PANEL_BG, height=56)
        hdr.pack(fill="x", side="top")
        tk.Label(hdr, text="⟳  Bulk File Renamer", font=("Segoe UI", 15, "bold"),
                 bg=PANEL_BG, fg=ACCENT).pack(side="left", padx=20, pady=12)
        tk.Label(hdr, text="Rename thousands of files in seconds",
                 font=FONT_SMALL, bg=PANEL_BG, fg=FG_DIM).pack(side="left", padx=4)

        # Main two-column layout
        body = tk.Frame(self, bg=DARK_BG)
        body.pack(fill="both", expand=True, padx=12, pady=8)
        body.columnconfigure(0, weight=0, minsize=320)
        body.columnconfigure(1, weight=1)
        body.rowconfigure(0, weight=1)

        left = tk.Frame(body, bg=DARK_BG)
        left.grid(row=0, column=0, sticky="nsew", padx=(0, 8))

        right = tk.Frame(body, bg=DARK_BG)
        right.grid(row=0, column=1, sticky="nsew")

        self._build_left(left)
        self._build_right(right)

        # Status bar
        self.status_var = tk.StringVar(value="Select a folder to begin.")
        sb = tk.Frame(self, bg=PANEL_BG, height=28)
        sb.pack(fill="x", side="bottom")
        tk.Label(sb, textvariable=self.status_var, font=FONT_SMALL,
                 bg=PANEL_BG, fg=FG_DIM, anchor="w").pack(side="left", padx=12)

    def _build_left(self, parent):
        parent.columnconfigure(0, weight=1)

        # ── Folder selection ──
        self._card(parent, "📁  Folder", 0)
        folder_f = tk.Frame(parent, bg=CARD_BG)
        folder_f.grid(row=1, column=0, sticky="ew", padx=2, pady=(0, 8))
        folder_f.columnconfigure(0, weight=1)

        self.folder_var = tk.StringVar()
        tk.Entry(folder_f, textvariable=self.folder_var, font=FONT_SMALL,
                 bg="#0a2040", fg=FG, insertbackground=FG,
                 relief="flat", bd=6).grid(row=0, column=0, sticky="ew", padx=(8, 4), pady=8)
        tk.Button(folder_f, text="Browse", font=FONT_SMALL, bg=ACCENT2, fg=FG,
                  relief="flat", cursor="hand2", padx=10,
                  command=self._browse_folder).grid(row=0, column=1, padx=(0, 8), pady=8)

        # ── Extension filter ──
        self._card(parent, "🔍  Filter by Extension", 2)
        ef = tk.Frame(parent, bg=CARD_BG)
        ef.grid(row=3, column=0, sticky="ew", padx=2, pady=(0, 8))
        ef.columnconfigure(1, weight=1)
        tk.Label(ef, text="Extensions:", font=FONT_SMALL, bg=CARD_BG, fg=FG_DIM
                 ).grid(row=0, column=0, padx=8, pady=6)
        self.ext_var = tk.StringVar(value=".txt, .jpg, .png")
        tk.Entry(ef, textvariable=self.ext_var, font=FONT_SMALL,
                 bg="#0a2040", fg=FG, insertbackground=FG,
                 relief="flat", bd=6).grid(row=0, column=1, sticky="ew", padx=(0, 8), pady=6)
        tk.Label(ef, text="Leave blank for all files", font=("Segoe UI", 8),
                 bg=CARD_BG, fg=FG_DIM).grid(row=1, column=0, columnspan=2,
                 sticky="w", padx=8, pady=(0, 6))

        # ── Renaming rules ──
        self._card(parent, "✏️  Renaming Rules", 4)
        rules_f = tk.Frame(parent, bg=CARD_BG)
        rules_f.grid(row=5, column=0, sticky="ew", padx=2, pady=(0, 8))
        rules_f.columnconfigure(1, weight=1)

        row = 0

        # Prefix / Suffix
        tk.Label(rules_f, text="Prefix:", font=FONT_SMALL, bg=CARD_BG, fg=FG_DIM
                 ).grid(row=row, column=0, sticky="w", padx=8, pady=4)
        self.prefix_var = tk.StringVar()
        tk.Entry(rules_f, textvariable=self.prefix_var, font=FONT_SMALL,
                 bg="#0a2040", fg=FG, insertbackground=FG,
                 relief="flat", bd=6).grid(row=row, column=1, sticky="ew", padx=(0, 8), pady=4)
        row += 1

        tk.Label(rules_f, text="Suffix:", font=FONT_SMALL, bg=CARD_BG, fg=FG_DIM
                 ).grid(row=row, column=0, sticky="w", padx=8, pady=4)
        self.suffix_var = tk.StringVar()
        tk.Entry(rules_f, textvariable=self.suffix_var, font=FONT_SMALL,
                 bg="#0a2040", fg=FG, insertbackground=FG,
                 relief="flat", bd=6).grid(row=row, column=1, sticky="ew", padx=(0, 8), pady=4)
        row += 1

        # Replace
        self.replace_en = tk.BooleanVar(value=False)
        cb = tk.Checkbutton(rules_f, text="Find & Replace", variable=self.replace_en,
                            font=FONT_SMALL, bg=CARD_BG, fg=FG, selectcolor=DARK_BG,
                            activebackground=CARD_BG, activeforeground=ACCENT,
                            relief="flat", cursor="hand2")
        cb.grid(row=row, column=0, columnspan=2, sticky="w", padx=6, pady=(6, 0))
        row += 1

        tk.Label(rules_f, text="Find:", font=FONT_SMALL, bg=CARD_BG, fg=FG_DIM
                 ).grid(row=row, column=0, sticky="w", padx=8, pady=2)
        self.replace_from = tk.StringVar()
        tk.Entry(rules_f, textvariable=self.replace_from, font=FONT_SMALL,
                 bg="#0a2040", fg=FG, insertbackground=FG,
                 relief="flat", bd=6).grid(row=row, column=1, sticky="ew", padx=(0, 8), pady=2)
        row += 1

        tk.Label(rules_f, text="Replace:", font=FONT_SMALL, bg=CARD_BG, fg=FG_DIM
                 ).grid(row=row, column=0, sticky="w", padx=8, pady=(2, 6))
        self.replace_to = tk.StringVar()
        tk.Entry(rules_f, textvariable=self.replace_to, font=FONT_SMALL,
                 bg="#0a2040", fg=FG, insertbackground=FG,
                 relief="flat", bd=6).grid(row=row, column=1, sticky="ew", padx=(0, 8), pady=(2, 6))
        row += 1

        # Case
        tk.Label(rules_f, text="Case:", font=FONT_SMALL, bg=CARD_BG, fg=FG_DIM
                 ).grid(row=row, column=0, sticky="w", padx=8, pady=4)
        self.case_var = tk.StringVar(value="none")
        case_frame = tk.Frame(rules_f, bg=CARD_BG)
        case_frame.grid(row=row, column=1, sticky="w", padx=(0, 8), pady=4)
        for val, label in [("none", "None"), ("lower", "lower"), ("upper", "UPPER"), ("title", "Title")]:
            tk.Radiobutton(case_frame, text=label, variable=self.case_var, value=val,
                           font=FONT_SMALL, bg=CARD_BG, fg=FG, selectcolor=DARK_BG,
                           activebackground=CARD_BG, activeforeground=ACCENT,
                           relief="flat").pack(side="left", padx=4)
        row += 1

        # Numbering
        self.num_en = tk.BooleanVar(value=False)
        tk.Checkbutton(rules_f, text="Add Numbering", variable=self.num_en,
                       font=FONT_SMALL, bg=CARD_BG, fg=FG, selectcolor=DARK_BG,
                       activebackground=CARD_BG, activeforeground=ACCENT,
                       relief="flat", cursor="hand2"
                       ).grid(row=row, column=0, columnspan=2, sticky="w", padx=6, pady=(6, 0))
        row += 1

        num_sub = tk.Frame(rules_f, bg=CARD_BG)
        num_sub.grid(row=row, column=0, columnspan=2, sticky="ew", padx=8, pady=(2, 6))
        for lbl, var_name, default in [
            ("Start:", "num_start", "1"),
            ("Pad:", "num_pad", "2"),
            ("Sep:", "num_sep", "_"),
        ]:
            tk.Label(num_sub, text=lbl, font=("Segoe UI", 8), bg=CARD_BG, fg=FG_DIM
                     ).pack(side="left")
            var = tk.StringVar(value=default)
            setattr(self, var_name, var)
            tk.Entry(num_sub, textvariable=var, font=FONT_SMALL,
                     bg="#0a2040", fg=FG, insertbackground=FG,
                     relief="flat", bd=4, width=4).pack(side="left", padx=(2, 10))

        self.num_pos = tk.StringVar(value="suffix")
        for val, label in [("prefix", "Prefix"), ("suffix", "Suffix")]:
            tk.Radiobutton(num_sub, text=label, variable=self.num_pos, value=val,
                           font=("Segoe UI", 8), bg=CARD_BG, fg=FG, selectcolor=DARK_BG,
                           activebackground=CARD_BG, activeforeground=ACCENT,
                           relief="flat").pack(side="left", padx=2)

        # ── Action buttons ──
        btn_f = tk.Frame(parent, bg=DARK_BG)
        btn_f.grid(row=6, column=0, sticky="ew", pady=4)
        btn_f.columnconfigure(0, weight=1)
        btn_f.columnconfigure(1, weight=1)

        tk.Button(btn_f, text="🔎  Preview Changes", font=FONT_BOLD,
                  bg=ACCENT2, fg=FG, relief="flat", cursor="hand2",
                  padx=12, pady=8, command=self._preview
                  ).grid(row=0, column=0, sticky="ew", padx=(0, 4))

        tk.Button(btn_f, text="✅  Apply Rename", font=FONT_BOLD,
                  bg=ACCENT, fg="white", relief="flat", cursor="hand2",
                  padx=12, pady=8, command=self._apply
                  ).grid(row=0, column=1, sticky="ew", padx=(4, 0))

    def _build_right(self, parent):
        parent.rowconfigure(1, weight=1)
        parent.columnconfigure(0, weight=1)

        # Stats row
        stats_f = tk.Frame(parent, bg=DARK_BG)
        stats_f.grid(row=0, column=0, sticky="ew", pady=(0, 8))
        for i in range(3):
            stats_f.columnconfigure(i, weight=1)

        self.stat_total = self._stat_card(stats_f, "Total Files", "—", 0)
        self.stat_rename = self._stat_card(stats_f, "To Rename", "—", 1)
        self.stat_skip = self._stat_card(stats_f, "Unchanged", "—", 2)

        # Preview table
        self._card(parent, "📋  Preview", 1)

        tree_f = tk.Frame(parent, bg=DARK_BG)
        tree_f.grid(row=2, column=0, sticky="nsew")
        tree_f.rowconfigure(0, weight=1)
        tree_f.columnconfigure(0, weight=1)
        parent.rowconfigure(2, weight=1)

        style = ttk.Style()
        style.theme_use("clam")
        style.configure("Dark.Treeview",
                        background=PANEL_BG, fieldbackground=PANEL_BG,
                        foreground=FG, rowheight=24, font=FONT_SMALL)
        style.configure("Dark.Treeview.Heading",
                        background=CARD_BG, foreground=FG, font=FONT_BOLD)
        style.map("Dark.Treeview", background=[("selected", ACCENT2)])

        self.tree = ttk.Treeview(tree_f, columns=("old", "new", "status"),
                                 show="headings", style="Dark.Treeview")
        self.tree.heading("old",    text="Original Name")
        self.tree.heading("new",    text="New Name")
        self.tree.heading("status", text="Status")
        self.tree.column("old",    width=300, stretch=True)
        self.tree.column("new",    width=300, stretch=True)
        self.tree.column("status", width=80,  anchor="center")
        self.tree.grid(row=0, column=0, sticky="nsew")

        self.tree.tag_configure("rename", foreground=GREEN)
        self.tree.tag_configure("skip",   foreground=FG_DIM)

        vsb = ttk.Scrollbar(tree_f, orient="vertical", command=self.tree.yview)
        vsb.grid(row=0, column=1, sticky="ns")
        self.tree.configure(yscrollcommand=vsb.set)

    # ── Helpers ──────────────────────────────

    def _card(self, parent, title: str, row: int):
        f = tk.Frame(parent, bg=DARK_BG)
        f.grid(row=row, column=0, sticky="ew", pady=(4, 0))
        tk.Label(f, text=title, font=FONT_BOLD, bg=DARK_BG, fg=ACCENT
                 ).pack(side="left", padx=2, pady=4)

    def _stat_card(self, parent, label: str, value: str, col: int) -> tk.StringVar:
        var = tk.StringVar(value=value)
        f = tk.Frame(parent, bg=CARD_BG, padx=12, pady=10)
        f.grid(row=0, column=col, sticky="ew", padx=(0 if col else 0, 6 if col < 2 else 0))
        tk.Label(f, text=label, font=FONT_SMALL, bg=CARD_BG, fg=FG_DIM).pack(anchor="w")
        tk.Label(f, textvariable=var, font=("Segoe UI", 20, "bold"),
                 bg=CARD_BG, fg=FG).pack(anchor="w")
        return var

    def _apply_theme(self):
        self.option_add("*TCombobox*Listbox.background", PANEL_BG)
        self.option_add("*TCombobox*Listbox.foreground", FG)

    def _get_rules(self) -> dict:
        return {
            "prefix":          self.prefix_var.get(),
            "suffix":          self.suffix_var.get(),
            "replace_enabled": self.replace_en.get(),
            "replace_from":    self.replace_from.get(),
            "replace_to":      self.replace_to.get(),
            "case":            self.case_var.get(),
            "numbering_enabled": self.num_en.get(),
            "num_start":       self.num_start.get() or "1",
            "num_padding":     self.num_pad.get() or "2",
            "num_separator":   self.num_sep.get() or "_",
            "num_position":    self.num_pos.get(),
        }

    def _browse_folder(self):
        folder = filedialog.askdirectory(title="Select folder")
        if folder:
            self.folder_var.set(folder)
            self.status_var.set(f"Folder selected: {folder}")

    def _preview(self):
        folder = self.folder_var.get().strip()
        if not folder or not os.path.isdir(folder):
            messagebox.showerror("Invalid Folder", "Please select a valid folder.")
            return

        ext_filter = self.ext_var.get().strip()
        rules = self._get_rules()

        try:
            data = build_preview(folder, rules, ext_filter)
        except Exception as e:
            messagebox.showerror("Error", str(e))
            return

        self._preview_data = data
        self.tree.delete(*self.tree.get_children())

        rename_count = skip_count = 0
        for old, new, status in data:
            tag = status
            label = "rename ✓" if status == "rename" else "—"
            self.tree.insert("", "end", values=(old, new, label), tags=(tag,))
            if status == "rename":
                rename_count += 1
            else:
                skip_count += 1

        total = len(data)
        self.stat_total.set(str(total))
        self.stat_rename.set(str(rename_count))
        self.stat_skip.set(str(skip_count))
        self.status_var.set(
            f"Preview ready — {rename_count} file(s) will be renamed, {skip_count} unchanged."
        )

    def _apply(self):
        if not self._preview_data:
            messagebox.showinfo("No Preview", "Run Preview first to see changes.")
            return

        folder = self.folder_var.get().strip()
        to_rename = [r for r in self._preview_data if r[2] == "rename"]
        if not to_rename:
            messagebox.showinfo("Nothing to Rename", "All files are already unchanged.")
            return

        confirm = messagebox.askyesno(
            "Confirm Rename",
            f"Rename {len(to_rename)} file(s) in:\n{folder}\n\nThis cannot be undone automatically. Continue?"
        )
        if not confirm:
            return

        success, skipped, errors = execute_rename(folder, self._preview_data)

        summary = f"✅ Renamed: {success}   ⏭ Skipped: {skipped}"
        if errors:
            summary += f"   ❌ Errors: {len(errors)}"
            messagebox.showerror("Rename Complete (with errors)",
                                 summary + "\n\nErrors:\n" + "\n".join(errors[:10]))
        else:
            messagebox.showinfo("Rename Complete", summary)

        self.status_var.set(summary)
        self._preview_data = []
        self.tree.delete(*self.tree.get_children())
        self.stat_total.set("—")
        self.stat_rename.set("—")
        self.stat_skip.set("—")


# ─────────────────────────────────────────────
#  ENTRY POINT
# ─────────────────────────────────────────────

if __name__ == "__main__":
    app = BulkRenamerApp()
    app.mainloop()
