"""Read and validate the bundled, pre-rendered ASCII movie."""

import gzip
import hashlib
import json
from pathlib import Path

DEFAULT_ASSETS = Path(__file__).resolve().parent / "assets"


def load_movie(directory=DEFAULT_ASSETS):
    directory = Path(directory)
    metadata = json.loads((directory / "manifest.json").read_text(encoding="utf-8"))
    if metadata.get("format") != "badapple-ascii-v1":
        raise ValueError("Nieznany format animacji.")
    for key in ("width", "height", "frame_count"):
        if type(metadata.get(key)) is not int or metadata[key] <= 0:
            raise ValueError(f"Nieprawidlowa wartosc: {key}")
    if not 1 <= metadata.get("fps", 0) <= 120:
        raise ValueError("Nieprawidlowy FPS.")
    expected = metadata["width"] * metadata["height"] * metadata["frame_count"]
    if expected > 512 * 1024 * 1024:
        raise ValueError("Animacja jest zbyt duza (limit: 512 MiB).")
    for name in ("frames.gz", "audio.mp3"):
        if hashlib.sha256((directory / name).read_bytes()).hexdigest() != metadata["sha256"][name]:
            raise ValueError(f"Uszkodzony plik: {name}")
    with gzip.open(directory / "frames.gz", "rb") as handle:
        frames = handle.read(expected + 1)
    if len(frames) != expected or any(c < 32 or c > 126 for c in set(frames)):
        raise ValueError("Uszkodzone klatki ASCII.")
    return metadata, frames


def fit_size(columns, lines, source_width, source_height):
    """Leave one column unused to avoid terminal autowrap/scrolling."""
    available_width, available_height = max(1, columns - 1), max(1, lines)
    ratio = source_width / source_height
    width = min(available_width, max(1, round(available_height * ratio)))
    height = min(available_height, max(1, round(width / ratio)))
    return width, height


def render_frame(frame, source_width, source_height, columns, lines):
    width, height = fit_size(columns, lines, source_width, source_height)
    left = max(0, (columns - width) // 2)
    top = max(0, (lines - height) // 2)
    xs = [min(source_width - 1, x * source_width // width) for x in range(width)]
    rows = []
    for y in range(height):
        offset = min(source_height - 1, y * source_height // height) * source_width
        row = bytes(frame[offset + x] for x in xs).decode("ascii")
        rows.append(f"\x1b[{top + y + 1};{left + 1}H{row}")
    return "".join(rows)
