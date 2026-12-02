import subprocess
import tempfile
from pathlib import Path
import unittest
from unittest.mock import patch

from scripts import publish_github


def git(directory, *arguments):
    return subprocess.run(["git", *arguments], cwd=directory, check=True,
                          capture_output=True, text=True).stdout.strip()


class PublicationTests(unittest.TestCase):
    def test_empty_repo_then_fast_forward_update_preserves_history_and_other_files(self):
        def quiet_run(command, **kwargs):
            kwargs.setdefault("capture_output", True)
            return subprocess.run(command, check=True, **kwargs)
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            source, remote = root / "source", root / "remote.git"
            source.mkdir()
            (source / "README.md").write_text("Bad Apple Terminal\n")
            (source / "player.py").write_text("version = 1\n")
            git(root, "init", "--bare", str(remote))
            profile = {"login": "example", "id": 123}
            with patch.object(publish_github, "ROOT", source), \
                 patch.object(publish_github, "FILES", ["README.md", "player.py"]), \
                 patch.object(publish_github, "run", side_effect=quiet_run):
                first = root / "first"
                first.mkdir()
                self.assertTrue(publish_github.stage_project(first, "example/test", profile, str(remote)))
                git(first, "push", "origin", "main")
                original = git(first, "rev-parse", "HEAD")
                (first / "user-notes.txt").write_text("Keep my notes.\n")
                git(first, "add", "user-notes.txt")
                git(first, "commit", "-m", "Add user notes")
                git(first, "push", "origin", "main")
                before_update = git(remote, "rev-parse", "refs/heads/main")
                refused = root / "refused"
                refused.mkdir()
                with self.assertRaisesRegex(RuntimeError, "--update"):
                    publish_github.stage_project(refused, "example/test", profile, str(remote))
                self.assertEqual(git(remote, "rev-parse", "refs/heads/main"), before_update)
                (source / "player.py").write_text("version = 2\n")
                second = root / "second"
                second.mkdir()
                self.assertTrue(publish_github.stage_project(second, "example/test", profile, str(remote), update=True))
                self.assertEqual((second / "user-notes.txt").read_text(), "Keep my notes.\n")
                git(second, "push", "origin", "main")
                git(remote, "merge-base", "--is-ancestor", original, "main")
                self.assertEqual(git(remote, "show", "main:player.py"), "version = 2")
                third = root / "third"
                third.mkdir()
                self.assertFalse(publish_github.stage_project(third, "example/test", profile, str(remote), update=True))


if __name__ == "__main__":
    unittest.main()
