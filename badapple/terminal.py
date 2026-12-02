"""Fullscreen launchers and reversible terminal state management."""

import os
from pathlib import Path
import select
import shutil
import subprocess
import sys


def fullscreen_command(arguments):
    child = [sys.executable, "-u", str(Path(__file__).with_name("__main__.py")),
             "--no-fullscreen", *arguments]
    if os.name == "nt":
        wt = shutil.which("wt.exe") or shutil.which("wt")
        if not wt:
            raise RuntimeError("Pelny ekran wymaga Windows Terminal (wt.exe). Zobacz README.md.")
        return [wt, "-w", "new", "-F", "new-tab", "--title", "Bad Apple ASCII", *child]
    if not (os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY")):
        if os.environ.get("TERM") == "linux" and sys.stdout.isatty():
            return None  # The Linux virtual console already occupies the screen.
        raise RuntimeError("Brak pulpitu graficznego. Przez SSH uzyj: badapple --no-fullscreen")
    candidates = [
        ("gnome-terminal", ["--wait", "--full-screen", "--title=Bad Apple ASCII", "--"]),
        ("konsole", ["--nofork", "--fullscreen", "-e"]),
        ("kitty", ["--start-as", "fullscreen", "--title", "Bad Apple ASCII"]),
        ("alacritty", ["--option", "window.startup_mode=\"Fullscreen\"", "-e"]),
        ("xterm", ["-fullscreen", "-fa", "Monospace", "-fs", "10",
                   "-bg", "black", "-fg", "white", "-T", "Bad Apple ASCII", "-e"]),
    ]
    for executable, options in candidates:
        if executable == "xterm" and not os.environ.get("DISPLAY"):
            continue
        path = shutil.which(executable)
        if path:
            return [path, *options, *child]
    raise RuntimeError("Brak terminala z obsluga fullscreen. Zainstaluj xterm lub uzyj --no-fullscreen.")


def launch_fullscreen(arguments):
    command = fullscreen_command(arguments)
    if command is None:
        return None
    return subprocess.call(command)


class Terminal:
    def __enter__(self):
        if not sys.stdout.isatty() or not sys.stdin.isatty():
            raise RuntimeError("Uruchom badapple w interaktywnym terminalu (bez przekierowania wyjscia).")
        self._restore = None
        try:
            if os.name == "nt":
                import ctypes
                from ctypes import wintypes
                kernel = ctypes.WinDLL("kernel32", use_last_error=True)
                kernel.GetStdHandle.argtypes = [wintypes.DWORD]
                kernel.GetStdHandle.restype = wintypes.HANDLE
                kernel.GetConsoleMode.argtypes = [wintypes.HANDLE, ctypes.POINTER(wintypes.DWORD)]
                kernel.SetConsoleMode.argtypes = [wintypes.HANDLE, wintypes.DWORD]
                handle = kernel.GetStdHandle(-11 & 0xFFFFFFFF)
                previous = wintypes.DWORD()
                if not kernel.GetConsoleMode(handle, ctypes.byref(previous)):
                    raise RuntimeError("Nie mozna odczytac trybu konsoli Windows.")
                if not kernel.SetConsoleMode(handle, previous.value | 4):
                    raise RuntimeError("Terminal nie obsluguje sekwencji ANSI.")
                self._restore = lambda: kernel.SetConsoleMode(handle, previous.value)
            else:
                import termios
                import tty
                fd = sys.stdin.fileno()
                previous = termios.tcgetattr(fd)
                self._restore = lambda: termios.tcsetattr(fd, termios.TCSADRAIN, previous)
                tty.setcbreak(fd)
            sys.stdout.write("\x1b[?1049h\x1b[?25l\x1b[0m\x1b[97;40m\x1b[2J\x1b[H")
            sys.stdout.flush()
        except BaseException:
            self.__exit__(None, None, None)
            raise
        return self

    def quit_requested(self):
        if os.name == "nt":
            import msvcrt
            while msvcrt.kbhit():
                if msvcrt.getwch() in ("q", "Q", "\x1b", "\x03"):
                    return True
        else:
            while select.select([sys.stdin], [], [], 0)[0]:
                if os.read(sys.stdin.fileno(), 1) in (b"q", b"Q", b"\x1b", b"\x03", b""):
                    return True
        return False

    def __exit__(self, *_):
        try:
            sys.stdout.write("\x1b[0m\x1b[?25h\x1b[?1049l")
            sys.stdout.flush()
        finally:
            if self._restore:
                self._restore()
