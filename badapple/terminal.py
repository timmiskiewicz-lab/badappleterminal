"""Current-window maximization and reversible terminal state management."""

import os
from pathlib import Path
import re
import select
import shutil
import subprocess
import sys


def _window_command(arguments):
    """Window integration is optional; a missing desktop must not spawn another terminal."""
    try:
        result = subprocess.run(arguments, capture_output=True, text=True, timeout=1)
    except (OSError, subprocess.TimeoutExpired):
        return None
    return result.stdout if result.returncode == 0 else None


def _ancestor_pids():
    result = set()
    pid = os.getpid()
    while pid > 1 and pid not in result:
        result.add(pid)
        try:
            status = Path(f"/proc/{pid}/status").read_text()
            pid = int(re.search(r"^PPid:\s+(\d+)", status, re.MULTILINE).group(1))
        except (OSError, AttributeError, ValueError):
            break
    return result


def _terminal_window():
    """Prefer the terminal's own XID; never resize an unrelated focused app."""
    window = os.environ.get("WINDOWID", "")
    if re.fullmatch(r"(?:0x[0-9a-fA-F]+|[0-9]+)", window) and int(window, 16 if window.startswith("0x") else 10):
        return window
    active = _window_command(["xprop", "-root", "_NET_ACTIVE_WINDOW"]) or ""
    match = re.search(r"0x[0-9a-fA-F]+", active)
    if not match or int(match.group(), 16) == 0:
        return None
    window = match.group()
    owner = _window_command(["xprop", "-id", window, "_NET_WM_PID"]) or ""
    match = re.search(r"=\s*(\d+)", owner)
    if match and int(match.group(1)) in _ancestor_pids():
        return window
    return None


class CurrentWindowMaximize:
    """Maximize this terminal with decorations; leave it maximized after playback."""

    def __init__(self, enabled=True):
        self.enabled = enabled

    def __enter__(self):
        if not self.enabled or not sys.stdout.isatty():
            return self
        if any(os.environ.get(key) for key in ("SSH_CONNECTION", "SSH_TTY", "TMUX", "STY")):
            return self
        if os.name == "nt":
            from .windows import maximize_console
            if maximize_console():
                return self
        else:
            if os.environ.get("TERM") == "linux":
                return self
            if os.environ.get("WAYLAND_DISPLAY") and "GNOME" in os.environ.get("XDG_CURRENT_DESKTOP", "").upper():
                from .gnome import maximize_terminal
                if maximize_terminal():
                    return self
            if os.environ.get("DISPLAY") and shutil.which("wmctrl") and shutil.which("xprop"):
                window = _terminal_window()
                state = _window_command(["xprop", "-id", window, "_NET_WM_STATE"]) if window else None
                if state is not None:
                    if "_NET_WM_STATE_FULLSCREEN" in state:
                        if _window_command(["wmctrl", "-ir", window, "-b", "remove,fullscreen"]) is None:
                            return self
                    if ("_NET_WM_STATE_MAXIMIZED_VERT" in state and
                            "_NET_WM_STATE_MAXIMIZED_HORZ" in state):
                        return self
                    if _window_command(["wmctrl", "-ir", window, "-b", "add,maximized_vert,maximized_horz"]) is not None:
                        return self
        hint = "Zmaksymalizuj okno przyciskiem na pasku tytulu."
        if os.environ.get("WAYLAND_DISPLAY") and "GNOME" in os.environ.get("XDG_CURRENT_DESKTOP", "").upper():
            hint = "Dla automatycznej maksymalizacji wykonaj badapple --setup-gnome i zaloguj sie ponownie."
        print(f"badapple: odtwarzanie w tym oknie. {hint}", file=sys.stderr)
        return self

    def __exit__(self, *_):
        pass


def new_window_command(arguments):
    child = [sys.executable, "-u", str(Path(__file__).with_name("__main__.py")),
             *arguments]
    if os.name == "nt":
        wt = shutil.which("wt.exe") or shutil.which("wt")
        if not wt:
            raise RuntimeError("Nowe okno wymaga Windows Terminal (wt.exe). Zobacz README.md.")
        return [wt, "-w", "new", "-M", "new-tab", "--title", "Bad Apple ASCII", *child]
    if not (os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY")):
        if os.environ.get("TERM") == "linux" and sys.stdout.isatty():
            return None  # The Linux virtual console already occupies the screen.
        raise RuntimeError("Brak pulpitu graficznego. Przez SSH uzyj: badapple --no-maximize")
    candidates = [
        ("gnome-terminal", ["--wait", "--maximize", "--title=Bad Apple ASCII", "--"]),
        ("konsole", ["--nofork", "-e"]),
        ("kitty", ["--start-as", "maximized", "--title", "Bad Apple ASCII"]),
        ("alacritty", ["--option", "window.startup_mode=\"Maximized\"", "-e"]),
        ("xterm", ["-maximized", "-fa", "Monospace", "-fs", "10",
                   "-bg", "black", "-fg", "white", "-T", "Bad Apple ASCII", "-e"]),
    ]
    for executable, options in candidates:
        if executable == "xterm" and not os.environ.get("DISPLAY"):
            continue
        path = shutil.which(executable)
        if path:
            return [path, *options, *child]
    raise RuntimeError("Brak emulatora do nowego okna. Uruchom samo badapple w biezacym terminalu.")


def launch_new_window(arguments):
    command = new_window_command(arguments)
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
