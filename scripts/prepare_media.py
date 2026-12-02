#!/usr/bin/env python3
"""Extract silent MP4, MP3 and every ASCII frame from a local source video."""

import argparse
import gzip
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parent.parent
RAMP = b" .:-=+*#%@"


def run(arguments):
    subprocess.run(arguments, check=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("--output", type=Path, default=ROOT / "badapple" / "assets")
    parser.add_argument("--width", type=int, default=200)
    parser.add_argument("--fps", type=int, default=30)
    args = parser.parse_args()
    if not args.source.is_file():
        parser.error(f"Nie ma pliku: {args.source}")
    if not 16 <= args.width <= 320 or not 1 <= args.fps <= 60:
        parser.error("Szerokosc: 16-320; FPS: 1-60.")
    if not shutil.which("ffmpeg") or not shutil.which("ffprobe"):
        parser.error("Wymagane: ffmpeg i ffprobe.")
    probe = json.loads(subprocess.check_output([
        "ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(args.source)
    ]))
    video = next((s for s in probe["streams"] if s["codec_type"] == "video"), None)
    if not video or not any(s["codec_type"] == "audio" for s in probe["streams"]):
        parser.error("Plik musi zawierac obraz i dzwiek.")
    sar = video.get("sample_aspect_ratio", "1:1")
    num, den = (int(x) for x in sar.split(":")) if ":" in sar else (1, 1)
    aspect = video["width"] / video["height"] * (num / den if num and den else 1)
    height = max(1, round(args.width / aspect / 2))
    args.output.mkdir(parents=True, exist_ok=True)
    common = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-nostdin", "-y", "-i", str(args.source.resolve())]
    with tempfile.TemporaryDirectory(prefix="prepare-", dir=args.output.parent) as temp:
        output = Path(temp)
        run([*common, "-map", "0:v:0", "-an", "-c:v", "copy", str(output / "video.mp4")])
        run([*common, "-map", "0:a:0", "-vn", "-af", "asetpts=PTS-STARTPTS",
             "-c:a", "libmp3lame", "-b:a", "192k", "-ar", "48000", str(output / "audio.mp3")])
        lookup = bytes(RAMP[pixel * (len(RAMP) - 1) // 255] for pixel in range(256))
        frame_size, count = args.width * height, 0
        with tempfile.TemporaryFile() as errors:
            process = subprocess.Popen([
                *common, "-map", "0:v:0", "-an", "-vf",
                f"setpts=PTS-STARTPTS,fps={args.fps},scale={args.width}:{height}:flags=area",
                "-pix_fmt", "gray", "-f", "rawvideo", "pipe:1",
            ], stdout=subprocess.PIPE, stderr=errors)
            try:
                with (output / "frames.gz").open("wb") as raw:
                    with gzip.GzipFile(filename="", mode="wb", fileobj=raw, mtime=0, compresslevel=9) as frames:
                        while True:
                            pixels = process.stdout.read(frame_size)
                            if not pixels:
                                break
                            if len(pixels) != frame_size:
                                raise RuntimeError("Niepelna klatka z FFmpeg.")
                            frames.write(pixels.translate(lookup))
                            count += 1
                code = process.wait()
                if code:
                    errors.seek(0)
                    raise RuntimeError(errors.read().decode("utf-8", errors="replace"))
            finally:
                if process.poll() is None:
                    process.kill()
                    process.wait()
                process.stdout.close()
        if count == 0:
            raise RuntimeError("FFmpeg nie wygenerowal zadnych klatek.")
        metadata = {
            "format": "badapple-ascii-v1", "width": args.width, "height": height,
            "fps": args.fps, "frame_count": count,
            "duration": max(float(probe["format"]["duration"]), count / args.fps),
            "image_aspect": aspect, "character_aspect": 0.5, "ramp": RAMP.decode(),
            "source_sha256": hashlib.sha256(args.source.read_bytes()).hexdigest(),
            "sha256": {name: hashlib.sha256((output / name).read_bytes()).hexdigest()
                       for name in ("frames.gz", "audio.mp3", "video.mp4")},
        }
        (output / "manifest.json").write_text(json.dumps(metadata, indent=2) + "\n", encoding="utf-8")
        for name in ("video.mp4", "audio.mp3", "frames.gz", "manifest.json"):
            (output / name).replace(args.output / name)
    print(f"Gotowe: {count} klatek {args.width}x{height}, {args.fps} FPS; MP3 + MP4 w {args.output}")


if __name__ == "__main__":
    main()
