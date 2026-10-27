# ============================================================
# Instagram Post Downloader
# ============================================================
#
# Was macht dieses Programm?
# - Lädt einzelne Instagram-Posts und Reels herunter.
# - Unterstützt Bilder, Carousels und Videos.
# - Kann die Instagram-Sitzung aus deinem Browser verwenden.
# - Zeigt Caption, Autor und weitere Informationen an.
# - Speichert Instagram-Metadaten mit dem Download.
#
# Installation:
#
#   python -m pip install -U gallery-dl
#
# Start:
#
#   python instagram_post_downloader.py
#
# Wichtig:
# - Du musst dein Instagram-Passwort NICHT in dieses Programm eingeben.
# - Wenn du Browser-Cookies verwendest, musst du im Browser bei
#   Instagram eingeloggt sein.
# - Wenn Instagram gerade HTTP 429 meldet, bitte nicht ständig
#   erneut versuchen. Die Sperre kommt von Instagram selbst.
#
# ============================================================

import json
import os
import re
import subprocess
import sys
import threading
import webbrowser
from pathlib import Path
import tkinter as tk
from tkinter import ttk, filedialog, messagebox


# ------------------------------------------------------------
# Einstellungen
# ------------------------------------------------------------

APP_FOLDER = Path(__file__).resolve().parent
SETTINGS_FILE = APP_FOLDER / "settings.json"

DEFAULT_DOWNLOAD_FOLDER = Path.home() / "Downloads" / "Instagram"


# ------------------------------------------------------------
# Hilfsfunktionen
# ------------------------------------------------------------

def load_settings():
    """Lädt gespeicherte Einstellungen."""
    default_settings = {
        "download_folder": str(DEFAULT_DOWNLOAD_FOLDER),
        "browser": "Chrome",
        "use_browser": True,
    }

    if not SETTINGS_FILE.exists():
        return default_settings

    try:
        with open(SETTINGS_FILE, "r", encoding="utf-8") as file:
            data = json.load(file)

        default_settings.update(data)
        return default_settings

    except Exception:
        return default_settings


def save_settings(settings):
    """Speichert die Einstellungen."""
    try:
        with open(SETTINGS_FILE, "w", encoding="utf-8") as file:
            json.dump(settings, file, indent=4, ensure_ascii=False)
    except Exception:
        pass


def clean_instagram_url(url):
    """Entfernt unnötige Teile aus einer Instagram-URL."""
    url = url.strip()

    if not url:
        return ""

    # Tracking-Parameter entfernen.
    url = url.split("?")[0]
    url = url.split("#")[0]

    return url.rstrip("/")


def is_instagram_url(url):
    """Prüft, ob es eine Instagram-URL ist."""
    pattern = r"^https?://(www\.)?instagram\.com/"
    return re.match(pattern, url, re.IGNORECASE) is not None


def find_info_files(folder, start_time):
    """
    Sucht nach neuen JSON-Info-Dateien.

    gallery-dl kann mit --write-info-json zusätzliche
    Informationen zum Download speichern.
    """
    results = []

    try:
        for file in folder.rglob("*.json"):
            try:
                if file.stat().st_mtime >= start_time:
                    results.append(file)
            except Exception:
                continue
    except Exception:
        pass

    return results


def get_value_recursive(data, possible_names):
    """
    Sucht rekursiv nach einem Wert.

    Instagram/gallery-dl kann je nach Inhalt unterschiedliche
    Metadaten-Strukturen zurückgeben.
    """
    possible_names = {name.lower() for name in possible_names}

    if isinstance(data, dict):
        for key, value in data.items():
            if str(key).lower() in possible_names:
                if isinstance(value, (str, int, float)):
                    return str(value)

            result = get_value_recursive(value, possible_names)

            if result:
                return result

    elif isinstance(data, list):
        for item in data:
            result = get_value_recursive(item, possible_names)

            if result:
                return result

    return ""


