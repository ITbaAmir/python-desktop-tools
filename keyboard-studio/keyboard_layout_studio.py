# ============================================================
# Windows Keyboard Layout Studio
# ============================================================
#
# Create a real Windows keyboard layout.
#
# Example:
#   H       -> ه
#   Shift+H -> ح
#
# The layout is exported as a .KLC source file. Microsoft
# Keyboard Layout Creator (MSKLC) can build that .KLC file
# into a Windows keyboard layout package.
#
# No external Python packages are required.
# Windows only.
#
# ============================================================

import json
import os
import re
import subprocess
import sys
from pathlib import Path
import tkinter as tk
from tkinter import filedialog, messagebox, ttk


if sys.platform != "win32":
    raise SystemExit("Windows Keyboard Layout Studio supports Windows only.")


APP_DIR = Path(__file__).resolve().parent
DEFAULT_FILE = APP_DIR / "keyboard_layout.json"


# ------------------------------------------------------------
# Keyboard definition
# ------------------------------------------------------------
# These are the common physical keys on a German ISO keyboard.
# The scan codes describe the physical key positions.
#
# KLC uses scan codes + virtual-key names. The physical key
# stays in the same place while the selected Windows layout
# changes what that key produces.
# ------------------------------------------------------------

KEYS = [
    # scan, vk, label, width
    ("29", "OEM_3", "^", 1.0),
    ("02", "1", "1", 1.0),
    ("03", "2", "2", 1.0),
    ("04", "3", "3", 1.0),
    ("05", "4", "4", 1.0),
    ("06", "5", "5", 1.0),
    ("07", "6", "6", 1.0),
    ("08", "7", "7", 1.0),
    ("09", "8", "8", 1.0),
    ("0A", "9", "9", 1.0),
    ("0B", "0", "0", 1.0),
    ("0C", "OEM_MINUS", "ß", 1.0),
    ("0D", "OEM_PLUS", "´", 1.0),
    ("0E", "BACK", "Backspace", 2.0),

    ("0F", "TAB", "Tab", 1.5),
    ("10", "Q", "Q", 1.0),
    ("11", "W", "W", 1.0),
    ("12", "E", "E", 1.0),
    ("13", "R", "R", 1.0),
    ("14", "T", "T", 1.0),
    ("15", "Z", "Z", 1.0),
    ("16", "U", "U", 1.0),
    ("17", "I", "I", 1.0),
    ("18", "O", "O", 1.0),
    ("19", "P", "P", 1.0),
    ("1A", "OEM_4", "Ü", 1.0),
    ("1B", "OEM_6", "+", 1.0),
    ("1C", "ENTER", "Enter", 2.0),

    ("3A", "CAPITAL", "Caps", 1.8),
    ("1E", "A", "A", 1.0),
    ("1F", "S", "S", 1.0),
    ("20", "D", "D", 1.0),
    ("21", "F", "F", 1.0),
    ("22", "G", "G", 1.0),
    ("23", "H", "H", 1.0),
    ("24", "J", "J", 1.0),
    ("25", "K", "K", 1.0),
    ("26", "L", "L", 1.0),
    ("27", "OEM_1", "Ö", 1.0),
    ("28", "OEM_7", "Ä", 1.0),
    ("2B", "OEM_5", "#", 1.0),

    ("2A", "LSHIFT", "Shift", 2.3),
    ("2C", "Y", "Y", 1.0),
    ("2D", "X", "X", 1.0),
    ("2E", "C", "C", 1.0),
    ("2F", "V", "V", 1.0),
    ("30", "B", "B", 1.0),
    ("31", "N", "N", 1.0),
    ("32", "M", "M", 1.0),
    ("33", "OEM_COMMA", ",", 1.0),
    ("34", "OEM_PERIOD", ".", 1.0),
    ("35", "OEM_2", "-", 1.0),
    ("36", "RSHIFT", "Shift", 2.7),

    ("1D", "LCONTROL", "Ctrl", 1.3),
    ("38", "LMENU", "Alt", 1.3),
    ("39", "SPACE", "Space", 6.2),
    ("38", "LMENU", "Alt", 1.3),
    ("1D", "RCONTROL", "Ctrl", 1.3),
]


# Only keys that produce characters are editable.
CHARACTER_KEYS = [
    key for key in KEYS
    if key[1] not in {
        "BACK", "TAB", "ENTER", "CAPITAL",
        "LSHIFT", "RSHIFT", "LCONTROL", "RCONTROL",
        "LMENU", "SPACE"
    }
]


