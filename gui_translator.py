import os
import platform
import re
import subprocess
import sys
import threading
import time
from collections import deque
from pathlib import Path
from tkinter import filedialog, messagebox

import customtkinter as ctk
from deep_translator import GoogleTranslator
from pypresence import Presence


APP_NAME = "Zenith Translator"
DEFAULT_LANGUAGES = {
    "turkish": "tr",
    "english": "en",
    "german": "de",
    "french": "fr",
    "spanish": "es",
    "italian": "it",
    "russian": "ru",
    "arabic": "ar",
}


def run_without_console():
    if platform.system() != "Windows" or os.environ.get("MC_TRANSLATOR_SILENT") == "1":
        return

    try:
        import ctypes

        console_window = ctypes.windll.kernel32.GetConsoleWindow()
    except Exception:
        console_window = 0

    executable = Path(sys.executable)
    is_windowed_python = executable.name.lower() == "pythonw.exe"
    pythonw = executable.with_name("pythonw.exe")

    if console_window and not is_windowed_python and pythonw.exists() and not getattr(sys, "frozen", False):
        env = os.environ.copy()
        env["MC_TRANSLATOR_SILENT"] = "1"
        subprocess.Popen(
            [str(pythonw), str(Path(__file__).resolve()), *sys.argv[1:]],
            cwd=str(Path(__file__).resolve().parent),
            env=env,
            creationflags=subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP,
            close_fds=True,
        )
        raise SystemExit

    if console_window:
        try:
            ctypes.windll.user32.ShowWindow(console_window, 0)
        except Exception:
            pass


