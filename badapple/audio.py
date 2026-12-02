"""Follow ffplay's reported audio clock instead of timing a separate video loop."""

import collections
import os
import re
import shutil
import subprocess
import threading
import time

CLOCK = re.compile(rb"(?:^|\r)\s*(-?\d+(?:\.\d+)?)\s+M-A:")


def parse_clock(line):
    # Some builds prefix status lines with an ANSI erase-line sequence.
    line = re.sub(rb"\x1b\[[0-9;]*[A-Za-z]", b"", line)
    match = CLOCK.search(line)
    return float(match.group(1)) if match else None


class AudioPlayer:
    def __init__(self, path, volume=80):
        executable = shutil.which("ffplay")
        if not executable:
            raise RuntimeError("Brak ffplay. Zainstaluj FFmpeg wedlug README.md.")
        environment = dict(os.environ, AV_LOG_FORCE_NOCOLOR="1", LC_ALL="C")
        self._lock = threading.Lock()
        self._sample = None
        self._errors = collections.deque(maxlen=12)
        self.started = threading.Event()
        self.process = subprocess.Popen(
            [executable, "-nodisp", "-autoexit", "-vn", "-stats", "-sync", "audio",
             "-hide_banner", "-loglevel", "info", "-volume", str(volume), str(path)],
            stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE,
            bufsize=0, env=environment,
            creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0,
        )
        self._thread = threading.Thread(target=self._read_clock, daemon=True)
        self._thread.start()

    def _read_clock(self):
        pending = bytearray()
        while True:
            chunk = self.process.stderr.read(1)
            if not chunk:
                break
            if chunk in (b"\r", b"\n"):
                line = bytes(pending)
                pending.clear()
                position = parse_clock(line)
                if position is not None:
                    with self._lock:
                        self._sample = (position, time.monotonic())
                    self.started.set()
                elif line.strip():
                    self._errors.append(line.decode("utf-8", errors="replace"))
            elif len(pending) < 8192:
                pending.extend(chunk)

    def position(self):
        with self._lock:
            sample = self._sample
        if sample is None:
            return None
        position, received = sample
        age = time.monotonic() - received
        if age > 2 and self.process.poll() is None:
            raise RuntimeError("ffplay przestal raportowac zegar dzwieku.")
        # Extrapolate between reports, but don't run ahead if audio stalls.
        return max(0.0, position + min(age, 0.15))

    def error(self):
        return "\n".join(self._errors) or "ffplay nie uruchomil odtwarzania dzwieku."

    def close(self):
        if self.process.poll() is None:
            self.process.terminate()
            try:
                self.process.wait(timeout=3)
            except subprocess.TimeoutExpired:
                self.process.kill()
                self.process.wait()
        self._thread.join(timeout=2)
        self.process.stderr.close()