# Standard German-style starting values.
# Users can replace every value by clicking the key.
GERMAN_BASE = {
    "02": ("1", "!"),
    "03": ("2", '"'),
    "04": ("3", "§"),
    "05": ("4", "$"),
    "06": ("5", "%"),
    "07": ("6", "&"),
    "08": ("7", "/"),
    "09": ("8", "("),
    "0A": ("9", ")"),
    "0B": ("0", "="),
    "0C": ("ß", "?"),
    "0D": ("´", "`"),
    "29": ("^", "°"),
    "10": ("q", "Q"),
    "11": ("w", "W"),
    "12": ("e", "E"),
    "13": ("r", "R"),
    "14": ("t", "T"),
    "15": ("z", "Z"),
    "16": ("u", "U"),
    "17": ("i", "I"),
    "18": ("o", "O"),
    "19": ("p", "P"),
    "1A": ("ü", "Ü"),
    "1B": ("+", "*"),
    "1E": ("a", "A"),
    "1F": ("s", "S"),
    "20": ("d", "D"),
    "21": ("f", "F"),
    "22": ("g", "G"),
    "23": ("h", "H"),
    "24": ("j", "J"),
    "25": ("k", "K"),
    "26": ("l", "L"),
    "27": ("ö", "Ö"),
    "28": ("ä", "Ä"),
    "2B": ("#", "'"),
    "2C": ("y", "Y"),
    "2D": ("x", "X"),
    "2E": ("c", "C"),
    "2F": ("v", "V"),
    "30": ("b", "B"),
    "31": ("n", "N"),
    "32": ("m", "M"),
    "33": (",", ";"),
    "34": (".", ":"),
    "35": ("-", "_"),
}


def make_default_layout():
    layout = {}

    for scan, vk, label, width in CHARACTER_KEYS:
        normal, shift = GERMAN_BASE.get(scan, ("", ""))
        layout[scan] = {
            "scan": scan,
            "vk": vk,
            "label": label,
            "normal": normal,
            "shift": shift,
            "altgr": "",
            "shift_altgr": "",
        }

    # Demonstration requested by the user:
    # H -> ه
    # Shift + H -> ح
    layout["23"]["normal"] = "ه"
    layout["23"]["shift"] = "ح"

    return layout


def codepoint_text(value):
    """Convert Unicode text into KLC hexadecimal code points."""
    value = value or ""
    return " ".join(f"{ord(ch):04X}" for ch in value)


def display_value(value):
    if not value:
        return "—"
    value = value.replace("\n", "\\n").replace("\t", "\\t")
    if len(value) > 8:
        return value[:8] + "…"
    return value


def safe_klc_id(value):
    value = re.sub(r"[^A-Za-z0-9_]", "", value)
    return value[:8] or "CustomKB"


def find_msklc():
    candidates = [
        Path(
            r"C:\Program Files (x86)\Microsoft Keyboard Layout Creator 1.4\MSKLC.exe"
        ),
        Path(
            r"C:\Program Files\Microsoft Keyboard Layout Creator 1.4\MSKLC.exe"
        ),
        Path(r"C:\MSKLC\MSKLC.exe"),
    ]

    for path in candidates:
        if path.exists():
            return path

    for base_text in [
        os.environ.get("ProgramFiles(x86)", ""),
        os.environ.get("ProgramFiles", ""),
    ]:
        if not base_text:
            continue

        base = Path(base_text)
        path = base / "Microsoft Keyboard Layout Creator 1.4" / "MSKLC.exe"

        if path.exists():
            return path

    return None


