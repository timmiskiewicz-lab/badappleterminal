#!/usr/bin/env python3
"""Create a NEW public GitHub repository containing the code and bundled media."""

import argparse
import json
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parent.parent
FILES = ["badapple", "scripts", "tests", ".github", ".gitignore", "pyproject.toml",
         "install.sh", "install.ps1", "finish-linux.sh", "README.md", "LICENSE", "MEDIA.md"]


def run(command, **kwargs):
    return subprocess.run(command, check=True, **kwargs)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--owner", help="wlasciciel repozytorium (domyslnie zalogowane konto)")
    parser.add_argument("--name", default="badappleterminal")
    args = parser.parse_args()
    if not re.fullmatch(r"[A-Za-z0-9_.-]+", args.name) or args.name.startswith("-"):
        parser.error("Nieprawidlowa nazwa repozytorium.")
    if not shutil.which("git") or not shutil.which("gh"):
        parser.error("Zainstaluj git i GitHub CLI (gh), a potem wykonaj gh auth login.")
    # Validate the exact media to be published before creating anything remotely.
    import sys
    sys.path.insert(0, str(ROOT))
    from badapple.media import load_movie
    load_movie()
    auth = subprocess.run(["gh", "auth", "status"], capture_output=True, text=True)
    if auth.returncode:
        parser.exit(1, "Brak dzialajacego polaczenia/autoryzacji GitHub. Wykonaj: gh auth login\n" + auth.stderr)
    profile = json.loads(subprocess.check_output(["gh", "api", "user"], text=True))
    owner = args.owner or profile["login"]
    if not re.fullmatch(r"[A-Za-z0-9-]+", owner):
        parser.error("Nieprawidlowy wlasciciel repozytorium.")
    repository = f"{owner}/{args.name}"
    exists = subprocess.run(["gh", "repo", "view", repository, "--json", "url"], capture_output=True, text=True)
    if exists.returncode == 0:
        parser.exit(1, f"Repozytorium {repository} juz istnieje. Nie zmieniono go. Wybierz inna --name.\n")
    with tempfile.TemporaryDirectory(prefix="badapple-publish-") as temp:
        staging = Path(temp)
        for name in FILES:
            source, target = ROOT / name, staging / name
            if source.is_dir():
                shutil.copytree(source, target, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
            else:
                shutil.copy2(source, target)
        readme = staging / "README.md"
        readme.write_text(readme.read_text(encoding="utf-8").replace("timmiskiewicz-lab/badappleterminal", repository), encoding="utf-8")
        run(["git", "init", "-b", "main"], cwd=staging)
        run(["git", "config", "user.name", profile["login"]], cwd=staging)
        run(["git", "config", "user.email", f"{profile['id']}+{profile['login']}@users.noreply.github.com"], cwd=staging)
        run(["git", "config", "credential.https://github.com.helper", "!gh auth git-credential"], cwd=staging)
        run(["git", "add", "--", *FILES], cwd=staging)
        run(["git", "commit", "-m", "Add fullscreen Bad Apple ASCII player with bundled audio and installers"], cwd=staging)
        # A separate staging directory also supports a source tree without a writable .git.
        run(["gh", "repo", "create", repository, "--public", "--description",
             "Bad Apple ASCII + music in a fullscreen terminal. Linux and Windows.",
             "--source", str(staging), "--remote", "origin", "--push"], cwd=staging)
    print(f"Opublikowano: https://github.com/{repository}")


if __name__ == "__main__":
    main()
