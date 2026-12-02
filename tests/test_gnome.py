import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from badapple import gnome


class GnomeTests(unittest.TestCase):
    def test_title_restored_when_extension_missing(self):
        output = io.StringIO()
        with patch("badapple.gnome.shutil.which", return_value="/bin/gdbus"), \
             patch("badapple.gnome.command", return_value=None), \
             patch("badapple.gnome.sys.stdout", output):
            self.assertFalse(gnome.maximize_terminal())
        self.assertTrue(output.getvalue().startswith("\x1b[22;2t\x1b]2;Bad Apple "))
        self.assertTrue(output.getvalue().endswith("\x1b[23;2t"))

    def test_only_tagged_window_requested_and_title_restored(self):
        with patch("badapple.gnome.shutil.which", return_value="/bin/gdbus"), \
             patch("badapple.gnome.command", side_effect=["(false,)", "(true,)"]) as command, \
             patch("badapple.gnome.sys.stdout", io.StringIO()) as output:
            self.assertTrue(gnome.maximize_terminal())
        token = command.call_args.args[0][-1]
        self.assertIn(token, output.getvalue())
        self.assertEqual(command.call_count, 2)
        self.assertTrue(output.getvalue().endswith("\x1b[23;2t"))

    @unittest.skipUnless(os.name == "posix", "GNOME installer")
    def test_installer_preserves_other_extensions(self):
        calls = []
        def command(args):
            calls.append(args)
            if args[:2] == ["gnome-shell", "--version"]:
                return "GNOME Shell 51.1"
            if args[:2] == ["gsettings", "get"]:
                return "['other@example.org']" if args[-1] == "enabled-extensions" else "false"
            return ""
        with tempfile.TemporaryDirectory() as temp, \
             patch.dict(os.environ, {"XDG_DATA_HOME": temp}), \
             patch("badapple.gnome.shutil.which", return_value="/bin/gnome-extensions"), \
             patch("badapple.gnome.command", side_effect=command), \
             patch("badapple.gnome.sys.stdout", io.StringIO()):
            gnome.install_extension()
            extension = Path(temp) / "gnome-shell" / "extensions" / gnome.EXTENSION_UUID
            self.assertTrue((extension / "extension.js").is_file())
            self.assertTrue((extension / "window.js").is_file())
        change = next(args for args in calls if args[:2] == ["gsettings", "set"])
        self.assertEqual(json.loads(change[-1]), ["other@example.org", gnome.EXTENSION_UUID])

    @unittest.skipUnless(shutil.which("gjs"), "GJS not installed")
    def test_extension_window_selection(self):
        result = subprocess.run(["gjs", "-m", str(Path(__file__).with_name("test_extension.js"))],
                                capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)


if __name__ == "__main__":
    unittest.main()