class KeyboardLayoutStudio:
    def __init__(self, root):
        self.root = root
        self.root.title("Windows Keyboard Layout Studio")
        self.root.geometry("1250x850")
        self.root.minsize(1050, 720)

        self.layout = make_default_layout()
        self.selected_scan = None
        self.key_buttons = {}
        self.edit_window = None

        self.layout_name = tk.StringVar(value="Amir Custom Persian")
        self.language_name = tk.StringVar(value="Persian - Amir Custom")
        self.locale_name = tk.StringVar(value="fa-IR")
        self.locale_id = tk.StringVar(value="00000429")
        self.keyboard_id = tk.StringVar(value="AmirFa")

        self.status = tk.StringVar(
            value="Click any character key to edit it. Example: H → ه and Shift+H → ح."
        )

        self.build_ui()
        self.refresh_keyboard()
        self.select_key("23", open_editor=False)

    # --------------------------------------------------------
    # UI
    # --------------------------------------------------------

    def build_ui(self):
        style = ttk.Style()

        try:
            style.theme_use("vista")
        except tk.TclError:
            pass

        header = ttk.Frame(self.root, padding=(14, 12))
        header.pack(fill="x")

        ttk.Label(
            header,
            text="Windows Keyboard Layout Studio",
            font=("Segoe UI", 18, "bold"),
        ).pack(anchor="w")

        ttk.Label(
            header,
            text=(
                "Create a real Windows keyboard layout. "
                "Choose exactly what every key produces in Normal, Shift and AltGr modes."
            ),
            font=("Segoe UI", 10),
        ).pack(anchor="w", pady=(3, 0))

        info = ttk.LabelFrame(
            self.root,
            text="Keyboard layout information",
            padding=10,
        )
        info.pack(fill="x", padx=14, pady=(0, 8))

        fields = [
            ("Layout name", self.layout_name),
            ("Language / display name", self.language_name),
            ("Locale", self.locale_name),
            ("Locale ID", self.locale_id),
            ("Keyboard ID (max 8)", self.keyboard_id),
        ]

        for i, (label, variable) in enumerate(fields):
            ttk.Label(
                info,
                text=label,
            ).grid(
                row=0,
                column=i * 2,
                sticky="w",
                padx=(0, 5),
            )

            ttk.Entry(
                info,
                textvariable=variable,
                width=22,
            ).grid(
                row=0,
                column=i * 2 + 1,
                sticky="ew",
                padx=(0, 12),
            )

        for column in [1, 3, 5, 7, 9]:
            info.columnconfigure(column, weight=1)

        toolbar = ttk.Frame(
            self.root,
            padding=(14, 0, 14, 8),
        )
        toolbar.pack(fill="x")

        ttk.Button(
            toolbar,
            text="New Layout",
            command=self.new_layout,
        ).pack(side="left")

        ttk.Button(
            toolbar,
            text="Open Layout",
            command=self.open_json,
        ).pack(side="left", padx=5)

        ttk.Button(
            toolbar,
            text="Save Layout",
            command=self.save_json,
        ).pack(side="left")

        ttk.Button(
            toolbar,
            text="Export .KLC",
            command=self.export_klc,
        ).pack(side="left", padx=(20, 5))

        ttk.Button(
            toolbar,
            text="Open .KLC in MSKLC",
            command=self.open_in_msklc,
        ).pack(side="left")

        ttk.Button(
            toolbar,
            text="Help",
            command=self.show_help,
        ).pack(side="right")

        states = ttk.LabelFrame(
            self.root,
            text="Preview state",
            padding=8,
        )
        states.pack(fill="x", padx=14, pady=(0, 8))

        self.state = tk.StringVar(value="normal")

        for text, value in [
            ("Normal", "normal"),
            ("Shift", "shift"),
            ("AltGr (Ctrl+Alt)", "altgr"),
            ("Shift + AltGr", "shift_altgr"),
        ]:
            ttk.Radiobutton(
                states,
                text=text,
                value=value,
                variable=self.state,
                command=self.refresh_keyboard,
            ).pack(side="left", padx=(0, 18))

        ttk.Label(
            states,
            text="Click a key to open its editor.",
            foreground="#555555",
        ).pack(side="right")

        keyboard_frame = ttk.LabelFrame(
            self.root,
            text="Keyboard preview — click a character key",
            padding=12,
        )
        keyboard_frame.pack(
            fill="x",
            padx=14,
            pady=(0, 8),
        )

        self.keyboard_canvas = tk.Canvas(
            keyboard_frame,
            height=275,
            bg="#f5f5f5",
            highlightthickness=0,
        )
        self.keyboard_canvas.pack(fill="x")

        self.keyboard_inner = ttk.Frame(
            self.keyboard_canvas
        )

        self.keyboard_window = self.keyboard_canvas.create_window(
            (8, 8),
            window=self.keyboard_inner,
            anchor="nw",
        )

        editor = ttk.LabelFrame(
            self.root,
            text="Selected key",
            padding=12,
        )
        editor.pack(
            fill="both",
            expand=True,
            padx=14,
            pady=(0, 8),
        )

        self.selected_label = ttk.Label(
            editor,
            text="Selected: H",
            font=("Segoe UI", 14, "bold"),
        )
        self.selected_label.grid(
            row=0,
            column=0,
            columnspan=4,
            sticky="w",
        )

        self.selected_info = ttk.Label(
            editor,
            text="Physical key information",
            foreground="#555555",
        )
        self.selected_info.grid(
            row=1,
            column=0,
            columnspan=4,
            sticky="w",
            pady=(2, 10),
        )

        self.entries = {}

        labels = [
            ("Normal", "normal"),
            ("Shift", "shift"),
            ("AltGr (Ctrl+Alt)", "altgr"),
            ("Shift + AltGr", "shift_altgr"),
        ]

        for col, (label, state) in enumerate(labels):
            ttk.Label(
                editor,
                text=label,
            ).grid(
                row=2,
                column=col,
                sticky="w",
                padx=(0, 8),
            )

            entry = ttk.Entry(
                editor,
                width=28,
                font=("Segoe UI", 14),
            )
            entry.grid(
                row=3,
                column=col,
                sticky="ew",
                padx=(0, 8),
                pady=(3, 8),
            )

            entry.bind(
                "<KeyRelease>",
                lambda event, s=state: self.entry_changed(s),
            )

            self.entries[state] = entry

        for col in range(4):
            editor.columnconfigure(col, weight=1)

        ttk.Button(
            editor,
            text="Apply to selected key",
            command=self.apply_selected_key,
        ).grid(
            row=4,
            column=0,
            sticky="w",
            pady=(2, 0),
        )

        ttk.Button(
            editor,
            text="Clear selected key",
            command=self.clear_selected_key,
        ).grid(
            row=4,
            column=1,
            sticky="w",
            padx=(8, 0),
        )

        ttk.Button(
            editor,
            text="Open key editor",
            command=self.open_key_editor,
        ).grid(
            row=4,
            column=2,
            sticky="w",
            padx=(8, 0),
        )

        ttk.Label(
            editor,
            text="Example: Normal = ه   |   Shift = ح",
            foreground="#666666",
        ).grid(
            row=4,
            column=3,
            sticky="e",
        )

        status = ttk.Label(
            self.root,
            textvariable=self.status,
            relief="sunken",
            anchor="w",
            padding=(8, 5),
        )
        status.pack(
            fill="x",
            side="bottom",
        )

    # --------------------------------------------------------
    # Keyboard preview
    # --------------------------------------------------------

    def refresh_keyboard(self):
        for child in self.keyboard_inner.winfo_children():
            child.destroy()

        self.key_buttons.clear()

        rows = [
            [k for k in KEYS[:14]],
            [k for k in KEYS[14:28]],
            [k for k in KEYS[28:41]],
            [k for k in KEYS[41:]],
        ]

        rows[-1] = [
            ("2A", "LSHIFT", "Shift", 2.3),
            ("2C", "Y", "Y", 1.0),
            ("2D", "X", "X", 1.0),
            ("2E", "C", "C", 1.0),
            ("2F", "V", "V", 1.0),
            ("30", "B", "B", 1.0),
            ("31", "N", "N", 1.0),
            ("32", "M", "M", 1.0),
            ("33", "OEM_COMMA", ",", 1.0),
            ("34", "OEM_PERIOD", ".", 1.0),
            ("35", "OEM_2", "-", 1.0),
            ("36", "RSHIFT", "Shift", 2.7),
        ]

        for row_index, row in enumerate(rows):
            frame = ttk.Frame(self.keyboard_inner)
            frame.pack(
                fill="x",
                pady=3,
            )

            for scan, vk, label, width in row:
                if scan in self.layout:
                    data = self.layout[scan]
                    shown = data.get(
                        self.state.get(),
                        "",
                    )

                    button_text = label

                    if shown:
                        button_text += f"\n{display_value(shown)}"
                    else:
                        button_text += "\n—"

                    button = tk.Button(
                        frame,
                        text=button_text,
                        font=("Segoe UI", 10, "bold"),
                        width=max(
                            5,
                            int(width * 5),
                        ),
                        height=3,
                        relief="raised",
                        bd=2,
                        command=lambda s=scan: self.select_key(
                            s,
                            open_editor=True,
                        ),
                    )

                    button.pack(
                        side="left",
                        padx=2,
                    )

                    self.key_buttons[scan] = button

                    if scan == self.selected_scan:
                        button.configure(
                            relief="sunken",
                            bd=3,
                        )

                else:
                    button = tk.Button(
                        frame,
                        text=label,
                        font=("Segoe UI", 9, "bold"),
                        width=max(
                            5,
                            int(width * 5),
                        ),
                        height=3,
                        state="disabled",
                    )

                    button.pack(
                        side="left",
                        padx=2,
                    )

        self.keyboard_canvas.configure(
            scrollregion=self.keyboard_canvas.bbox("all")
        )

        self.load_selected_into_editor()

    def select_key(
        self,
        scan,
        open_editor=False,
    ):
        if scan not in self.layout:
            return

        self.selected_scan = scan
        self.refresh_keyboard()

        self.status.set(
            "Editing "
            f"{self.layout[scan]['label']} — "
            "Normal / Shift / AltGr / Shift+AltGr."
        )

        if open_editor:
            self.open_key_editor()

    # --------------------------------------------------------
    # Direct key editor
    # --------------------------------------------------------

    def open_key_editor(self):
        if not self.selected_scan:
            return

        if self.selected_scan not in self.layout:
            return

        data = self.layout[self.selected_scan]

        if (
            self.edit_window is not None
            and self.edit_window.winfo_exists()
        ):
            self.edit_window.destroy()

        window = tk.Toplevel(self.root)
        self.edit_window = window

        window.title(
            f"Edit key — {data['label']}"
        )
        window.resizable(False, False)
        window.transient(self.root)
        window.grab_set()

        frame = ttk.Frame(
            window,
            padding=16,
        )
        frame.pack(
            fill="both",
            expand=True,
        )

        ttk.Label(
            frame,
            text=f"Key: {data['label']}",
            font=("Segoe UI", 16, "bold"),
        ).grid(
            row=0,
            column=0,
            columnspan=2,
            sticky="w",
        )

        ttk.Label(
            frame,
            text=(
                f"Physical scan code {data['scan']}  •  "
                f"{data['vk']}\n"
                "Choose exactly what this key should type."
            ),
            foreground="#555555",
        ).grid(
            row=1,
            column=0,
            columnspan=2,
            sticky="w",
            pady=(3, 14),
        )

        vars_by_state = {}

        fields = [
            ("Normal", "normal"),
            ("Shift", "shift"),
            ("AltGr (Right Alt)", "altgr"),
            ("Shift + AltGr", "shift_altgr"),
        ]

        for row, (label, state) in enumerate(
            fields,
            start=2,
        ):
            ttk.Label(
                frame,
                text=label,
                font=("Segoe UI", 10, "bold"),
            ).grid(
                row=row,
                column=0,
                sticky="w",
                padx=(0, 10),
                pady=5,
            )

            variable = tk.StringVar(
                value=data.get(state, "")
            )
            vars_by_state[state] = variable

            entry = ttk.Entry(
                frame,
                textvariable=variable,
                width=24,
                font=("Segoe UI", 14),
            )
            entry.grid(
                row=row,
                column=1,
                sticky="ew",
                pady=5,
            )

        ttk.Label(
            frame,
            text="Example: Normal = ه    Shift = ح",
            foreground="#666666",
        ).grid(
            row=6,
            column=0,
            columnspan=2,
            sticky="w",
            pady=(6, 12),
        )

        buttons = ttk.Frame(frame)
        buttons.grid(
            row=7,
            column=0,
            columnspan=2,
            sticky="e",
        )

        def save_and_close():
            for state, variable in vars_by_state.items():
                data[state] = variable.get()

            self.refresh_keyboard()

            self.status.set(
                f"Updated {data['label']}: "
                f"Normal={display_value(data['normal'])}, "
                f"Shift={display_value(data['shift'])}"
            )

            window.destroy()
            self.edit_window = None

        def clear_all():
            for variable in vars_by_state.values():
                variable.set("")

        ttk.Button(
            buttons,
            text="Clear",
            command=clear_all,
        ).pack(
            side="left",
            padx=(0, 8),
        )

        ttk.Button(
            buttons,
            text="Cancel",
            command=window.destroy,
        ).pack(
            side="left",
            padx=(0, 8),
        )

        ttk.Button(
            buttons,
            text="Save key",
            command=save_and_close,
        ).pack(
            side="left",
        )

        window.bind(
            "<Return>",
            lambda event: save_and_close(),
        )

        window.bind(
            "<Escape>",
            lambda event: window.destroy(),
        )

        first_entry = frame.grid_slaves(
            row=2,
            column=1,
        )[0]

        first_entry.focus_set()
        first_entry.selection_range(
            0,
            "end",
        )

    def load_selected_into_editor(self):
        if not self.selected_scan:
            return

        if self.selected_scan not in self.layout:
            return

        data = self.layout[self.selected_scan]

        self.selected_label.configure(
            text=f"Selected key: {data['label']}"
        )

        self.selected_info.configure(
            text=(
                f"Scan code: {data['scan']}    "
                f"Virtual key: {data['vk']}    "
                "Click a key above to edit it."
            )
        )

        for state, entry in self.entries.items():
            entry.delete(
                0,
                "end",
            )

            entry.insert(
                0,
                data.get(
                    state,
                    "",
                ),
            )

    def entry_changed(self, state):
        # Changes in the lower editor are applied with the button.
        pass

    def apply_selected_key(self):
        if not self.selected_scan:
            return

        data = self.layout[self.selected_scan]

        for state, entry in self.entries.items():
            data[state] = entry.get()

        self.status.set(
            f"Saved mapping for {data['label']}. "
            f"Normal={display_value(data['normal'])}, "
            f"Shift={display_value(data['shift'])}."
        )

        self.refresh_keyboard()

    def clear_selected_key(self):
        if not self.selected_scan:
            return

        for entry in self.entries.values():
            entry.delete(
                0,
                "end",
            )

        self.apply_selected_key()

    # --------------------------------------------------------
    # Project files
    # --------------------------------------------------------

    def new_layout(self):
        answer = messagebox.askyesno(
            "New layout",
            (
                "Reset the editor to the German starting layout?\n\n"
                "The example H mapping will be:\n"
                "H → ه\n"
                "Shift + H → ح"
            ),
        )

        if not answer:
            return

        self.layout = make_default_layout()
        self.selected_scan = "23"

        self.refresh_keyboard()
        self.status.set("New layout created.")

    def project_data(self):
        return {
            "layout_name": self.layout_name.get(),
            "language_name": self.language_name.get(),
            "locale_name": self.locale_name.get(),
            "locale_id": self.locale_id.get(),
            "keyboard_id": self.keyboard_id.get(),
            "keys": self.layout,
        }

    def save_json(self):
        self.apply_selected_key()

        path = filedialog.asksaveasfilename(
            title="Save keyboard layout project",
            defaultextension=".json",
            filetypes=[
                (
                    "Keyboard layout project",
                    "*.json",
                )
            ],
        )

        if not path:
            return

        with open(
            path,
            "w",
            encoding="utf-8",
        ) as file:
            json.dump(
                self.project_data(),
                file,
                ensure_ascii=False,
                indent=2,
            )

        self.status.set(
            f"Saved project: {path}"
        )

        messagebox.showinfo(
            "Saved",
            "Keyboard layout project saved.",
        )

    def open_json(self):
        path = filedialog.askopenfilename(
            title="Open keyboard layout project",
            filetypes=[
                (
                    "Keyboard layout project",
                    "*.json",
                )
            ],
        )

        if not path:
            return

        try:
            with open(
                path,
                "r",
                encoding="utf-8",
            ) as file:
                data = json.load(file)

            self.layout_name.set(
                data.get(
                    "layout_name",
                    "Custom Keyboard",
                )
            )

            self.language_name.set(
                data.get(
                    "language_name",
                    "Custom Language",
                )
            )

            self.locale_name.set(
                data.get(
                    "locale_name",
                    "en-US",
                )
            )

            self.locale_id.set(
                data.get(
                    "locale_id",
                    "00000409",
                )
            )

            self.keyboard_id.set(
                data.get(
                    "keyboard_id",
                    "CustomKB",
                )
            )

            loaded = data.get(
                "keys",
                {},
            )

            for scan in self.layout:
                if scan in loaded:
                    self.layout[scan].update(
                        loaded[scan]
                    )

            self.selected_scan = next(
                iter(self.layout),
                None,
            )

            self.refresh_keyboard()

            self.status.set(
                f"Opened project: {path}"
            )

        except Exception as exc:
            messagebox.showerror(
                "Open failed",
                str(exc),
            )

    # --------------------------------------------------------
    # KLC export
    # --------------------------------------------------------

    def validate(self):
        errors = []

        keyboard_id = safe_klc_id(
            self.keyboard_id.get()
        )

        if keyboard_id != self.keyboard_id.get():
            errors.append(
                "Keyboard ID may contain only letters, "
                "numbers and underscore, and it must be "
                "8 characters or fewer."
            )

        if not self.layout_name.get().strip():
            errors.append(
                "Layout name is required."
            )

        if not self.locale_name.get().strip():
            errors.append(
                "Locale is required, for example fa-IR."
            )

        locale_id = self.locale_id.get().strip()

        if not re.fullmatch(
            r"[0-9A-Fa-f]{8}",
            locale_id,
        ):
            errors.append(
                "Locale ID must be 8 hexadecimal digits, "
                "for example 00000429."
            )

        return errors

    def make_klc(self):
        keyboard_id = safe_klc_id(
            self.keyboard_id.get()
        )

        layout_name = (
            self.layout_name.get()
            .replace('"', "'")
            .strip()
        )

        language_name = (
            self.language_name.get()
            .replace('"', "'")
            .strip()
        )

        locale_name = self.locale_name.get().strip()
        locale_id = self.locale_id.get().strip().upper()

        lines = [
            f'KBD\t{keyboard_id}\t"{layout_name}"',
            f"// Display name: {language_name}",
            "",
            'COPYRIGHT\t"(c) Custom Keyboard Layout"',
            'COMPANY\t"Amir Keyboard Studio"',
            f'LOCALENAME\t"{locale_name}"',
            f'LOCALEID\t"{locale_id}"',
            "VERSION\t1.0",
            "",
            "DESCRIPTIONS",
            f"0409\t{layout_name}",
            "",
            "LANGUAGENAMES",
            f"0409\t{language_name}",
            "",
            "SHIFTSTATE",
            "",
            "0\t//Column 4",
            "1\t//Column 5 : Shft",
            "2\t//Column 6 : Ctrl",
            "6\t//Column 7 : Ctrl Alt",
            "7\t//Column 8 : Shft Ctrl Alt",
            "",
            "LAYOUT\t\t;an extra '@' at the end is a dead key",
            "",
            "//SC\tVK_\t\tCap\t0\t1\t2\t6\t7",
            "//--\t----\t\t----\t----\t----\t----\t----\t----",
        ]

        for scan, vk, label, width in CHARACTER_KEYS:
            data = self.layout[scan]

            normal = (
                codepoint_text(
                    data.get("normal", "")
                )
                or "-1"
            )

            shift = (
                codepoint_text(
                    data.get("shift", "")
                )
                or "-1"
            )

            ctrl = "-1"

            altgr = (
                codepoint_text(
                    data.get("altgr", "")
                )
                or "-1"
            )

            shift_altgr = (
                codepoint_text(
                    data.get("shift_altgr", "")
                )
                or "-1"
            )

            cap = "0"

            comment = " / ".join(
                part
                for part in [
                    data.get("normal", ""),
                    data.get("shift", ""),
                    data.get("altgr", ""),
                    data.get("shift_altgr", ""),
                ]
                if part
            )

            comment = (
                comment
                .replace("\t", " ")
                .replace("\r", "")
                .replace("\n", " ")
            )

            if not comment:
                comment = "<none>"

            lines.append(
                f"{scan}\t{vk:<12}\t{cap}\t"
                f"{normal}\t{shift}\t{ctrl}\t"
                f"{altgr}\t{shift_altgr}"
                f"\t\t// {comment}"
            )

        lines += [
            "",
            "KEYNAME",
            "01\tEsc",
            "0e\tBackspace",
            "0f\tTab",
            "1c\tEnter",
            "1d\tCtrl",
            "2a\tShift",
            '36\t"Right Shift"',
            "38\tAlt",
            "39\tSpace",
            '3a\t"Caps Lock"',
            "",
            "KEYNAME_EXT",
            '1c\t"Num Enter"',
            '1d\t"Right Ctrl"',
            '35\t"Num /"',
            '38\t"Right Alt"',
            '45\t"Num Lock"',
            '47\tHome',
            '48\tUp',
            '49\t"Page Up"',
            '4b\tLeft',
            '4d\tRight',
            '4f\tEnd',
            '50\tDown',
            '51\t"Page Down"',
            '52\tInsert',
            '53\tDelete',
            '5b\t"Left Windows"',
            '5c\t"Right Windows"',
            '5d\tApplication',
            "",
            "ENDKBD",
            "",
        ]

        return "\n".join(lines)

    def export_klc(self):
        self.apply_selected_key()

        errors = self.validate()

        if errors:
            messagebox.showerror(
                "Cannot export",
                "\n\n".join(errors),
            )
            return

        default_name = (
            safe_klc_id(
                self.keyboard_id.get()
            )
            + ".klc"
        )

        path = filedialog.asksaveasfilename(
            title="Export Windows keyboard layout",
            defaultextension=".klc",
            initialfile=default_name,
            filetypes=[
                (
                    "Keyboard Layout Source",
                    "*.klc",
                )
            ],
        )

        if not path:
            return

        try:
            with open(
                path,
                "w",
                encoding="utf-8-sig",
                newline="\r\n",
            ) as file:
                file.write(
                    self.make_klc()
                )

            self.status.set(
                f"Exported Windows keyboard layout: {path}"
            )

            if messagebox.askyesno(
                "KLC exported",
                (
                    "The .KLC file was created.\n\n"
                    "Do you want to open it now in "
                    "Microsoft Keyboard Layout Creator?"
                ),
            ):
                self.open_klc_path(path)

        except Exception as exc:
            messagebox.showerror(
                "Export failed",
                str(exc),
            )

    # --------------------------------------------------------
    # MSKLC integration
    # --------------------------------------------------------

    def open_in_msklc(self):
        self.apply_selected_key()

        errors = self.validate()

        if errors:
            messagebox.showerror(
                "Cannot open",
                "\n\n".join(errors),
            )
            return

        path = filedialog.asksaveasfilename(
            title="Save .KLC before opening it",
            defaultextension=".klc",
            initialfile=(
                safe_klc_id(
                    self.keyboard_id.get()
                )
                + ".klc"
            ),
            filetypes=[
                (
                    "Keyboard Layout Source",
                    "*.klc",
                )
            ],
        )

        if not path:
            return

        try:
            with open(
                path,
                "w",
                encoding="utf-8-sig",
                newline="\r\n",
            ) as file:
                file.write(
                    self.make_klc()
                )
        except Exception as exc:
            messagebox.showerror(
                "Save failed",
                str(exc),
            )
            return

        self.open_klc_path(path)

    def open_klc_path(self, path):
        msklc = find_msklc()

        try:
            if msklc:
                subprocess.Popen(
                    [
                        str(msklc),
                        str(path),
                    ]
                )

                self.status.set(
                    "Opened the .KLC file in Microsoft Keyboard Layout Creator."
                )

            else:
                os.startfile(path)

                self.status.set(
                    "Opened the .KLC file with its associated application."
                )

                messagebox.showinfo(
                    "Microsoft Keyboard Layout Creator not found",
                    (
                        "The .KLC file is ready.\n\n"
                        "Install Microsoft Keyboard Layout Creator 1.4, "
                        "then open this .KLC file with it."
                    ),
                )

        except Exception as exc:
            messagebox.showerror(
                "Could not open MSKLC",
                (
                    f"{exc}\n\n"
                    "The .KLC file itself is ready."
                ),
            )

    # --------------------------------------------------------
    # Help
    # --------------------------------------------------------

    def show_help(self):
        text = (
            "HOW TO CREATE YOUR OWN WINDOWS KEYBOARD\n\n"
            "1. Click a character key, for example H.\n"
            "2. A small editor opens automatically.\n"
            "3. Enter the Normal character.\n"
            "4. Enter the Shift character.\n"
            "5. Optionally enter AltGr and Shift + AltGr.\n"
            "6. Click Save key.\n\n"
            "Example:\n"
            "H → Normal: ه\n"
            "Shift + H → ح\n\n"
            "After the layout is built and installed, Windows can "
            "treat it as a keyboard layout. You can then switch "
            "between your German/English layout and your custom "
            "layout using the normal Windows input-language/layout switch.\n\n"
            "BUILD AND INSTALL:\n"
            "• Export the .KLC file.\n"
            "• Open it in Microsoft Keyboard Layout Creator 1.4.\n"
            "• Use Project → Build DLL and Setup Package.\n"
            "• Run the generated setup package.\n"
            "• Add/select the new keyboard layout in Windows.\n\n"
            "Important:\n"
            "This program creates a Windows keyboard-layout source. "
            "It is not a background keyboard-hook app."
        )

        messagebox.showinfo(
            "Keyboard Layout Studio Help",
            text,
        )


def main():
    root = tk.Tk()
    KeyboardLayoutStudio(root)
    root.mainloop()


if __name__ == "__main__":
    main()
