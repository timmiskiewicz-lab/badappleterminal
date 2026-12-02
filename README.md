# Bad Apple Terminal

Całe „Bad Apple!!” jako animacja ASCII z muzyką, uruchamiane jedną komendą:

```text
badapple
```

Komenda otwiera **nowe pełnoekranowe okno terminala** i rozpoczyna odtwarzanie.
Pakiet zawiera **6572 klatki, 30 FPS i 219,094 s muzyki**. Działa offline po
zainstalowaniu zależności. Nie pobiera filmu podczas uruchamiania.

**Wyjście: `Q`, `Esc` albo `Ctrl+C`.** Po wyjściu dźwięk jest zatrzymywany,
a odtwarzacz przywraca kursor i ekran terminala.

## Linux — instalacja z GitHuba

Wymagany jest Python 3.10+ i FFmpeg z programem `ffplay`. Dla automatycznego
pełnego ekranu zainstaluj też terminal z listy poniżej. Sam program nie ma
dodatkowych zależności Pythona i nie wymaga `pip` ani `sudo` do instalacji.

Ubuntu / Debian:

```bash
sudo apt update
sudo apt install python3 ffmpeg git xterm
```

Arch / EndeavourOS / Manjaro:

```bash
sudo pacman -S --needed python ffmpeg git xterm
```

Pobierz projekt i zainstaluj:

```bash
git clone https://github.com/timmiskiewicz-lab/badappleterminal.git
cd badappleterminal
bash install.sh
source "$HOME/.local/badapple-activate.sh"
badapple --check
badapple
```

Powyższy adres jest docelowym adresem repozytorium. Jeśli repozytorium nie zostało
jeszcze opublikowane, użyj lokalnego katalogu projektu albo pobierz i rozpakuj
przekazany ZIP; kroki od `bash install.sh` są identyczne.

Instalator zapisuje program w `~/.local/share/badappleterminal`, a komendę
w `~/.local/bin/badapple`. Jeśli `~/.local/bin` nie znajduje się stale w `PATH`,
dodaj poniższą linię do `~/.bashrc` (Bash) albo `~/.zshrc` (Zsh):

```bash
export PATH="$HOME/.local/bin:$PATH"
```

W Fish użyj `fish_add_path ~/.local/bin`.

Pełny ekran obsługują: GNOME Terminal, Konsole, Kitty, Alacritty i XTerm.
Program wybiera pierwszy dostępny w tej kolejności. XTerm działa także przez
XWayland, jeżeli ustawiona jest zmienna `DISPLAY`. GNOME Console (`kgx`) nie
udostępnia odpowiedniej opcji uruchamiania — zainstaluj np. `xterm`.
W konsoli tekstowej Linuksa (`TERM=linux`) odtwarzanie odbywa się bez nowego okna.

## Windows 10 / 11 — PowerShell

Zainstaluj Python, FFmpeg, Git i Windows Terminal (pomiń już dostępne składniki):

```powershell
winget install --id Python.Python.3.13 -e
winget install --id Gyan.FFmpeg -e
winget install --id Git.Git -e
winget install --id Microsoft.WindowsTerminal -e
```

Otwórz ponownie PowerShell, aby odświeżyć `PATH`, potem:

```powershell
git clone https://github.com/timmiskiewicz-lab/badappleterminal.git
cd badappleterminal
powershell -NoProfile -ExecutionPolicy Bypass -File .\install.ps1
```

`ExecutionPolicy Bypass` obowiązuje tylko ten proces instalatora, nie zmienia
stałych ustawień PowerShella. Alternatywnie, bez PowerShellowego instalatora:

```powershell
py -3 scripts\install.py
```

Otwórz nowy terminal i uruchom:

```powershell
badapple --check
badapple
```

