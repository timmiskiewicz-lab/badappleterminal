# Bad Apple Terminal

Całe „Bad Apple!!” jako animacja ASCII z muzyką, uruchamiane jedną komendą:

```text
badapple
```

Komenda odtwarza animację **w bieżącym oknie terminala, na tym samym monitorze**.
Automatycznie **maksymalizuje to okno z ramkami i paskiem tytułu**.
Na GNOME Wayland wymaga dołączonego dodatku opisanego poniżej.
Osobne okno otwiera się wyłącznie po podaniu `--new-window`.
Pakiet zawiera **6572 klatki, 30 FPS i 219,094 s muzyki**. Działa offline po
zainstalowaniu zależności. Nie pobiera filmu podczas uruchamiania.

**Wyjście: `Q`, `Esc` albo `Ctrl+C`.** Po wyjściu dźwięk jest zatrzymywany,
a odtwarzacz przywraca kursor i ekran terminala.

## Linux — instalacja z GitHuba

Wymagany jest Python 3.10+ i FFmpeg z programem `ffplay`. Dla automatycznego
maksymalizowania bieżącego okna w X11 zainstaluj także `wmctrl` i `xprop`. Sam program nie ma
dodatkowych zależności Pythona i nie wymaga `pip` ani `sudo` do instalacji.

Ubuntu / Debian:

```bash
sudo apt update
sudo apt install python3 ffmpeg git wmctrl x11-utils
```

Arch / EndeavourOS / Manjaro:

```bash
sudo pacman -S --needed python ffmpeg git wmctrl xorg-xprop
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

W X11 program używa identyfikatora bieżącego terminala i `wmctrl`, aby włączyć
maksymalizację w pionie i poziomie. Okno pozostaje zmaksymalizowane po zakończeniu
animacji. Program nie przenosi go między monitorami ani nie ukrywa dekoracji.

### GNOME Console / GNOME Terminal na Waylandzie

Na GNOME Shell 45–51 zwykłe `bash install.sh` instaluje także mały dodatek
**Bad Apple — maximize terminal**. Po pierwszej instalacji lub aktualizacji
dodatku **wyloguj się i zaloguj ponownie**. Następnie wystarczy `badapple`:
terminal sam się zmaksymalizuje na swoim monitorze i zacznie animację.

Jeśli wcześniej zainstalowano odtwarzacz bez dodatku, doinstaluj go:

```bash
badapple --setup-gnome
```

Dodatek trafia do `~/.local/share/gnome-shell/extensions/badapple-maximize@badappleterminal`.
Odtwarzacz na chwilę oznacza tytuł swojego okna losowym identyfikatorem, a dodatek
maksymalizuje wyłącznie terminal z pasującym oznaczeniem. Potem przywracany jest
tytuł. Nie używa `org.gnome.Shell.Eval` i nie zmienia ustawień innych dodatków.
GNOME ładuje nowy kod dodatków przy restarcie powłoki; na Waylandzie wymaga to
[ponownego zalogowania](https://gjs.guide/extensions/development/debugging.html#restarting-gnome-shell).

Jeśli dodatki użytkownika są globalnie wyłączone, włącz je w aplikacji
Rozszerzenia. Ręczne włączenie tego dodatku:

```bash
gnome-extensions enable badapple-maximize@badappleterminal
```

Instalacja z własnym `--prefix` nie zmienia ustawień pulpitu. W tym wariancie
uruchom osobno `badapple --setup-gnome`. Opcja instalatora
`--skip-gnome-extension` pozwala pominąć dodatek. Na innych pulpitach Waylanda
bez dostępnego mechanizmu sterowania oknami program zachowuje bieżący rozmiar
i wyświetla informację. Przez SSH i w tmux/screen również nie zmienia rozmiaru.

Opcja `--new-window` otwiera osobne zmaksymalizowane okno. Tylko w tym opcjonalnym
trybie monitor wybiera pulpit.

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
`PATH` użytkownika. Animacja działa w bieżącym oknie, które program maksymalizuje
przez [Windows API](https://learn.microsoft.com/en-us/windows/win32/api/winuser/nf-winuser-showwindowasync).
Ramki i pasek tytułu pozostają widoczne. Program identyfikuje własną konsolę;
w Windows Terminal chwilowo oznacza tytuł aktywnej karty losowym identyfikatorem.
Jeśli profil Windows Terminal blokuje zmiany tytułu (`suppressApplicationTitle`),
wyłącz tę opcję albo zmaksymalizuj okno ręcznie. Program nie wysyła globalnych klawiszy.
Opcjonalne `badapple --new-window` korzysta z
[trybu `wt -w new -M`](https://learn.microsoft.com/en-us/windows/terminal/command-line-arguments)
i otwiera osobne okno.

Identyfikatory pakietów są dostępne w oficjalnym katalogu Microsoft WinGet:
[Python](https://github.com/microsoft/winget-pkgs/tree/master/manifests/p/Python/Python/3/13),
[FFmpeg](https://github.com/microsoft/winget-pkgs/tree/master/manifests/g/Gyan/FFmpeg),
[Windows Terminal](https://github.com/microsoft/winget-pkgs/tree/master/manifests/m/Microsoft/WindowsTerminal).

## Opcje i rozwiązywanie problemów

```bash
badapple --no-maximize         # bieżące okno bez zmieniania jego rozmiaru
badapple --new-window          # opcjonalne osobne zmaksymalizowane okno
badapple --setup-gnome         # dodatek do automatycznej maksymalizacji GNOME Wayland
badapple --mute                # bez dźwięku
badapple --volume 50           # głośność 0–100
badapple --seconds 5           # krótka próba instalacji
badapple --offset -0.10        # opóźnienie obrazu o 100 ms
badapple --check               # integralność klatek i MP3, obecność ffplay
badapple --help
```

Stare `--no-fullscreen` pozostaje aliasem `--no-maximize`.

ASCII jest skalowane do rozmiaru okna z zachowaniem proporcji dla czcionki
o szerokości znaku równej połowie jego wysokości. Użyj czcionki monospace.
Zmniejszenie rozmiaru czcionki daje więcej szczegółów. Obraz jest biały na
czarnym tle niezależnie od motywu terminala.

Obraz śledzi pozycję muzyki raportowaną przez
[`ffplay -stats -sync audio`](https://ffmpeg.org/ffplay.html).
Przy spowolnieniu terminala pomijane są przeterminowane klatki, dzięki czemu
obraz nie gromadzi opóźnienia. Zegar jest interpolowany między raportami.
Opóźnienie urządzenia audio, np. słuchawek Bluetooth, można skorygować `--offset`.

Jeśli okno uruchomione przez `--new-window` szybko się zamyka, wykonaj zwykłe
`badapple`, aby zobaczyć błąd w bieżącym terminalu. Brak `ffplay` oznacza niekompletną instalację FFmpeg lub brak
jego katalogu w `PATH`. `--check` nie sprawdza głośników ani pulpitu; próbą
odtwarzania jest `badapple --seconds 5`.

Tylko opcja `--new-window` wymaga `wt.exe` na Windowsie albo dodatkowego
emulatora terminala z dostępem do sesji graficznej na Linuksie.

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
gh auth login --hostname github.com --git-protocol https --scopes workflow
python3 scripts/publish_github.py --update
```

