#!/usr/bin/env python3
"""Install the bundled application without pip, administrator rights or downloads."""

import argparse
import os
from pathlib import Path
import shlex
import shutil
import sys

ROOT = Path(__file__).resolve().parent.parent


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--prefix", type=Path, help="alternatywny katalog instalacji")
    parser.add_argument("--no-path", action="store_true", help="Windows: nie zmieniaj PATH uzytkownika")
    parser.add_argument("--skip-gnome-extension", action="store_true", help="pomin dodatek GNOME Wayland")
    args = parser.parse_args()
    if sys.version_info < (3, 10):
        parser.error("Wymagany Python 3.10 lub nowszy.")
    sys.path.insert(0, str(ROOT))
    from badapple.media import load_movie
    metadata, _ = load_movie()
    if not shutil.which("ffplay"):
        parser.error("Brak ffplay. Najpierw zainstaluj FFmpeg; instrukcja w README.md.")
    windows = os.name == "nt"
    default = Path(os.environ.get("LOCALAPPDATA", Path.home())) / "BadAppleTerminal" if windows else Path.home() / ".local"
    prefix = (args.prefix or default).expanduser().resolve()
    destination = prefix / "app" if windows else prefix / "share" / "badappleterminal"
    if destination == ROOT or ROOT.is_relative_to(destination):
        parser.error("Katalog instalacji nie moze zawierac katalogu zrodlowego.")
    binary = prefix / "bin"
    destination.mkdir(parents=True, exist_ok=True)
    binary.mkdir(parents=True, exist_ok=True)
    shutil.copytree(ROOT / "badapple", destination / "badapple", dirs_exist_ok=True,
                    ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
    for name in ("README.md", "LICENSE", "MEDIA.md"):
        shutil.copy2(ROOT / name, destination / name)
    entry = destination / "badapple" / "__main__.py"
    if windows:
        launcher = binary / "badapple.cmd"
        # Keep the CMD shim ASCII. The UTF-8 BOM lets Windows PowerShell read
        # paths containing Polish or other Unicode characters on any code page.
        launcher.write_text('@echo off\npowershell.exe -NoProfile -ExecutionPolicy Bypass '
                            '-File "%~dp0badapple-run.ps1" %*\nexit /b %errorlevel%\n', encoding="ascii")
        python_literal = sys.executable.replace("'", "''")
        entry_literal = str(entry).replace("'", "''")
        (binary / "badapple-run.ps1").write_text(
            f"& '{python_literal}' '{entry_literal}' @args\nexit $LASTEXITCODE\n", encoding="utf-8-sig")
        if not args.no_path:
            import winreg
            with winreg.CreateKey(winreg.HKEY_CURRENT_USER, "Environment") as key:
                try:
                    previous, kind = winreg.QueryValueEx(key, "Path")
                except FileNotFoundError:
                    previous, kind = "", winreg.REG_EXPAND_SZ
                if str(binary).casefold() not in [p.rstrip("\\").casefold() for p in previous.split(";")]:
                    winreg.SetValueEx(key, "Path", 0, kind, previous.rstrip(";") + ";" + str(binary))
            # Inform Explorer and other applications that the user environment changed.
            import ctypes
            from ctypes import wintypes
            notify = ctypes.WinDLL("user32", use_last_error=True).SendMessageTimeoutW
            notify.argtypes = [wintypes.HWND, wintypes.UINT, ctypes.c_size_t,
                               wintypes.LPCWSTR, wintypes.UINT, wintypes.UINT,
                               ctypes.POINTER(ctypes.c_size_t)]
            notify.restype = ctypes.c_ssize_t
            result = ctypes.c_size_t()
            notify(0xFFFF, 0x001A, 0, "Environment", 2, 2000, ctypes.byref(result))
        print(f"Zainstalowano: {launcher}. Otworz nowy terminal i wpisz: badapple")
    else:
        launcher = binary / "badapple"
        launcher.write_text("#!/bin/sh\nexec " + shlex.quote(sys.executable) + " " + shlex.quote(str(entry)) + ' "$@"\n', encoding="utf-8")
        launcher.chmod(0o755)
        activation = prefix / "badapple-activate.sh"
        activation.write_text("export PATH=" + shlex.quote(str(binary)) + ':"$PATH"\n', encoding="utf-8")
        print(f"Zainstalowano: {launcher}")
        print(f"W obecnym terminalu wykonaj: source {shlex.quote(str(activation))}")
    print(f"Media w pakiecie: {metadata['frame_count']} klatek i pelna sciezka MP3.")
    if (not windows and not args.prefix and not args.skip_gnome_extension and
            os.environ.get("WAYLAND_DISPLAY") and
            "GNOME" in os.environ.get("XDG_CURRENT_DESKTOP", "").upper()):
        from badapple.gnome import install_extension
        try:
            install_extension()
        except (OSError, RuntimeError, ValueError) as error:
            print(f"Odtwarzacz zainstalowany. Dodatek GNOME: {error}", file=sys.stderr)
            print("Aby ponowic instalacje dodatku: badapple --setup-gnome", file=sys.stderr)


if __name__ == "__main__":
    main()
