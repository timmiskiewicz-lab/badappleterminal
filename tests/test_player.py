import gzip
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from unittest.mock import patch

from badapple.audio import AudioPlayer, parse_clock
from badapple.media import DEFAULT_ASSETS, fit_size, load_movie, render_frame
from badapple.cli import main
from badapple.terminal import CurrentWindowMaximize, _terminal_window, new_window_command

ROOT = Path(__file__).resolve().parent.parent


class MediaTests(unittest.TestCase):
    def test_entire_movie_matches_manifest(self):
        metadata, frames = load_movie()
        self.assertEqual(len(frames), metadata["width"] * metadata["height"] * 6572)
        self.assertEqual(metadata["frame_count"], 6572)
        self.assertEqual(metadata["fps"], 30)
        self.assertGreater(metadata["duration"], 219)
        self.assertGreater(len(set(frames)), 5)
        self.assertNotEqual(frames[0:15000], frames[3000 * 15000:3001 * 15000])
        digest = hashlib.sha256((DEFAULT_ASSETS / "video.mp4").read_bytes()).hexdigest()
        self.assertEqual(digest, metadata["sha256"]["video.mp4"])

    def test_corruption_rejected(self):
        with tempfile.TemporaryDirectory() as temporary:
            target = Path(temporary)
            shutil.copy2(DEFAULT_ASSETS / "manifest.json", target)
            (target / "frames.gz").write_bytes(b"corrupt")
            with self.assertRaisesRegex(ValueError, "frames.gz"):
                load_movie(target)

    def test_truncated_frame_stream_rejected_even_with_matching_hash(self):
        with tempfile.TemporaryDirectory() as temporary:
            target = Path(temporary)
            packed = gzip.compress(b" @")
            (target / "frames.gz").write_bytes(packed)
            (target / "audio.mp3").write_bytes(b"audio")
            metadata = {"format": "badapple-ascii-v1", "width": 2, "height": 2,
                        "frame_count": 1, "fps": 30, "sha256": {
                            "frames.gz": hashlib.sha256(packed).hexdigest(),
                            "audio.mp3": hashlib.sha256(b"audio").hexdigest()}}
            (target / "manifest.json").write_text(json.dumps(metadata))
            with self.assertRaisesRegex(ValueError, "klatki"):
                load_movie(target)

    def test_resize_preserves_aspect_and_avoids_autowrap(self):
        for columns, rows in [(80, 24), (200, 80), (20, 100), (1, 1)]:
            width, height = fit_size(columns, rows, 200, 75)
            self.assertLessEqual(width, max(1, columns - 1))
            self.assertLessEqual(height, rows)
            self.assertGreaterEqual(width, 1)
            self.assertGreaterEqual(height, 1)
            if width > 10:
                self.assertLess(abs(width / height - 200 / 75), 0.4)
        rendered = render_frame(b"@ " * 4, 4, 2, 5, 2)
        self.assertEqual(rendered, "\x1b[1;1H@ @ \x1b[2;1H@ @ ")


class AudioTests(unittest.TestCase):
    def test_ffplay_clock_parsing(self):
        self.assertEqual(parse_clock(b"  12.35 M-A: -0.000 fd= 0 aq=0KB"), 12.35)
        self.assertEqual(parse_clock(b"\x1b[2K\r -0.03 M-A: 0.000"), -0.03)
        self.assertIsNone(parse_clock(b"  nan : 0.00 aq=0"))
        self.assertIsNone(parse_clock(b"Duration: 00:03:39.09, bitrate: 192 kb/s"))

    @unittest.skipUnless(shutil.which("ffplay"), "ffplay not installed")
    def test_real_audio_clock_and_process_cleanup(self):
        with patch.dict(os.environ, {"SDL_AUDIODRIVER": "dummy"}):
            audio = AudioPlayer(DEFAULT_ASSETS / "audio.mp3")
        try:
            self.assertTrue(audio.started.wait(10), audio.error())
            before = audio.position()
            time.sleep(0.3)
            self.assertGreater(audio.position(), before + 0.10)
        finally:
            audio.close()
        self.assertIsNotNone(audio.process.poll())