def read_metadata(files):
    """
    Liest die gefundenen JSON-Dateien und versucht,
    wichtige Informationen zu finden.
    """
    all_data = []

    for file in files:
        try:
            with open(file, "r", encoding="utf-8") as f:
                data = json.load(f)

            all_data.append(data)

        except Exception:
            continue

    if not all_data:
        return {}

    combined = {
        "caption": "",
        "creator": "",
        "username": "",
        "post_id": "",
        "date": "",
        "url": "",
    }

    # Caption / Beschreibung
    for data in all_data:
        if not combined["caption"]:
            combined["caption"] = get_value_recursive(
                data,
                [
                    "description",
                    "caption",
                    "text",
                    "content",
                ],
            )

        if not combined["creator"]:
            combined["creator"] = get_value_recursive(
                data,
                [
                    "creator",
                    "author",
                    "owner",
                    "user",
                ],
            )

        if not combined["username"]:
            combined["username"] = get_value_recursive(
                data,
                [
                    "username",
                    "user[name]",
                    "screen_name",
                ],
            )

        if not combined["post_id"]:
            combined["post_id"] = get_value_recursive(
                data,
                [
                    "id",
                    "post_id",
                    "media_id",
                ],
            )

        if not combined["date"]:
            combined["date"] = get_value_recursive(
                data,
                [
                    "date",
                    "created_at",
                    "timestamp",
                ],
            )

        if not combined["url"]:
            combined["url"] = get_value_recursive(
                data,
                [
                    "url",
                    "post_url",
                    "webpage_url",
                ],
            )

    return combined


def format_command_for_display(command):
    """Macht den Befehl für die Anzeige lesbarer."""
    return " ".join(f'"{x}"' if " " in x else x for x in command)


# ------------------------------------------------------------
# Hauptprogramm
# ------------------------------------------------------------

