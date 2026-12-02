#!/usr/bin/env bash
# Run outside the restricted workspace session to install into ~/.local and publish.
set -euo pipefail
project_root="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
bash "$project_root/install.sh"
export PATH="$HOME/.local/bin:$PATH"
path_line='export PATH="$HOME/.local/bin:$PATH" # badappleterminal'
if ! grep -Fq '# badappleterminal' "$HOME/.bashrc" 2>/dev/null; then
    printf '\n%s\n' "$path_line" >> "$HOME/.bashrc"
fi
badapple --check
if ! command -v gh >/dev/null; then
    echo "Zainstalowano lokalnie. Do publikacji zainstaluj GitHub CLI (gh), potem uruchom skrypt ponownie."
    exit 1
fi
if ! gh auth status >/dev/null 2>&1; then
    gh auth login --hostname github.com --git-protocol https --web --scopes workflow
fi
python3 "$project_root/scripts/publish_github.py" "$@"
echo 'Gotowe. Otworz nowy terminal albo wykonaj: source "$HOME/.local/badapple-activate.sh"'
echo 'Komenda uruchamiajaca: badapple'
