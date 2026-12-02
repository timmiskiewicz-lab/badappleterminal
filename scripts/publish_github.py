#!/usr/bin/env python3
"""Publish the complete project to a new, empty, or explicitly updated GitHub repository."""

import argparse
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parent.parent
FILES = ["badapple", "scripts", "tests", ".github", ".gitignore", "pyproject.toml",
         "install.sh", "install.ps1", "finish-linux.sh", "README.md", "LICENSE", "MEDIA.md"]


def run(command, **kwargs):
    return subprocess.run(command, check=True, **kwargs)


def stage_project(staging, repository, profile, remote_url=None, branch="main", update=False):
    """Prepare a normal descendant commit; preserve remote history and unrelated files."""
    run(["git", "init", "-b", branch], cwd=staging, capture_output=True)
    run(["git", "config", "user.name", profile["login"]], cwd=staging)
    run(["git", "config", "user.email", f"{profile['id']}+{profile['login']}@users.noreply.github.com"], cwd=staging)
    run(["git", "config", "credential.https://github.com.helper", ""], cwd=staging)
    run(["git", "config", "--add", "credential.https://github.com.helper", "!gh auth git-credential"], cwd=staging)
    if remote_url:
        run(["git", "remote", "add", "origin", remote_url], cwd=staging)
        heads = run(["git", "ls-remote", "--heads", "origin"], cwd=staging, capture_output=True, text=True).stdout
        if heads.strip():
            if not update:
                raise RuntimeError(f"Repozytorium {repository} ma juz commity. Aby je zaktualizowac, dodaj --update.")
            run(["git", "fetch", "--depth", "1", "origin", branch], cwd=staging)
            run(["git", "checkout", "-B", branch, "FETCH_HEAD"], cwd=staging)
    for name in FILES:
        source, target = ROOT / name, staging / name
        if source.is_dir():
            shutil.copytree(source, target, dirs_exist_ok=True,
                            ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
        else:
            shutil.copy2(source, target)
    readme = staging / "README.md"
    readme.write_text(readme.read_text(encoding="utf-8").replace("timmiskiewicz-lab/badappleterminal", repository), encoding="utf-8")
    run(["git", "add", "--", *FILES], cwd=staging)
    changed = subprocess.run(["git", "diff", "--cached", "--quiet"], cwd=staging)
    if changed.returncode not in (0, 1):
        raise RuntimeError("Nie mozna sprawdzic przygotowanego commita.")
    if changed.returncode == 1:
        run(["git", "commit", "-m", "Play Bad Apple in the current maximized terminal with bundled media"], cwd=staging)
    return changed.returncode == 1


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--owner", help="wlasciciel repozytorium (domyslnie zalogowane konto)")
    parser.add_argument("--name", default="badappleterminal")
    parser.add_argument("--update", action="store_true", help="zaktualizuj tez repozytorium, ktore ma juz commity")
    args = parser.parse_args()
    if not re.fullmatch(r"[A-Za-z0-9_.-]+", args.name) or args.name.startswith("-"):
        parser.error("Nieprawidlowa nazwa repozytorium.")
    if not shutil.which("git") or not shutil.which("gh"):
        parser.error("Zainstaluj git i GitHub CLI (gh), a potem wykonaj gh auth login.")
    sys.path.insert(0, str(ROOT))
    from badapple.media import load_movie
    load_movie()
    auth = subprocess.run(["gh", "auth", "status", "--hostname", "github.com"], capture_output=True, text=True)
    if auth.returncode:
        parser.exit(1, "Brak dzialajacego polaczenia/autoryzacji GitHub. Wykonaj: gh auth login\n" + auth.stderr)
    profile = json.loads(subprocess.check_output(["gh", "api", "--hostname", "github.com", "user"], text=True))
    owner = args.owner or profile["login"]
    if not re.fullmatch(r"[A-Za-z0-9-]+", owner):
        parser.error("Nieprawidlowy wlasciciel repozytorium.")
    repository = f"{owner}/{args.name}"
    response = subprocess.run(["gh", "api", "--hostname", "github.com", f"repos/{repository}"], capture_output=True, text=True)
    if response.returncode == 0:
        info = json.loads(response.stdout)
    elif "HTTP 404" in response.stderr:
        info = None
    else:
        parser.exit(1, "Nie mozna sprawdzic repozytorium:\n" + response.stderr)
    (ROOT / "dist").mkdir(exist_ok=True)
    staging = Path(tempfile.mkdtemp(prefix="publish-", dir=ROOT / "dist"))
    remote_url = f"https://github.com/{repository}.git"
    branch = info.get("default_branch", "main") if info else "main"
    try:
        stage_project(staging, repository, profile, remote_url if info else None, branch, args.update)
        if info is None:
            run(["gh", "repo", "create", repository, "--public", "--description",
                 "Bad Apple ASCII and music in the current maximized terminal. Linux and Windows."])
            run(["git", "remote", "add", "origin", remote_url], cwd=staging)
        # Explicit HTTPS avoids accidentally selecting an unconfigured SSH transport.
        run(["git", "push", "-u", "origin", f"HEAD:refs/heads/{branch}"], cwd=staging)
    except (subprocess.CalledProcessError, RuntimeError) as error:
        print(f"Publikacja nie powiodla sie: {error}", file=sys.stderr)
        print(f"Zachowano przygotowane pliki i commit w: {staging}", file=sys.stderr)
        print("Popraw problem z polaczeniem lub uprawnieniami i uruchom skrypt ponownie z --update.", file=sys.stderr)
        return 1
    shutil.rmtree(staging)
    print(f"Opublikowano: https://github.com/{repository}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