Na Windowsie druga komenda to `py -3 scripts\publish_github.py`.
Domyślna nazwa repozytorium to `badappleterminal`; nowo tworzone repo jest **publiczne**.
Opcjonalnie: `--owner TWOJ_LOGIN --name INNA_NAZWA`.
Skrypt sprawdza media i publikuje kod, instrukcje, dodatek GNOME oraz wszystkie
klatki i MP3. Obsługuje trzy przypadki:

- repozytorium nie istnieje — tworzy publiczne repozytorium i wysyła pliki;
- repozytorium istnieje, ale jest puste — wgrywa pierwszy commit;
- repozytorium ma już commity — `--update` pobiera jego historię i dodaje zwykły
  następny commit, zachowując pliki spoza projektu. Bez `--update` skrypt przerywa.

Publikacja używa HTTPS i zalogowanego GitHub CLI. Nie wymaga lokalnego `.git`
i nie wykonuje wymuszonego wysyłania (`force push`). Istniejące prywatne repozytorium
zachowuje swoją widoczność. Jeżeli GitHub odrzuci zmianę workflow z powodu zakresu
tokena, wykonaj `gh auth refresh -h github.com -s workflow` i ponów publikację.

Na Linuksie instalację do `~/.local`, dodanie `PATH` do `~/.bashrc` i publikację
można wykonać jednym skryptem:

```bash
bash finish-linux.sh --update
```

Jeśli publikacja się nie powiedzie, przygotowane pliki i commit pozostają
w podanym katalogu `dist/publish-*`. Po poprawieniu połączenia lub autoryzacji
uruchom ten sam skrypt z `--update` ponownie.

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

GNOME: wyłącz dodatek poleceniem
`gnome-extensions disable badapple-maximize@badappleterminal`, a potem usuń jego
katalog z `~/.local/share/gnome-shell/extensions/`.

Linux: usuń `~/.local/share/badappleterminal`, `~/.local/bin/badapple` i
`~/.local/badapple-activate.sh`. Windows: usuń `%LOCALAPPDATA%\BadAppleTerminal`
oraz jego wpis `bin` z `PATH` użytkownika. Usuń też dodaną linię z konfiguracji
powłoki, jeśli nie jest używana przez inne programy.

Kod: [MIT](LICENSE). Informacje o muzyce i animacji: [MEDIA.md](MEDIA.md).
