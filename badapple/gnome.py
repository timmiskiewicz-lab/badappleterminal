"""GNOME Wayland integration, scoped to the terminal tagged by this process."""

import ast
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import time
import uuid

EXTENSION_UUID = "badapple-maximize@badappleterminal"
EXTENSION_FILES = Path(__file__).with_name("gnome_extension")
OBJECT_PATH = "/org/gnome/Shell/Extensions/BadAppleTerminal"


def command(arguments):
    try:
        result = subprocess.run(arguments, capture_output=True, text=True, timeout=2)
    except (OSError, subprocess.TimeoutExpired):
        return None
    return result.stdout if result.returncode == 0 else None


def maximize_terminal():
    if not shutil.which("gdbus"):
        return False
    token = "Bad Apple " + uuid.uuid4().hex
    # VTE maintains a title stack; restore the shell's title even if D-Bus fails.
    sys.stdout.write(f"\x1b[22;2t\x1b]2;{token}\x07")
    sys.stdout.flush()
    try:
        for _ in range(10):
            result = command([
                "gdbus", "call", "--session", "--dest", "org.gnome.Shell",
                "--object-path", OBJECT_PATH, "--method",
                "org.gnome.Shell.Extensions.BadAppleTerminal.Maximize", token,
            ])
            if result is None:
                return False
            if result.strip() == "(true,)":
                return True
            time.sleep(0.03)  # The terminal may not have processed its new title yet.
        return False
    finally:
        sys.stdout.write("\x1b[23;2t")
        sys.stdout.flush()


def install_extension():
    if sys.platform != "linux" or not shutil.which("gnome-extensions"):
        raise RuntimeError("Dodatek wymaga GNOME Shell i polecenia gnome-extensions.")
    version = command(["gnome-shell", "--version"]) or ""
    match = re.search(r"(\d+)\.", version)
    metadata = json.loads((EXTENSION_FILES / "metadata.json").read_text())
    if not match or match.group(1) not in metadata["shell-version"]:
        raise RuntimeError("Dodatek obsluguje GNOME Shell 45-51.")
    data_home = Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local" / "share"))
    destination = data_home / "gnome-shell" / "extensions" / EXTENSION_UUID
    destination.mkdir(parents=True, exist_ok=True)
    for name in ("metadata.json", "extension.js", "window.js"):
        shutil.copy2(EXTENSION_FILES / name, destination / name)
    # Preserve all other enabled extensions. GNOME may discover a new extension
    # only at the next login, so record the preference before asking it to enable.
    existing = command(["gsettings", "get", "org.gnome.shell", "enabled-extensions"])
    if existing is None:
        raise RuntimeError(f"Pliki dodatku sa w {destination}, ale brak dostepu do ustawien GNOME. "
                           f"Po ponownym zalogowaniu wykonaj: gnome-extensions enable {EXTENSION_UUID}")
    enabled = ast.literal_eval(existing.strip().removeprefix("@as "))
    if not isinstance(enabled, list) or not all(isinstance(item, str) for item in enabled):
        raise RuntimeError("Nie rozpoznano ustawienia enabled-extensions; pozostawiono je bez zmian.")
    if EXTENSION_UUID not in enabled:
        enabled.append(EXTENSION_UUID)
        if command(["gsettings", "set", "org.gnome.shell", "enabled-extensions", json.dumps(enabled)]) is None:
            raise RuntimeError("Nie udalo sie zapisac ustawienia dodatku GNOME.")
    command(["gnome-extensions", "enable", EXTENSION_UUID])
    print(f"Dodatek maksymalizacji GNOME: {destination}")
    print("Po pierwszej instalacji lub aktualizacji dodatku wyloguj sie i zaloguj ponownie.")
    print("Potem zwykle badapple automatycznie zmaksymalizuje ten sam terminal.")
    if (command(["gsettings", "get", "org.gnome.shell", "disable-user-extensions"]) or "").strip() == "true":
        print("Dodatki uzytkownika sa wylaczone w GNOME. Wlacz je w aplikacji Rozszerzenia.")