class LauncherTests(unittest.TestCase):
    def test_default_playback_uses_current_terminal(self):
        with patch("badapple.cli.load_movie", return_value=({}, b"")), \
             patch("badapple.cli.CurrentWindowMaximize"), \
             patch("badapple.cli.play") as play, \
             patch("badapple.cli.launch_new_window") as launch:
            self.assertEqual(main(["--mute"]), 0)
        play.assert_called_once()
        launch.assert_not_called()

    def test_new_window_requires_explicit_option(self):
        with patch("badapple.cli.load_movie", return_value=({}, b"")), \
             patch("badapple.cli.play") as play, \
             patch("badapple.cli.launch_new_window", return_value=0) as launch:
            self.assertEqual(main(["--mute", "--new-window"]), 0)
        launch.assert_called_once()
        play.assert_not_called()

    @unittest.skipIf(os.name == "nt", "Linux launcher")
    def test_linux_maximized_window_and_argument_boundaries(self):
        with patch.dict(os.environ, {"DISPLAY": ":test"}), patch(
            "badapple.terminal.shutil.which", side_effect=lambda name: "/bin/xterm" if name == "xterm" else None
        ):
            command = new_window_command(["--assets", "/path with spaces/assets"])
        self.assertIn("-maximized", command)
        self.assertNotIn("-fullscreen", command)
        self.assertNotIn("--new-window", command)
        self.assertEqual(command[-1], "/path with spaces/assets")

    @unittest.skipUnless(os.name == "nt", "Windows launcher")
    def test_windows_requests_new_maximized_window(self):
        with patch("badapple.terminal.shutil.which", return_value=r"C:\Windows\wt.exe"):
            command = new_window_command(["--mute"])
        self.assertEqual(command[1:5], ["-w", "new", "-M", "new-tab"])
        self.assertNotIn("--new-window", command)

    @unittest.skipUnless(shutil.which("ffplay"), "ffplay not installed")
    def test_installation_runs_from_a_path_with_spaces(self):
        with tempfile.TemporaryDirectory(prefix="badapple test Zażółć ") as temporary:
            prefix = Path(temporary) / "installed app"
            installed = subprocess.run([sys.executable, str(ROOT / "scripts" / "install.py"),
                                        "--prefix", str(prefix), "--no-path"], capture_output=True, text=True)
            self.assertEqual(installed.returncode, 0, installed.stderr)
            launcher = prefix / "bin" / ("badapple.cmd" if os.name == "nt" else "badapple")
            command = [str(launcher), "--check"]
            if os.name == "nt":
                command = ["cmd.exe", "/d", "/c", *command]
            result = subprocess.run(command, cwd=temporary, capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("6572", result.stdout)


@unittest.skipIf(os.name == "nt", "X11 window integration")
class CurrentWindowTests(unittest.TestCase):
    def test_existing_maximization_is_preserved(self):
        with patch.dict(os.environ, {"DISPLAY": ":test", "WINDOWID": "123"}, clear=True), \
             patch("badapple.terminal.sys.stdout.isatty", return_value=True), \
             patch("badapple.terminal.shutil.which", return_value="/bin/tool"), \
             patch("badapple.terminal._window_command", return_value="_NET_WM_STATE_MAXIMIZED_VERT, _NET_WM_STATE_MAXIMIZED_HORZ") as run:
            with CurrentWindowMaximize():
                pass
        self.assertEqual(run.call_count, 1)
        self.assertEqual(run.call_args.args[0], ["xprop", "-id", "123", "_NET_WM_STATE"])

    def test_same_window_stays_maximized_even_on_playback_error(self):
        calls = []
        def run(arguments):
            calls.append(arguments)
            return "_NET_WM_STATE(ATOM) = " if arguments[0] == "xprop" else ""
        with patch.dict(os.environ, {"DISPLAY": ":test", "WINDOWID": "123"}, clear=True), \
             patch("badapple.terminal.sys.stdout.isatty", return_value=True), \
             patch("badapple.terminal.shutil.which", return_value="/bin/tool"), \
             patch("badapple.terminal._window_command", side_effect=run):
            with self.assertRaises(RuntimeError):
                with CurrentWindowMaximize():
                    os.environ["WINDOWID"] = "999"  # Focus/context changes must not retarget cleanup.
                    raise RuntimeError("playback error")
        self.assertEqual(calls[-1], ["wmctrl", "-ir", "123", "-b", "add,maximized_vert,maximized_horz"])
        self.assertEqual(len(calls), 2)

    def test_unrelated_focused_app_is_not_targeted(self):
        with patch.dict(os.environ, {}, clear=True), \
             patch("badapple.terminal._window_command", side_effect=[
                 "_NET_ACTIVE_WINDOW(WINDOW): window id # 0xabc", "_NET_WM_PID(CARDINAL) = 99999"]), \
             patch("badapple.terminal._ancestor_pids", return_value={1, 200, 201}):
            self.assertIsNone(_terminal_window())

    def test_no_maximize_option_does_not_change_window(self):
        with patch("badapple.terminal._window_command") as run:
            with CurrentWindowMaximize(enabled=False):
                pass
        run.assert_not_called()


@unittest.skipIf(os.name == "nt", "POSIX PTY tests")
class TerminalIntegrationTests(unittest.TestCase):
    def run_in_pty(self, arguments, quit_key=None, audio_driver="dummy", default_window=False):
        import pty
        import select
        import termios
        master, slave = pty.openpty()
        before = termios.tcgetattr(slave)
        environment = dict(os.environ, SDL_AUDIODRIVER=audio_driver)
        if default_window:
            for name in ("DISPLAY", "WAYLAND_DISPLAY", "WINDOWID"):
                environment.pop(name, None)
        window_arguments = [] if default_window else ["--no-fullscreen"]
        process = subprocess.Popen([sys.executable, "-m", "badapple", *window_arguments, *arguments],
                                   cwd=ROOT, stdin=slave, stdout=slave, stderr=slave,
                                   env=environment)
        output = bytearray()
        deadline = time.monotonic() + 15
        sent = False
        try:
            while process.poll() is None and time.monotonic() < deadline:
                if select.select([master], [], [], 0.05)[0]:
                    output.extend(os.read(master, 65536))
                if quit_key and b"\x1b[?25l" in output and not sent:
                    os.write(master, quit_key)
                    sent = True
            self.assertIsNotNone(process.poll(), "player did not terminate")
            while select.select([master], [], [], 0)[0]:
                output.extend(os.read(master, 65536))
            self.assertEqual(before, termios.tcgetattr(slave), "terminal attributes were not restored")
            self.assertIn(b"\x1b[?25h\x1b[?1049l", output)
            return process.returncode, bytes(output)
        finally:
            if process.poll() is None:
                process.kill()
            process.wait()
            os.close(master)
            os.close(slave)

    def test_timed_playback_restores_terminal(self):
        code, output = self.run_in_pty(["--mute", "--seconds", "0.3"])
        self.assertEqual(code, 0, output[-1000:])

    def test_default_playback_stays_in_original_pty_without_a_desktop(self):
        code, output = self.run_in_pty(["--mute", "--seconds", "0.2"], default_window=True)
        self.assertEqual(code, 0, output[-1000:])
        self.assertIn(b"\x1b[1;", output)

    def test_q_stops_playback(self):
        code, output = self.run_in_pty(["--mute"], quit_key=b"q")
        self.assertEqual(code, 0, output[-1000:])

    @unittest.skipUnless(shutil.which("ffplay"), "ffplay not installed")
    def test_audio_and_ascii_together(self):
        code, output = self.run_in_pty(["--seconds", "0.5"])
        self.assertEqual(code, 0, output[-1000:])
        self.assertIn(b"\x1b[1;", output)

    @unittest.skipUnless(all(shutil.which(x) for x in ("ffmpeg", "ffprobe", "ffplay")), "FFmpeg tools not installed")
    def test_conversion_and_natural_end_of_movie(self):
        # A complete short movie exercises EOF without assuming that SDL's
        # dummy audio device consumes samples at exactly wall-clock speed.
        with tempfile.TemporaryDirectory() as temporary:
            source = Path(temporary) / "source.mp4"
            assets = Path(temporary) / "assets"
            subprocess.run([
                "ffmpeg", "-v", "error", "-f", "lavfi", "-i",
                "color=c=white:size=64x48:rate=30:duration=1.2",
                "-f", "lavfi", "-i", "sine=frequency=440:sample_rate=48000:duration=1.2",
                "-shortest", "-c:v", "mpeg4", "-c:a", "aac", str(source),
            ], check=True, capture_output=True)
            subprocess.run([
                sys.executable, str(ROOT / "scripts" / "prepare_media.py"),
                str(source), "--output", str(assets),
            ], check=True, capture_output=True)
            metadata, _ = load_movie(assets)
            self.assertEqual(metadata["frame_count"], 36)
            code, output = self.run_in_pty(["--assets", str(assets)])
            self.assertEqual(code, 0, output[-1000:])

    @unittest.skipUnless(shutil.which("ffplay"), "ffplay not installed")
    def test_audio_failure_restores_terminal(self):
        code, output = self.run_in_pty(["--seconds", "0.5"], audio_driver="does-not-exist")
        self.assertEqual(code, 1, output[-1000:])
        self.assertIn(b"badapple:", output)


if __name__ == "__main__":
    unittest.main()