class InstagramDownloaderApp:

    def __init__(self, root):
        self.root = root

        self.settings = load_settings()

        self.root.title("Instagram Downloader")
        self.root.geometry("900x720")
        self.root.minsize(800, 620)

        self.process = None

        self.create_variables()
        self.create_interface()

        self.root.protocol("WM_DELETE_WINDOW", self.on_close)

    # --------------------------------------------------------
    # Variablen
    # --------------------------------------------------------

    def create_variables(self):

        self.url_var = tk.StringVar()

        self.folder_var = tk.StringVar(
            value=self.settings.get(
                "download_folder",
                str(DEFAULT_DOWNLOAD_FOLDER)
            )
        )

        self.browser_var = tk.StringVar(
            value=self.settings.get("browser", "Chrome")
        )

        self.use_browser_var = tk.BooleanVar(
            value=self.settings.get("use_browser", True)
        )

        self.status_var = tk.StringVar(
            value="Bereit."
        )

        self.version_var = tk.StringVar(
            value="gallery-dl: unbekannt"
        )

    # --------------------------------------------------------
    # Benutzeroberfläche
    # --------------------------------------------------------

    def create_interface(self):

        # Hauptcontainer
        main = ttk.Frame(self.root, padding=18)
        main.pack(fill="both", expand=True)

        # ----------------------------------------------------
        # Überschrift
        # ----------------------------------------------------

        title = ttk.Label(
            main,
            text="Instagram Downloader",
            font=("Segoe UI", 22, "bold")
        )
        title.pack(anchor="w")

        subtitle = ttk.Label(
            main,
            text=(
                "Einzelne Instagram-Posts, Carousels und Reels "
                "herunterladen."
            ),
            font=("Segoe UI", 10)
        )
        subtitle.pack(anchor="w", pady=(2, 18))

        # ----------------------------------------------------
        # URL
        # ----------------------------------------------------

        url_frame = ttk.LabelFrame(
            main,
            text="Instagram URL",
            padding=12
        )
        url_frame.pack(fill="x", pady=(0, 12))

        self.url_entry = ttk.Entry(
            url_frame,
            textvariable=self.url_var,
            font=("Segoe UI", 11)
        )
        self.url_entry.pack(
            side="left",
            fill="x",
            expand=True
        )

        paste_button = ttk.Button(
            url_frame,
            text="Einfügen",
            command=self.paste_url
        )
        paste_button.pack(side="left", padx=(8, 0))

        # ----------------------------------------------------
        # Browser
        # ----------------------------------------------------

        browser_frame = ttk.LabelFrame(
            main,
            text="Instagram Anmeldung",
            padding=12
        )
        browser_frame.pack(fill="x", pady=(0, 12))

        browser_check = ttk.Checkbutton(
            browser_frame,
            text="Browser-Cookies verwenden",
            variable=self.use_browser_var,
            command=self.update_browser_state
        )
        browser_check.grid(
            row=0,
            column=0,
            sticky="w"
        )

        ttk.Label(
            browser_frame,
            text="Browser:"
        ).grid(
            row=0,
            column=1,
            padx=(25, 8),
            sticky="e"
        )

        self.browser_combo = ttk.Combobox(
            browser_frame,
            textvariable=self.browser_var,
            values=[
                "Chrome",
                "Edge",
                "Firefox",
                "Chromium"
            ],
            state="readonly",
            width=14
        )
        self.browser_combo.grid(
            row=0,
            column=2,
            sticky="w"
        )

        browser_info = ttk.Label(
            browser_frame,
            text=(
                "Empfohlen: Wähle den Browser, in dem du bei Instagram "
                "eingeloggt bist."
            ),
            font=("Segoe UI", 9)
        )
        browser_info.grid(
            row=1,
            column=0,
            columnspan=3,
            sticky="w",
            pady=(8, 0)
        )

        # ----------------------------------------------------
        # Download-Ordner
        # ----------------------------------------------------

        folder_frame = ttk.LabelFrame(
            main,
            text="Download-Ordner",
            padding=12
        )
        folder_frame.pack(fill="x", pady=(0, 12))

        self.folder_entry = ttk.Entry(
            folder_frame,
            textvariable=self.folder_var,
            font=("Segoe UI", 10)
        )
        self.folder_entry.pack(
            side="left",
            fill="x",
            expand=True
        )

        browse_button = ttk.Button(
            folder_frame,
            text="Auswählen",
            command=self.choose_folder
        )
        browse_button.pack(
            side="left",
            padx=(8, 0)
        )

        # ----------------------------------------------------
        # Buttons
        # ----------------------------------------------------

        button_frame = ttk.Frame(main)
        button_frame.pack(fill="x", pady=(2, 12))

        self.download_button = ttk.Button(
            button_frame,
            text="⬇ Download starten",
            command=self.start_download
        )
        self.download_button.pack(
            side="left",
            ipadx=12,
            ipady=5
        )

        self.version_button = ttk.Button(
            button_frame,
            text="gallery-dl prüfen",
            command=self.check_gallery_dl
        )
        self.version_button.pack(
            side="left",
            padx=(8, 0),
            ipadx=8,
            ipady=5
        )

        open_button = ttk.Button(
            button_frame,
            text="Ordner öffnen",
            command=self.open_download_folder
        )
        open_button.pack(
            side="left",
            padx=(8, 0),
            ipadx=8,
            ipady=5
        )

        # ----------------------------------------------------
        # Status
        # ----------------------------------------------------

        status_frame = ttk.LabelFrame(
            main,
            text="Status",
            padding=10
        )
        status_frame.pack(fill="x", pady=(0, 12))

        ttk.Label(
            status_frame,
            textvariable=self.status_var,
            font=("Segoe UI", 10)
        ).pack(anchor="w")

        ttk.Label(
            status_frame,
            textvariable=self.version_var,
            font=("Segoe UI", 9)
        ).pack(anchor="w", pady=(4, 0))

        # ----------------------------------------------------
        # Informationen
        # ----------------------------------------------------

        info_frame = ttk.LabelFrame(
            main,
            text="Post-Informationen",
            padding=10
        )
        info_frame.pack(
            fill="both",
            expand=True
        )

        self.info_text = tk.Text(
            info_frame,
            wrap="word",
            font=("Segoe UI", 10),
            height=10
        )
        self.info_text.pack(
            fill="both",
            expand=True
        )

        # ----------------------------------------------------
        # Untere Buttons
        # ----------------------------------------------------

        bottom_frame = ttk.Frame(main)
        bottom_frame.pack(
            fill="x",
            pady=(10, 0)
        )

        copy_button = ttk.Button(
            bottom_frame,
            text="Information kopieren",
            command=self.copy_information
        )
        copy_button.pack(side="left")

        instagram_button = ttk.Button(
            bottom_frame,
            text="Instagram öffnen",
            command=lambda: webbrowser.open(
                "https://www.instagram.com/"
            )
        )
        instagram_button.pack(
            side="left",
            padx=(8, 0)
        )

        # Browser-Zustand setzen
        self.update_browser_state()

        # Fokus auf URL
        self.url_entry.focus_set()

    # --------------------------------------------------------
    # Browser-Zustand
    # --------------------------------------------------------

    def update_browser_state(self):

        if self.use_browser_var.get():
            self.browser_combo.configure(
                state="readonly"
            )
        else:
            self.browser_combo.configure(
                state="disabled"
            )

    # --------------------------------------------------------
    # URL einfügen
    # --------------------------------------------------------

    def paste_url(self):

        try:
            clipboard = self.root.clipboard_get()

            self.url_var.set(
                clipboard.strip()
            )

        except Exception:
            messagebox.showwarning(
                "Einfügen",
                "Die Zwischenablage konnte nicht gelesen werden."
            )

    # --------------------------------------------------------
    # Ordner auswählen
    # --------------------------------------------------------

    def choose_folder(self):

        folder = filedialog.askdirectory(
            title="Download-Ordner auswählen"
        )

        if folder:
            self.folder_var.set(folder)

    # --------------------------------------------------------
    # gallery-dl prüfen
    # --------------------------------------------------------

    def check_gallery_dl(self):

        self.version_var.set(
            "gallery-dl wird geprüft..."
        )

        thread = threading.Thread(
            target=self.check_gallery_dl_worker,
            daemon=True
        )
        thread.start()

    def check_gallery_dl_worker(self):

        try:

            result = subprocess.run(
                [
                    sys.executable,
                    "-m",
                    "gallery_dl",
                    "--version"
                ],
                capture_output=True,
                text=True,
                timeout=20
            )

            output = (
                result.stdout.strip()
                or result.stderr.strip()
            )

            if result.returncode == 0:

                self.root.after(
                    0,
                    lambda: self.version_var.set(
                        f"gallery-dl: {output}"
                    )
                )

            else:

                self.root.after(
                    0,
                    lambda: self.version_var.set(
                        "gallery-dl konnte nicht gestartet werden."
                    )
                )

        except Exception as error:

            self.root.after(
                0,
                lambda: self.version_var.set(
                    f"gallery-dl Fehler: {error}"
                )
            )

    # --------------------------------------------------------
    # Download starten
    # --------------------------------------------------------

    def start_download(self):

        if self.process is not None:
            messagebox.showwarning(
                "Download läuft",
                "Es läuft bereits ein Download."
            )
            return

        url = clean_instagram_url(
            self.url_var.get()
        )

        if not url:

            messagebox.showwarning(
                "Instagram URL",
                "Bitte eine Instagram-URL eingeben."
            )
            return

        if not is_instagram_url(url):

            messagebox.showwarning(
                "Ungültige URL",
                (
                    "Bitte eine Instagram-URL verwenden.\n\n"
                    "Beispiel:\n"
                    "https://www.instagram.com/p/XXXXXXXXXXX/"
                )
            )
            return

        folder = Path(
            self.folder_var.get().strip()
        )

        if not self.folder_var.get().strip():

            messagebox.showwarning(
                "Download-Ordner",
                "Bitte einen Download-Ordner auswählen."
            )
            return

        try:
            folder.mkdir(
                parents=True,
                exist_ok=True
            )

        except Exception as error:

            messagebox.showerror(
                "Ordnerfehler",
                f"Der Ordner konnte nicht erstellt werden:\n\n{error}"
            )
            return

        # Einstellungen speichern
        self.settings["download_folder"] = str(folder)
        self.settings["browser"] = self.browser_var.get()
        self.settings["use_browser"] = self.use_browser_var.get()

        save_settings(self.settings)

        # Oberfläche aktualisieren
        self.download_button.configure(
            state="disabled"
        )

        self.status_var.set(
            "Download wird gestartet..."
        )

        self.info_text.delete(
            "1.0",
            tk.END
        )

        self.info_text.insert(
            tk.END,
            "Download läuft...\n\n"
        )

        thread = threading.Thread(
            target=self.download_worker,
            args=(url, folder),
            daemon=True
        )

        thread.start()

    # --------------------------------------------------------
    # Download Worker
    # --------------------------------------------------------

    def download_worker(self, url, folder):

        start_time = 0

        try:

            import time

            start_time = time.time()

            command = [
                sys.executable,
                "-m",
                "gallery_dl",

                # Keine Konfigurationsdateien von anderen
                # gallery-dl-Installationen verwenden.
                "--config-ignore",

                # Keine interaktiven Login-Abfragen.
                "--no-input",

                # Bei normalen Netzwerkfehlern höchstens
                # einen erneuten Versuch.
                "--retries",
                "1",

                # Bei HTTP 429 NICHT warten und wiederholen.
                "--sleep-429",
                "0",

                # 30 Sekunden Timeout.
                "--http-timeout",
                "30",

                # Windows-kompatible Dateinamen.
                "--windows-filenames",

                # Download-Ziel.
                "-D",
                str(folder),

                # Dateinamen.
                "-f",
                "{id}_{num}.{extension}",

                # Informationen speichern.
                "--write-info-json",

                # Instagram-Videos verwenden, wenn verfügbar,
                # ohne yt-dlp für die Videoauswahl zu benötigen.
                "-o",
                "extractor.instagram.videos=merged",

                # Nicht zusätzlich Audio-Dateien laden.
                "-o",
                "extractor.instagram.audio=false",

                # Kleine Pause zwischen Instagram-Anfragen.
                # Das ist absichtlich konservativ eingestellt.
                "-o",
                "extractor.instagram.sleep-request=2-4",

                # Nur den gewünschten Post verarbeiten.
                "-o",
                "extractor.instagram.max-posts=1",

                # URL
                url,
            ]

            # ------------------------------------------------
            # Browser-Cookies
            # ------------------------------------------------

            if self.use_browser_var.get():

                browser = self.browser_var.get()

                browser_map = {
                    "Chrome": "chrome",
                    "Edge": "edge",
                    "Firefox": "firefox",
                    "Chromium": "chromium",
                }

                browser_name = browser_map.get(
                    browser,
                    "chrome"
                )

                # Browser-Emulation.
                command.extend(
                    [
                        "-o",
                        f"extractor.instagram.browser={browser_name}:windows"
                    ]
                )

                # Instagram-Cookies aus dem ausgewählten Browser.
                command.extend(
                    [
                        "--cookies-from-browser",
                        f"{browser_name}/instagram.com"
                    ]
                )

            # ------------------------------------------------
            # Prozess starten
            # ------------------------------------------------

            self.root.after(
                0,
                lambda: self.status_var.set(
                    "Instagram wird kontaktiert..."
                )
            )

            self.root.after(
                0,
                lambda: self.info_text.insert(
                    tk.END,
                    "Engine: gallery-dl\n"
                    f"Browser-Cookies: "
                    f"{'Ja' if self.use_browser_var.get() else 'Nein'}\n\n"
                )
            )

            self.process = subprocess.Popen(
                command,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                encoding="utf-8",
                errors="replace",
                bufsize=1,
                creationflags=(
                    subprocess.CREATE_NO_WINDOW
                    if os.name == "nt"
                    else 0
                )
            )

            output_lines = []

            for line in self.process.stdout:

                line = line.rstrip()

                if line:
                    output_lines.append(line)

                    self.root.after(
                        0,
                        self.add_log_line,
                        line
                    )

            return_code = self.process.wait()

            self.process = None

            # ------------------------------------------------
            # Ergebnis prüfen
            # ------------------------------------------------

            full_output = "\n".join(
                output_lines
            )

            lower_output = full_output.lower()

            if "429" in lower_output or "too many requests" in lower_output:

                self.root.after(
                    0,
                    self.download_rate_limited
                )
                return

            if "login required" in lower_output:

                self.root.after(
                    0,
                    self.download_login_required
                )
                return

            if return_code != 0:

                self.root.after(
                    0,
                    self.download_failed,
                    full_output
                )
                return

            # ------------------------------------------------
            # Metadaten lesen
            # ------------------------------------------------

            info_files = find_info_files(
                folder,
                start_time
            )

            metadata = read_metadata(
                info_files
            )

            self.root.after(
                0,
                self.download_success,
                metadata
            )

        except FileNotFoundError:

            self.process = None

            self.root.after(
                0,
                lambda: messagebox.showerror(
                    "gallery-dl fehlt",
                    (
                        "gallery-dl wurde nicht gefunden.\n\n"
                        "Installiere es mit:\n\n"
                        "python -m pip install -U gallery-dl"
                    )
                )
            )

            self.root.after(
                0,
                self.reset_download_button
            )

        except Exception as error:

            self.process = None

            self.root.after(
                0,
                self.download_exception,
                str(error)
            )

    # --------------------------------------------------------
    # Log anzeigen
    # --------------------------------------------------------

    def add_log_line(self, line):

        self.info_text.insert(
            tk.END,
            line + "\n"
        )

        self.info_text.see(
            tk.END
        )

    # --------------------------------------------------------
    # Erfolgreicher Download
    # --------------------------------------------------------

    def download_success(self, metadata):

        self.status_var.set(
            "Download erfolgreich abgeschlossen."
        )

        self.info_text.insert(
            tk.END,
            "\n"
            "----------------------------------------\n"
            "DOWNLOAD FERTIG\n"
            "----------------------------------------\n\n"
        )

        caption = metadata.get(
            "caption",
            ""
        )

        creator = metadata.get(
            "creator",
            ""
        )

        username = metadata.get(
            "username",
            ""
        )

        post_id = metadata.get(
            "post_id",
            ""
        )

        date = metadata.get(
            "date",
            ""
        )

        if username:
            self.info_text.insert(
                tk.END,
                f"Benutzername: {username}\n"
            )

        if creator:
            self.info_text.insert(
                tk.END,
                f"Autor: {creator}\n"
            )

        if post_id:
            self.info_text.insert(
                tk.END,
                f"Post-ID: {post_id}\n"
            )

        if date:
            self.info_text.insert(
                tk.END,
                f"Datum: {date}\n"
            )

        self.info_text.insert(
            tk.END,
            "\n"
        )

        if caption:

            self.info_text.insert(
                tk.END,
                "Caption:\n"
                "----------------------------------------\n"
                f"{caption}\n"
                "----------------------------------------\n"
            )

        else:

            self.info_text.insert(
                tk.END,
                "Caption konnte nicht aus den Metadaten gelesen werden.\n"
            )

        self.info_text.insert(
            tk.END,
            f"\nGespeichert in:\n{self.folder_var.get()}\n"
        )

        self.reset_download_button()

    # --------------------------------------------------------
    # Rate Limit
    # --------------------------------------------------------

    def download_rate_limited(self):

        self.status_var.set(
            "Instagram hat HTTP 429 zurückgegeben."
        )

        self.info_text.insert(
            tk.END,
            "\n"
            "----------------------------------------\n"
            "INSTAGRAM RATE LIMIT\n"
            "----------------------------------------\n\n"
            "Instagram hat die Verbindung momentan "
            "vorübergehend eingeschränkt.\n\n"
            "Die App hat deshalb SOFORT aufgehört und "
            "keine weiteren Download-Versuche gestartet.\n\n"
            "Bitte nicht mehrfach direkt hintereinander "
            "auf Download klicken.\n\n"
            "Wenn du Browser-Cookies verwendest:\n"
            "1. Im ausgewählten Browser bei Instagram anmelden.\n"
            "2. Bei Problemen den Browser komplett schließen.\n"
            "3. Später erneut mit nur EINEM Post testen.\n"
        )

        self.reset_download_button()

    # --------------------------------------------------------
    # Login erforderlich
    # --------------------------------------------------------

    def download_login_required(self):

        self.status_var.set(
            "Instagram benötigt eine Anmeldung."
        )

        self.info_text.insert(
            tk.END,
            "\n\n"
            "Instagram verlangt wahrscheinlich eine "
            "angemeldete Sitzung.\n\n"
            "Aktiviere 'Browser-Cookies verwenden' und "
            "wähle den Browser, in dem du bei Instagram "
            "eingeloggt bist.\n"
        )

        self.reset_download_button()

    # --------------------------------------------------------
    # Download fehlgeschlagen
    # --------------------------------------------------------

    def download_failed(self, output):

        self.status_var.set(
            "Download fehlgeschlagen."
        )

        self.info_text.insert(
            tk.END,
            "\n\n"
            "----------------------------------------\n"
            "DOWNLOAD FEHLGESCHLAGEN\n"
            "----------------------------------------\n\n"
        )

        if output:

            self.info_text.insert(
                tk.END,
                output[-6000:]
            )

        self.reset_download_button()

    # --------------------------------------------------------
    # Allgemeiner Fehler
    # --------------------------------------------------------

    def download_exception(self, error):

        self.status_var.set(
            "Fehler beim Download."
        )

        self.info_text.insert(
            tk.END,
            "\n\n"
            f"Fehler:\n{error}\n"
        )

        self.reset_download_button()

    # --------------------------------------------------------
    # Button wieder aktivieren
    # --------------------------------------------------------

    def reset_download_button(self):

        self.download_button.configure(
            state="normal"
        )

    # --------------------------------------------------------
    # Download-Ordner öffnen
    # --------------------------------------------------------

    def open_download_folder(self):

        folder = Path(
            self.folder_var.get()
        )

        try:

            folder.mkdir(
                parents=True,
                exist_ok=True
            )

            os.startfile(
                str(folder)
            )

        except Exception as error:

            messagebox.showerror(
                "Ordner öffnen",
                f"Der Ordner konnte nicht geöffnet werden:\n\n{error}"
            )

    # --------------------------------------------------------
    # Informationen kopieren
    # --------------------------------------------------------

    def copy_information(self):

        try:

            content = self.info_text.get(
                "1.0",
                tk.END
            ).strip()

            self.root.clipboard_clear()
            self.root.clipboard_append(
                content
            )

            self.status_var.set(
                "Information wurde kopiert."
            )

        except Exception as error:

            messagebox.showerror(
                "Kopieren",
                f"Die Information konnte nicht kopiert werden:\n\n{error}"
            )

    # --------------------------------------------------------
    # Programm schließen
    # --------------------------------------------------------

    def on_close(self):

        if self.process is not None:

            answer = messagebox.askyesno(
                "Download läuft",
                (
                    "Ein Download läuft gerade.\n\n"
                    "Möchtest du das Programm wirklich schließen?"
                )
            )

            if not answer:
                return

            try:
                self.process.terminate()
            except Exception:
                pass

        self.root.destroy()


# ------------------------------------------------------------
# Programm starten
# ------------------------------------------------------------

if __name__ == "__main__":

    root = tk.Tk()

    app = InstagramDownloaderApp(
        root
    )

    root.mainloop()