Komenda działa zarówno w PowerShellu, jak i `cmd.exe`. Instalacja znajduje się
w `%LOCALAPPDATA%\BadAppleTerminal`; instalator dodaje jej katalog `bin` do
`PATH` użytkownika. Do pełnego ekranu używany jest
[tryb `wt -w new -F` Windows Terminal](https://learn.microsoft.com/en-us/windows/terminal/command-line-arguments).
Sama maksymalizacja okna nie jest traktowana jako pełny ekran.

Identyfikatory pakietów są dostępne w oficjalnym katalogu Microsoft WinGet:
[Python](https://github.com/microsoft/winget-pkgs/tree/master/manifests/p/Python/Python/3/13),
[FFmpeg](https://github.com/microsoft/winget-pkgs/tree/master/manifests/g/Gyan/FFmpeg),
[Windows Terminal](https://github.com/microsoft/winget-pkgs/tree/master/manifests/m/Microsoft/WindowsTerminal).

## Opcje i rozwiązywanie problemów

```bash
badapple --no-fullscreen       # bieżący terminal, także SSH / tmux
badapple --mute                # bez dźwięku
badapple --volume 50           # głośność 0–100
badapple --seconds 5           # krótka próba instalacji
badapple --offset -0.10        # opóźnienie obrazu o 100 ms
badapple --check               # integralność klatek i MP3, obecność ffplay
badapple --help
```

ASCII jest skalowane do rozmiaru okna z zachowaniem proporcji dla czcionki
o szerokości znaku równej połowie jego wysokości. Użyj czcionki monospace.
Zmniejszenie rozmiaru czcionki daje więcej szczegółów. Obraz jest biały na
czarnym tle niezależnie od motywu terminala.

Obraz śledzi pozycję muzyki raportowaną przez
[`ffplay -stats -sync audio`](https://ffmpeg.org/ffplay.html).
Przy spowolnieniu terminala pomijane są przeterminowane klatki, dzięki czemu
obraz nie gromadzi opóźnienia. Zegar jest interpolowany między raportami.
Opóźnienie urządzenia audio, np. słuchawek Bluetooth, można skorygować `--offset`.

Jeśli nowe okno szybko się zamyka, wykonaj `badapple --no-fullscreen`, aby
zobaczyć błąd. Brak `ffplay` oznacza niekompletną instalację FFmpeg lub brak
jego katalogu w `PATH`. `--check` nie sprawdza głośników ani pulpitu; próbą
odtwarzania jest `badapple --seconds 5`.

Na Windowsie musi działać `wt.exe`, a na Linuksie terminal musi mieć dostęp
do sesji graficznej. Przez SSH lub w środowisku bez pulpitu użyj `--no-fullscreen`.

## Ekstrakcja filmu i MP3 / ponowne generowanie ASCII

Gotowe media są w `badapple/assets/`:

| Plik | Zawartość |
| --- | --- |
| `video.mp4` | Pełny obraz bez ścieżki audio; oryginalny kodek AV1 |
| `audio.mp3` | Pełna ścieżka audio, 192 kbit/s, 48 kHz |
| `frames.gz` | 6572 klatki ASCII, po 200 × 75 znaków |
| `manifest.json` | Parametry i sumy kontrolne SHA-256 |

Oryginalny plik pozostaje bez zmian. Do odtworzenia konwersji:

```bash
python3 scripts/prepare_media.py /sciezka/do/BadApple.mp4
```

Na Windowsie:

```powershell
py -3 scripts\prepare_media.py "C:\Videos\BadApple.mp4"
```

Po zmianie mediów ponownie uruchom instalator. Odtwarzacz używa wcześniej
przygotowanych klatek i MP3; nie dekoduje MP4 przy każdym uruchomieniu.
Cały pakiet zajmuje około 13 MB, a odpakowane klatki około 94 MiB RAM.

## Publikacja własnego publicznego repozytorium

Skrypt publikuje kod, instrukcje i wszystkie media z tego katalogu.
Wymaga `git`, [GitHub CLI](https://cli.github.com/) oraz dostępu do sieci.
Najpierw zaloguj się na konto, na którym ma powstać repozytorium:

```bash
gh auth login
python3 scripts/publish_github.py
```

Na Windowsie druga komenda to `py -3 scripts\publish_github.py`.
Domyślna nazwa repozytorium to `badappleterminal`; widoczność jest **publiczna**.
Opcjonalnie: `--owner TWOJ_LOGIN --name INNA_NAZWA`.
Skrypt sprawdza media, kopiuje wyłącznie pliki projektu, tworzy commit w katalogu
tymczasowym i publikuje go. Nie wymaga istniejącego lokalnego `.git`.
Gdy repozytorium już istnieje, przerywa bez zmieniania jego zawartości.

Na Linuksie instalację do `~/.local`, dodanie `PATH` do `~/.bashrc` i publikację
można wykonać jednym skryptem:

```bash
bash finish-linux.sh
```

Jeżeli wysyłanie nie powiedzie się po utworzeniu repozytorium, sprawdź stan na
GitHubie. Ponowne uruchomienie skryptu nie nadpisze istniejącego repozytorium.

## Testy i instalacja przez pip

```bash
python3 -m unittest discover -s tests -v
python3 -m badapple --check
```

Testy obejmują integralność wszystkich klatek, proporcje obrazu, odczyt zegara
dźwięku, instalację w ścieżce ze spacjami oraz, na Linuksie, odtwarzanie w PTY
i przywracanie terminala po wyjściu. Test dźwięku używa wirtualnego urządzenia
SDL i nie potwierdza fizycznego wyjścia audio. Workflow GitHub Actions uruchamia
testy na Linuksie i Windowsie; trzeba go uruchomić po publikacji.

Opcjonalnie można zainstalować pakiet w swoim środowisku Pythona:

```bash
pip install .
```

FFmpeg i emulator terminala nadal są osobnymi zależnościami systemowymi.

## Usuwanie

Linux: usuń `~/.local/share/badappleterminal`, `~/.local/bin/badapple` i
`~/.local/badapple-activate.sh`. Windows: usuń `%LOCALAPPDATA%\BadAppleTerminal`
oraz jego wpis `bin` z `PATH` użytkownika. Usuń też dodaną linię z konfiguracji
powłoki, jeśli nie jest używana przez inne programy.

Kod: [MIT](LICENSE). Informacje o muzyce i animacji: [MEDIA.md](MEDIA.md).
