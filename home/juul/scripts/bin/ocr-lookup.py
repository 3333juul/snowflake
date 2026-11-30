#!/usr/bin/env python3
"""
Translates the text located closest to the mouse cursor.

Process:
  cursor position (mmsg)
  -> small screenshot around the cursor (grim, without saving to disk)
  -> OCR (tesseract)
  -> word whose center is closest to the cursor
  -> translation using the offline sdcv dictionary
  -> copy the recognized word to the clipboard
  -> display the result in a reusable GTK window

Requirements:
  - mmsg
  - grim
  - tesseract
  - python-pillow
  - sdcv
  - StarDict dictionary for sdcv
  - wl-copy
  - GTK 4 and PyGObject
"""

import csv
import io
import json
import subprocess
import sys

from PIL import Image


REGION_SIZE = 160


# --- kursor / screenshot / OCR ----------------------------------------------

def get_cursor_position():
    result = subprocess.run(
        ["mmsg", "get", "cursorpos"],
        capture_output=True,
        text=True,
        timeout=1,
    )

    if result.returncode != 0:
        raise RuntimeError(
            f"Nie udalo sie pobrac pozycji kursora: {result.stderr}"
        )

    data = json.loads(result.stdout)
    return int(data["x"]), int(data["y"])


def take_screenshot_around_cursor(
    cursor_x,
    cursor_y,
    region_size=REGION_SIZE,
):
    half = region_size // 2

    x1 = cursor_x - half
    y1 = cursor_y - half

    geometry = f"{x1},{y1} {region_size}x{region_size}"

    # "-" jako sciezka wyjscia -> grim pisze PNG na stdout,
    # bez zapisu na dysk.
    result = subprocess.run(
        ["grim", "-g", geometry, "-"],
        capture_output=True,
        timeout=2,
    )

    if result.returncode != 0:
        raise RuntimeError(
            "Nie udalo sie zrobic screenshota: "
            + result.stderr.decode(errors="ignore")
        )

    return Image.open(io.BytesIO(result.stdout))


def perform_ocr(image):
    image = image.convert("L")

    # Prosta binaryzacja obrazu:
    # czarne tlo/biale znaki lub odwrotnie zależnie od obrazu.
    image = image.point(lambda p: 255 if p > 128 else 0)

    png = io.BytesIO()
    image.save(png, format="PNG")
    result = subprocess.run(
        ["tesseract", "stdin", "stdout", "--oem", "1", "--psm", "11", "tsv"],
        input=png.getvalue(),
        capture_output=True,
        check=True,
    )

    return csv.DictReader(
        io.StringIO(result.stdout.decode("utf-8")),
        delimiter="\t",
        quoting=csv.QUOTE_NONE,
    )


def find_center_text(data, region_size):
    center = region_size / 2

    best_dist = float("inf")
    best_text = ""

    for row in data:
        text = row["text"].strip()

        if not text:
            continue

        cx = int(row["left"]) + int(row["width"]) / 2
        cy = int(row["top"]) + int(row["height"]) / 2

        dist = (cx - center) ** 2 + (cy - center) ** 2

        if dist < best_dist:
            best_dist = dist
            best_text = text

    return best_text


# --- tlumaczenie przez sdcv --------------------------------------------------

def sdcv_lookup(word):
    """
    Wyszukuje slowo w lokalnych slownikach StarDict przez sdcv.

    Zwraca:
        tekst wyniku sdcv
    albo:
        None, jesli nie znaleziono wyniku / sdcv nie jest zainstalowane.
    """

    try:
        result = subprocess.run(
            [
                "sdcv",
                "-n",
                "--utf8-output",
                "--",
                word,
            ],
            capture_output=True,
            text=True,
            timeout=1,
        )

    except FileNotFoundError:
        return None

    except subprocess.TimeoutExpired:
        return None

    output = result.stdout.strip()

    if not output:
        return None

    if output.startswith("Nothing similar"):
        return None

    return output


def translate_text(text):
    """
    Tlumaczenie wylacznie przez sdcv.

    sdcv jest uzywane dla pojedynczego slowa.
    """

    word = text.strip()

    if not word:
        return None

    # Ten skrypt tlumaczy pojedyncze slowa.
    if " " in word:
        return "sdcv: wykryto wiecej niz jedno slowo."

    return sdcv_lookup(word)


# --- okno z wynikiem --------------------------------------------------------

def show_result(message, word=None):
    import gi

    gi.require_version("Gtk", "4.0")
    from gi.repository import Gio, Gtk

    class LookupApplication(Gtk.Application):
        def do_startup(self):
            Gtk.Application.do_startup(self)
            close = Gio.SimpleAction.new("close", None)
            close.connect("activate", lambda *_: self.quit())
            self.add_action(close)
            self.set_accels_for_action("app.close", ["Escape"])

        def do_command_line(self, command):
            word, message = json.loads(command.get_arguments()[1])
            window = self.get_active_window()

            if window is None:
                window = Gtk.ApplicationWindow(
                    application=self,
                    default_width=560,
                    default_height=360,
                )
                self.text_view = Gtk.TextView(
                    editable=False,
                    wrap_mode=Gtk.WrapMode.WORD_CHAR,
                    top_margin=12,
                    bottom_margin=12,
                    left_margin=16,
                    right_margin=16,
                )
                scroll = Gtk.ScrolledWindow(child=self.text_view)
                window.set_child(scroll)

            window.set_title(f"OCR Lookup — {word}" if word else "OCR Lookup")
            buffer = self.text_view.get_buffer()
            buffer.set_text(message)
            buffer.place_cursor(buffer.get_start_iter())
            self.text_view.scroll_to_mark(buffer.get_insert(), 0, True, 0, 0)
            window.present()
            return 0

    app = LookupApplication(
        application_id="org.snowflake.OcrLookup",
        flags=Gio.ApplicationFlags.HANDLES_COMMAND_LINE,
    )
    return app.run(["ocr-lookup", json.dumps([word, message])])


# --- schowek ------------------------------------------------------------------

def copy_to_clipboard(text):
    subprocess.run(
        ["wl-copy"],
        input=text.encode("utf-8"),
        timeout=1,
    )


# --- main ---------------------------------------------------------------------

def main():
    # 1. Pozycja kursora
    cursor_x, cursor_y = get_cursor_position()

    # 2. Screenshot wokol kursora
    image = take_screenshot_around_cursor(
        cursor_x,
        cursor_y,
    )

    # 3. OCR
    ocr_data = perform_ocr(image)

    # 4. Znajdz slowo najblizej centrum screenshotu
    closest_text = find_center_text(
        ocr_data,
        REGION_SIZE,
    )

    if not closest_text:
        return show_result("Nie znaleziono tekstu przy kursorze.")

    # 5. Tlumaczenie TYLKO przez sdcv
    translated_text = translate_text(closest_text)

    if not translated_text:
        translated_text = "Brak wyniku w sdcv."

    # 6. Kopiuj znalezione slowo do schowka
    copy_to_clipboard(closest_text)

    # 7. Pokaż wynik w oknie GTK
    return show_result(translated_text, closest_text)


if __name__ == "__main__":
    try:
        sys.exit(main())

    except Exception as e:
        print(
            f"Blad: {e}",
            file=sys.stderr,
        )
        sys.exit(1)
