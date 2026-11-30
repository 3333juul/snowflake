import json
import logging
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

import gi

gi.require_version("Gtk", "4.0")
from gi.repository import Gio, GLib, Gtk


APP_ID = "io.github.juul.OcrLookup"
KEEP_WARM_MS = 5 * 60 * 1000


class LookupApplication(Gtk.Application):
    def __init__(self):
        super().__init__(application_id=APP_ID, inactivity_timeout=KEEP_WARM_MS)
        self.worker = ThreadPoolExecutor(max_workers=1)
        self.recognizer = None
        self.pending = None

    def do_startup(self):
        Gtk.Application.do_startup(self)
        close = Gio.SimpleAction.new("close", None)
        close.connect("activate", self.close_window)
        self.add_action(close)
        self.set_accels_for_action("app.close", ["Escape"])

    def close_window(self, _action, _parameter):
        window = self.get_active_window()
        if window is not None:
            window.close()

    def do_activate(self):
        self.hold()
        if self.pending is not None:
            self.pending.cancel()
        self.pending = self.worker.submit(self.lookup)
        self.pending.add_done_callback(
            lambda result: GLib.idle_add(self.show_result, result)
        )

    def lookup(self):
        from ocr import Recognizer, capture, command, definition

        if os.environ.get("HYPRLAND_INSTANCE_SIGNATURE"):
            cursor = ["hyprctl", "-j", "cursorpos"]
        else:
            cursor = ["mmsg", "get", "cursorpos"]
        position = json.loads(command(cursor, timeout=1))
        image = capture(position["x"], position["y"])
        if self.recognizer is None:
            self.recognizer = Recognizer()
        word = self.recognizer.recognize(image)
        if not word:
            return "", "Nie znaleziono tekstu przy kursorze."

        try:
            return word, definition(word)
        except (OSError, subprocess.SubprocessError, ValueError):
            logging.exception("Błąd słownika")
            return word, "Nie udało się odczytać lokalnych słowników."

    def show_result(self, result):
        try:
            if result is not self.pending:
                return GLib.SOURCE_REMOVE
            self.pending = None
            try:
                word, message = result.result()
            except Exception:
                logging.exception("Błąd odczytu OCR")
                word, message = "", "Nie udało się rozpoznać tekstu z ekranu."

            window = self.get_active_window()
            if window is None:
                window = self.create_window()
            window.set_title(f"OCR Lookup — {word}" if word else "OCR Lookup")
            buffer = self.text_view.get_buffer()
            buffer.set_text(message)
            buffer.place_cursor(buffer.get_start_iter())
            self.text_view.scroll_to_mark(buffer.get_insert(), 0, True, 0, 0)
            window.present()
            if word:
                self.copy_word(word)
            return GLib.SOURCE_REMOVE
        finally:
            self.release()

    def create_window(self):
        window = Gtk.ApplicationWindow(application=self, default_width=560, default_height=360)
        self.text_view = Gtk.TextView(
            editable=False,
            wrap_mode=Gtk.WrapMode.WORD_CHAR,
            top_margin=12,
            bottom_margin=12,
            left_margin=16,
            right_margin=16,
        )
        window.set_child(Gtk.ScrolledWindow(child=self.text_view))
        return window

    def copy_word(self, word):
        try:
            clipboard = Gio.Subprocess.new(["wl-copy"], Gio.SubprocessFlags.STDIN_PIPE)
            clipboard.communicate_utf8_async(word, None, None)
        except GLib.Error:
            logging.exception("Błąd schowka")

    def shutdown_worker(self):
        self.worker.shutdown(wait=True, cancel_futures=True)
        if self.recognizer is not None:
            self.recognizer.close()


if __name__ == "__main__":
    app = LookupApplication()
    try:
        status = app.run(["ocr-lookup", *sys.argv[1:]])
    finally:
        app.shutdown_worker()
    raise SystemExit(status)