class MCTranslatorApp(ctk.CTk):
    def __init__(self):
        super().__init__()

        self.title(APP_NAME)
        self.geometry("940x650")
        self.minsize(820, 560)

        self.log_thread = None
        self.stop_event = threading.Event()
        self.supported_langs = DEFAULT_LANGUAGES.copy()
        self.message_cache = deque(maxlen=80)

        self.configure(fg_color="#0d1117")
        self.build_ui()
        self.load_languages()
        
        # Discord RPC
        self.rpc = None
        self.rpc_thread = threading.Thread(target=self.init_discord_rpc, daemon=True)
        self.rpc_thread.start()

    def init_discord_rpc(self):
        client_id = "1504881743482716330"  # User's Application ID
        try:
            self.rpc = Presence(client_id)
            self.rpc.connect()
            self.update_discord_rpc("Ready to Translate")
        except Exception:
            self.rpc = None

    def update_discord_rpc(self, state):
        if self.rpc:
            try:
                btns = [{"label": "View GitHub Page", "url": "https://github.com/andrebyte/Zenith-Minecraft-Chat-Translator"}]
                self.rpc.update(
                    state=state,
                    details="Translating Minecraft Chat",
                    large_image="zenith", # User's custom icon
                    large_text="Zenith Translator",
                    buttons=btns,
                    start=time.time() if state != "Ready to Translate" else None
                )
            except Exception:
                self.rpc = None

    def build_ui(self):
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(2, weight=1)

        self.header = ctk.CTkFrame(self, fg_color="transparent")
        self.header.grid(row=0, column=0, padx=28, pady=(24, 14), sticky="ew")
        self.header.grid_columnconfigure(0, weight=1)

        self.title_label = ctk.CTkLabel(
            self.header,
            text="Zenith Translator",
            font=ctk.CTkFont(family="Segoe UI", size=28, weight="bold"),
            text_color="#f8fafc",
        )
        self.title_label.grid(row=0, column=0, sticky="w")

        self.status_pill = ctk.CTkLabel(
            self.header,
            text="Ready",
            width=92,
            height=30,
            corner_radius=15,
            fg_color="#18212f",
            text_color="#a7f3d0",
            font=ctk.CTkFont(size=13, weight="bold"),
        )
        self.status_pill.grid(row=0, column=1, sticky="e")

        self.subtitle_label = ctk.CTkLabel(
            self.header,
            text="Silently monitors Minecraft chat and translates new messages to your chosen language.",
            font=ctk.CTkFont(size=14),
            text_color="#8b949e",
        )
        self.subtitle_label.grid(row=1, column=0, columnspan=2, pady=(5, 0), sticky="w")

        self.controls = ctk.CTkFrame(self, corner_radius=18, fg_color="#151b23", border_width=1, border_color="#263241")
        self.controls.grid(row=1, column=0, padx=28, pady=(0, 18), sticky="ew")
        self.controls.grid_columnconfigure(1, weight=1)
        self.controls.grid_columnconfigure(3, weight=0)

        self.path_label = ctk.CTkLabel(self.controls, text="Minecraft Folder", text_color="#c9d1d9")
        self.path_label.grid(row=0, column=0, padx=(18, 10), pady=(18, 10), sticky="w")

        self.path_entry = ctk.CTkEntry(
            self.controls,
            height=38,
            corner_radius=10,
            border_color="#303d4f",
            fg_color="#0d1117",
            text_color="#e6edf3",
            placeholder_text="Select .minecraft folder if not found automatically",
        )
        self.path_entry.grid(row=0, column=1, columnspan=2, padx=10, pady=(18, 10), sticky="ew")

        default_path = self.get_default_mc_path()
        if default_path:
            self.path_entry.insert(0, default_path)

        self.browse_button = ctk.CTkButton(
            self.controls,
            text="Browse",
            width=92,
            height=38,
            corner_radius=10,
            fg_color="#263241",
            hover_color="#334155",
            command=self.browse_path,
        )
        self.browse_button.grid(row=0, column=3, padx=(10, 18), pady=(18, 10), sticky="e")

        self.lang_label = ctk.CTkLabel(self.controls, text="Target Language", text_color="#c9d1d9")
        self.lang_label.grid(row=1, column=0, padx=(18, 10), pady=(8, 18), sticky="w")

        self.lang_menu = ctk.CTkOptionMenu(
            self.controls,
            values=sorted(DEFAULT_LANGUAGES.keys()),
            height=38,
            corner_radius=10,
            fg_color="#0d1117",
            button_color="#263241",
            button_hover_color="#334155",
            dropdown_fg_color="#151b23",
            dropdown_hover_color="#263241",
        )
        self.lang_menu.grid(row=1, column=1, padx=10, pady=(8, 18), sticky="ew")
        self.lang_menu.set("english")

        self.start_button = ctk.CTkButton(
            self.controls,
            text="Start",
            width=116,
            height=38,
            corner_radius=10,
            fg_color="#238636",
            hover_color="#2ea043",
            command=self.start_monitoring,
        )
        self.start_button.grid(row=1, column=2, padx=10, pady=(8, 18), sticky="e")

        self.stop_button = ctk.CTkButton(
            self.controls,
            text="Stop",
            width=116,
            height=38,
            corner_radius=10,
            fg_color="#7f1d1d",
            hover_color="#991b1b",
            command=self.stop_monitoring,
            state="disabled",
        )
        self.stop_button.grid(row=1, column=3, padx=(10, 18), pady=(8, 18), sticky="e")

        self.chat_panel = ctk.CTkFrame(self, corner_radius=18, fg_color="#0f1620", border_width=1, border_color="#263241")
        self.chat_panel.grid(row=2, column=0, padx=28, pady=(0, 24), sticky="nsew")
        self.chat_panel.grid_columnconfigure(0, weight=1)
        self.chat_panel.grid_rowconfigure(1, weight=1)

        self.chat_header = ctk.CTkFrame(self.chat_panel, fg_color="transparent")
        self.chat_header.grid(row=0, column=0, padx=18, pady=(16, 8), sticky="ew")
        self.chat_header.grid_columnconfigure(0, weight=1)

        self.chat_title = ctk.CTkLabel(
            self.chat_header,
            text="Live Chat",
            font=ctk.CTkFont(size=16, weight="bold"),
            text_color="#e6edf3",
        )
        self.chat_title.grid(row=0, column=0, sticky="w")

        self.clear_button = ctk.CTkButton(
            self.chat_header,
            text="Clear",
            width=90,
            height=30,
            corner_radius=8,
            fg_color="#18212f",
            hover_color="#263241",
            command=self.clear_chat,
        )
        self.clear_button.grid(row=0, column=1, sticky="e")

        self.chat_display = ctk.CTkTextbox(
            self.chat_panel,
            corner_radius=12,
            border_width=0,
            fg_color="#0d1117",
            text_color="#c9d1d9",
            font=ctk.CTkFont(family="Consolas", size=13),
            wrap="word",
        )
        self.chat_display.grid(row=1, column=0, padx=18, pady=(0, 18), sticky="nsew")
        self.chat_display.configure(state="disabled")
        self.configure_text_tags()
        self.add_message("Press Start while Minecraft is open. New chat messages will appear here.", "muted")

    def configure_text_tags(self):
        self.chat_display.tag_config("muted", foreground="#8b949e")
        self.chat_display.tag_config("system", foreground="#58a6ff")
        self.chat_display.tag_config("original", foreground="#e6edf3")
        self.chat_display.tag_config("translated", foreground="#f2cc60")
        self.chat_display.tag_config("error", foreground="#ff7b72")

    def get_default_mc_path(self):
        appdata = os.environ.get("APPDATA")
        if not appdata:
            return ""

        mc_path = Path(appdata) / ".minecraft"
        return str(mc_path) if mc_path.exists() else ""

    def browse_path(self):
        path = filedialog.askdirectory(title="Select Minecraft Folder")
        if path:
            self.path_entry.delete(0, "end")
            self.path_entry.insert(0, path)

    def load_languages(self):
        def fetch():
            try:
                languages = GoogleTranslator().get_supported_languages(as_dict=True)
            except Exception:
                return

            self.supported_langs = languages
            self.after(0, lambda: self.lang_menu.configure(values=sorted(languages.keys())))

        threading.Thread(target=fetch, daemon=True).start()

    def add_message(self, message, tag="original"):
        self.chat_display.configure(state="normal")
        self.chat_display.insert("end", message + "\n", tag)
        self.chat_display.see("end")
        self.chat_display.configure(state="disabled")

    def clear_chat(self):
        self.chat_display.configure(state="normal")
        self.chat_display.delete("1.0", "end")
        self.chat_display.configure(state="disabled")

    def set_running_state(self, running):
        if running:
            self.status_pill.configure(text="Running", fg_color="#12351f", text_color="#a7f3d0")
            self.start_button.configure(state="disabled")
            self.stop_button.configure(state="normal")
            self.update_discord_rpc("Translating...")
        else:
            self.status_pill.configure(text="Ready", fg_color="#18212f", text_color="#a7f3d0")
            self.start_button.configure(state="normal")
            self.stop_button.configure(state="disabled")
            self.update_discord_rpc("Ready to Translate")

    def start_monitoring(self):
        mc_path = self.path_entry.get().strip()
        if not mc_path:
            messagebox.showerror(APP_NAME, "Please select the .minecraft folder.")
            return

        log_path = Path(mc_path) / "logs" / "latest.log"
        if not log_path.exists():
            messagebox.showerror(
                APP_NAME,
                f"latest.log not found:\n{log_path}\n\nPlease try again after opening Minecraft.",
            )
            return

        target_name = self.lang_menu.get().strip().lower()
        target_code = self.supported_langs.get(target_name, target_name or "tr")

        self.stop_event.clear()
        self.set_running_state(True)
        self.add_message(f"Monitoring started: {target_name} ({target_code})", "system")

        self.log_thread = threading.Thread(
            target=self.monitor_logs,
            args=(log_path, target_code),
            daemon=True,
        )
        self.log_thread.start()

    def stop_monitoring(self):
        self.stop_event.set()
        self.set_running_state(False)
        self.add_message("Monitoring stopped.", "muted")

    def monitor_logs(self, filepath, target_code):
        try:
            translator = GoogleTranslator(source="auto", target=target_code)
        except Exception as error:
            self.after(0, lambda: self.show_error(f"Translator could not be started: {error}"))
            return

        try:
            with open(filepath, "r", encoding="utf-8", errors="ignore") as log_file:
                log_file.seek(0, os.SEEK_END)

                while not self.stop_event.is_set():
                    line = log_file.readline()
                    if not line:
                        time.sleep(0.12)
                        continue

                    message = self.extract_chat_message(line)
                    if not message or message in self.message_cache:
                        continue

                    self.message_cache.append(message)
                    self.translate_message(translator, message)
        except Exception as error:
            self.after(0, lambda: self.show_error(f"Log could not be read: {error}"))

    def extract_chat_message(self, line):
        if "[CHAT]" not in line:
            return ""

        match = re.search(r"\[CHAT\]\s*(.*)", line)
        if not match:
            return ""

        message = re.sub(r"§.", "", match.group(1)).strip()
        return message

    def translate_message(self, translator, message):
        try:
            translated = translator.translate(message)
        except Exception:
            self.after(0, lambda: self.add_message("Waiting for connection. Translation will be retried shortly.", "error"))
            time.sleep(2)
            return

        if not translated or translated.lower() == message.lower():
            self.after(0, lambda: self.add_message(f"[CHAT] {message}", "original"))
            return

        self.after(0, lambda: self.display_translation(message, translated))

    def display_translation(self, original, translated):
        self.add_message(f"[CHAT] {original}", "original")
        self.add_message(f"      {translated}", "translated")

    def show_error(self, message):
        self.set_running_state(False)
        self.add_message(message, "error")
        messagebox.showerror(APP_NAME, message)

    def on_close(self):
        self.stop_event.set()
        self.destroy()


if __name__ == "__main__":
    run_without_console()
    ctk.set_appearance_mode("Dark")
    ctk.set_default_color_theme("blue")

    app = MCTranslatorApp()
    app.protocol("WM_DELETE_WINDOW", app.on_close)
    app.mainloop()
