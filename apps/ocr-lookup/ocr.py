import csv
import io
import json
import os
import subprocess
from ctypes import CDLL, c_char_p, c_int, c_void_p, string_at
from ctypes.util import find_library
from functools import lru_cache

from PIL import Image


REGION_SIZE = 160
OEM_LSTM_ONLY = 1
PSM_SPARSE_TEXT = 11
TSV_FIELDS = (
    "level", "page", "block", "paragraph", "line", "word",
    "left", "top", "width", "height", "confidence", "text",
)


def command(args, timeout=2):
    return subprocess.run(args, capture_output=True, check=True, timeout=timeout).stdout


def capture(x, y):
    half = REGION_SIZE // 2
    geometry = f"{int(x) - half},{int(y) - half} {REGION_SIZE}x{REGION_SIZE}"
    ppm = command(["grim", "-t", "ppm", "-g", geometry, "-"])
    with Image.open(io.BytesIO(ppm)) as screenshot:
        return screenshot.convert("L")


def closest_word(tsv, width, height):
    x, y = width / 2, height / 2
    best_rank = (float("inf"), float("inf"))
    best_word = ""
    rows = csv.DictReader(
        io.StringIO(tsv), fieldnames=TSV_FIELDS, delimiter="\t", quoting=csv.QUOTE_NONE
    )
    for row in rows:
        if row["level"] != "5":
            continue
        word = row["text"].strip()
        if not word:
            continue

        left = int(row["left"])
        top = int(row["top"])
        w = int(row["width"])
        h = int(row["height"])
        dx = max(left - x, x - left - w, 0)
        dy = max(top - y, y - top - h, 0)
        center = (x - left - w / 2) ** 2 + (y - top - h / 2) ** 2
        rank = (dx ** 2 + dy ** 2, center)
        if rank < best_rank:
            best_rank, best_word = rank, word
    return best_word


class Recognizer:
    def __init__(self):
        os.environ.setdefault("OMP_THREAD_LIMIT", "1")
        path = os.environ.get("OCR_LOOKUP_LIBTESSERACT") or find_library("tesseract")
        if not path:
            raise RuntimeError("Nie znaleziono biblioteki Tesseract.")

        self.lib = CDLL(path)
        signatures = {
            "TessBaseAPICreate": (c_void_p, []),
            "TessBaseAPIDelete": (None, [c_void_p]),
            "TessBaseAPIInit2": (c_int, [c_void_p, c_char_p, c_char_p, c_int]),
            "TessBaseAPISetPageSegMode": (None, [c_void_p, c_int]),
            "TessBaseAPISetImage": (None, [c_void_p, c_char_p, c_int, c_int, c_int, c_int]),
            "TessBaseAPISetSourceResolution": (None, [c_void_p, c_int]),
            "TessBaseAPIRecognize": (c_int, [c_void_p, c_void_p]),
            "TessBaseAPIGetTsvText": (c_void_p, [c_void_p, c_int]),
            "TessBaseAPIClear": (None, [c_void_p]),
            "TessDeleteText": (None, [c_void_p]),
        }
        for name, (returns, arguments) in signatures.items():
            function = getattr(self.lib, name)
            function.restype = returns
            function.argtypes = arguments

        self.handle = self.lib.TessBaseAPICreate()
        data = os.environ.get("OCR_LOOKUP_TESSDATA") or os.environ.get("TESSDATA_PREFIX")
        if self.lib.TessBaseAPIInit2(
            self.handle, os.fsencode(data) if data else None, b"eng", OEM_LSTM_ONLY
        ) != 0:
            self.close()
            raise RuntimeError("Nie udało się załadować angielskiego modelu OCR.")
        self.lib.TessBaseAPISetPageSegMode(self.handle, PSM_SPARSE_TEXT)

    def recognize(self, image):
        darkest, lightest = image.getextrema()
        if darkest == lightest:
            return ""

        width, height = image.size
        pixels = image.tobytes()
        self.lib.TessBaseAPISetImage(self.handle, pixels, width, height, 1, width)
        self.lib.TessBaseAPISetSourceResolution(self.handle, 96)
        try:
            if self.lib.TessBaseAPIRecognize(self.handle, None) != 0:
                raise RuntimeError("Rozpoznawanie obrazu nie powiodło się.")
            text = self.lib.TessBaseAPIGetTsvText(self.handle, 0)
            if text is None:
                raise RuntimeError("Tesseract nie zwrócił wyniku.")
            try:
                return closest_word(string_at(text).decode("utf-8"), width, height)
            finally:
                self.lib.TessDeleteText(text)
        finally:
            self.lib.TessBaseAPIClear(self.handle)

    def close(self):
        self.lib.TessBaseAPIDelete(self.handle)


@lru_cache(maxsize=64)
def definition(word):
    result = subprocess.run(
        ["sdcv", "-n", "-j", "-0", "-1", "--", word],
        capture_output=True,
        timeout=1,
    )
    if result.returncode != 2 or result.stdout.strip() != b"[]":
        result.check_returncode()
    entries = json.loads(result.stdout)
    if not entries:
        return "Brak wyniku w lokalnych słownikach."
    return "\n\n".join(
        f"{entry['word']} · {entry['dict']}\n\n{entry['definition'].strip()}"
        for entry in entries
    )
