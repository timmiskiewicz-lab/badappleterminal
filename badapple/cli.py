import argparse
import math
import shutil
import signal
import sys
import time
from pathlib import Path

from . import __version__
from .audio import AudioPlayer
from .media import DEFAULT_ASSETS, load_movie, render_frame
from .terminal import CurrentWindowMaximize, Terminal, launch_new_window


def play(metadata, frames, assets, args):
    stride = metadata["width"] * metadata["height"]
    fps, count = metadata["fps"], metadata["frame_count"]
    duration = max(count / fps, metadata["duration"])
    audio = None
    with Terminal() as terminal:
        try:
            if not args.mute:
                audio = AudioPlayer(assets / "audio.mp3", args.volume)
                deadline = time.monotonic() + 10
                while not audio.started.wait(0.02):
                    if terminal.quit_requested():
                        return
                    if audio.process.poll() is not None or time.monotonic() > deadline:
                        raise RuntimeError(audio.error())
            started = time.monotonic()
            last_frame, last_size, ended_at, end_position = -1, None, None, 0.0
            while True:
                now = time.monotonic()
                if terminal.quit_requested() or (args.seconds is not None and now - started >= args.seconds):
                    break
                if audio:
                    code = audio.process.poll()
                    position = audio.position()
                    if code is not None:
                        if code != 0:
                            raise RuntimeError(audio.error())
                        if ended_at is None:
                            ended_at, end_position = now, position
                            if position < duration - 1.0:
                                raise RuntimeError("Dzwiek zakonczyl sie przed koncem animacji.\n" + audio.error())
                        position = end_position + now - ended_at
                else:
                    position = now - started
                if position >= duration:
                    break
                index = min(count - 1, max(0, int((position + args.offset) * fps)))
                size = shutil.get_terminal_size((80, 24))
                if index != last_frame or size != last_size:
                    if size != last_size:
                        sys.stdout.write("\x1b[2J")
                    frame = memoryview(frames)[index * stride:(index + 1) * stride]
                    sys.stdout.write(render_frame(frame, metadata["width"], metadata["height"], *size))
                    sys.stdout.flush()
                    last_frame, last_size = index, size
                time.sleep(0.005)
        finally:
            if audio:
                audio.close()


def main(argv=None):
    parser = argparse.ArgumentParser(description="Bad Apple: pelna animacja ASCII z muzyka. Q / Esc / Ctrl+C: wyjscie.")
    parser.add_argument("--version", action="version", version=__version__)
    window_mode = parser.add_mutually_exclusive_group()
    window_mode.add_argument("--no-maximize", "--no-fullscreen", dest="no_maximize", action="store_true", help="nie maksymalizuj biezacego okna")
    window_mode.add_argument("--new-window", action="store_true", help="otworz osobne zmaksymalizowane okno")
    parser.add_argument("--setup-gnome", action="store_true", help="zainstaluj dodatek maksymalizacji GNOME Wayland")
    parser.add_argument("--mute", action="store_true", help="odtwarzaj bez dzwieku")
    parser.add_argument("--volume", type=int, default=80, help="glosnosc 0-100 (domyslnie 80)")
    parser.add_argument("--offset", type=float, default=0, help="korekta obrazu w sekundach; dodatnia przyspiesza obraz")
    parser.add_argument("--seconds", type=float, help="zakoncz po tylu sekundach (do sprawdzania instalacji)")
    parser.add_argument("--assets", type=Path, default=DEFAULT_ASSETS, help="alternatywny katalog mediow")
    parser.add_argument("--check", action="store_true", help="sprawdz integralnosc animacji i zaleznosci")
    args = parser.parse_args(argv)
    if not 0 <= args.volume <= 100:
        parser.error("--volume musi miescic sie w zakresie 0-100")
    if not math.isfinite(args.offset) or (args.seconds is not None and
                                        (not math.isfinite(args.seconds) or args.seconds <= 0)):
        parser.error("--seconds musi byc dodatnia skonczona liczba; --offset musi byc skonczona liczba")
    assets = args.assets.resolve()
    try:
        if args.setup_gnome:
            from .gnome import install_extension
            install_extension()
            return 0
        metadata, frames = load_movie(assets)
        if not args.mute and not shutil.which("ffplay"):
            raise RuntimeError("Brak ffplay. Zainstaluj FFmpeg wedlug README.md.")
        if args.check:
            print(f"OK: {metadata['frame_count']} klatek, {metadata['fps']:g} FPS, "
                  f"{metadata['duration']:.3f} s; ASCII i MP3: sumy SHA-256 poprawne.")
            print(f"ffplay: {shutil.which('ffplay') or 'brak (tryb --mute)'}")
            return 0
        if args.new_window:
            child_args = ["--assets", str(assets), "--volume", str(args.volume), "--offset", str(args.offset)]
            if args.mute:
                child_args.append("--mute")
            if args.seconds is not None:
                child_args.extend(["--seconds", str(args.seconds)])
            result = launch_new_window(child_args)
            if result is not None:
                return result
        # Ensure terminal and audio cleanup on window closure or termination.
        def interrupted(signum, frame):
            raise KeyboardInterrupt
        for name in ("SIGTERM", "SIGHUP"):
            if hasattr(signal, name):
                signal.signal(getattr(signal, name), interrupted)
        with CurrentWindowMaximize(enabled=not args.no_maximize):
            play(metadata, frames, assets, args)
        return 0
    except KeyboardInterrupt:
        return 130
    except (OSError, ValueError, KeyError, RuntimeError) as error:
        print(f"badapple: {error}", file=sys.stderr)
        return 1
