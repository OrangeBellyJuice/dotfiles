# Fedora and EndeavourOS dotfiles

I use Umbriel and Noctalia on a Fedora desktop and an EndeavourOS laptop.
Both run Fish in Kitty, launch apps with Ulauncher and share a LazyVim
setup for Python, SQL, C and C++. I keep Sway on the laptop as a fallback.

[Appearance](#desktop-appearance) · [Restore a machine](#restore-a-machine) · [Development tools](#development-tools) · [Shortcuts](#shortcuts) · [Refresh snapshots](#refresh-snapshots) · [Checks](#checks)

## Desktop appearance

I use a solid bar, square corners and instant workspace switches on both machines.
The active workspace is ice blue on Fedora and mint on EndeavourOS.

| Fedora desktop · Alpine Blue | EndeavourOS laptop · Titan Nova Tide |
| :--- | :--- |
| [<img src="docs/appearance/fedora-alpine-blue.webp" width="480" alt="Starry sky over dark blue dunes with a blue Noctalia bar">](docs/appearance/fedora-alpine-blue.webp) | [<img src="docs/appearance/endeavour-titan-nova.webp" width="480" alt="A ringed planet over a rocky plain with a mint workspace indicator">](docs/appearance/endeavour-titan-nova.webp) |
| [<img src="docs/appearance/fedora-alpine-blue.svg" width="480" alt="Alpine Blue colours. Surface #061F34, Panel #123651, Primary #83C5FF, Secondary #72DCF7, Tertiary #B2C3FF, Text #E7F5FF">](docs/appearance/fedora-alpine-blue.svg) | [<img src="docs/appearance/endeavour-titan-nova.svg" width="480" alt="Titan Nova Tide colours. Surface #2E333F, Panel #394A4C, Primary #98D5C2, Secondary #BBD1AE, Tertiary #96C8DF, Text #E9F5F2">](docs/appearance/endeavour-titan-nova.svg) |

Open a screenshot or colour strip for the full-size view. [Restore the themes](#restore-the-themes).

## Machine profiles

| Machine | Session configuration | Package inventories | Refreshes shared snapshots |
| --- | --- | --- | --- |
| [Desktop](machines/desktop/profile.toml) · Fedora | [Umbriel](machines/desktop/umbriel/.config/umbriel/config.toml) · [Noctalia](machines/desktop/noctalia/.config/noctalia/config.toml) | [DNF](packages/fedora/dnf.txt) · [Repositories](packages/fedora/repositories.txt) · [Flatpak](packages/fedora/flatpak.txt) | Only with `--include-shared` |
| [Laptop](machines/laptop/profile.toml) · EndeavourOS | [Umbriel](machines/laptop/umbriel/.config/umbriel/config.toml) · [Noctalia](machines/laptop/noctalia/.config/noctalia/config.toml) · [Sway](sway/.config/sway/config) | [Native](packages/endeavour/pacman.txt) · [Foreign](packages/endeavour/foreign.txt) | By default |

**Stow links files from the repository into my home directory.** Editing
a linked file changes the checkout immediately. Each machine has its own
complete Umbriel configuration.

**`dots-refresh` copies settings from the running machine into the repository.**
I restore local settings first. Running a refresh too early on a fresh install
can replace the snapshots I wanted to keep.

## Restore a machine

### 1. Check out the repository and choose packages

Start with Git, GNU Stow and Python 3.11 or newer. The
[Fish function](fish/.config/fish/functions/dots-refresh.fish) expects a
regular clone at `~/dotfiles`. I use SSH with a separate key on each machine.

```sh
git clone git@github.com:OrangeBellyJuice/dotfiles.git ~/dotfiles
cd ~/dotfiles
```

The [shared package list](packages/shared.toml) is maintained by hand.
The [package checker](scripts/shared_packages.py) translates names such as
`fd` on EndeavourOS and `fd-find` on Fedora. Run the list command for the
target distribution, then check the installed packages on that machine.

```sh
python3 scripts/shared_packages.py --list fedora
python3 scripts/shared_packages.py --list endeavouros
python3 scripts/shared_packages.py
```

Use the inventories above to choose additional packages. Check repository
availability and hardware-specific packages before installing. On EndeavourOS
I install Ulauncher from the AUR. On Fedora I use `dbus-tools` for the
`dbus-send` command used by `ulauncher-toggle`.

### 2. Link the shared configuration

From `~/dotfiles`, preview the links. For just the terminal setup, select
`fish git kitty` and skip the Neovim command. I keep Kitty's generated
theme as a regular local file.

```sh
stow -nv --no-folding -t "$HOME" --ignore='current-theme\.conf$' fastfetch fish git kitty luciole
stow -nv -t "$HOME" nvim
```

If Stow reports conflicts, compare the existing files and back up anything
you want to keep. Check `~/.gitconfig` for personal settings before replacing
it. When the preview looks right, apply the links.

```sh
stow -v --no-folding -t "$HOME" --ignore='current-theme\.conf$' fastfetch fish git kitty luciole
stow -v -t "$HOME" nvim
```

The shared packages cover [Fish](fish/.config/fish/config.fish),
[Kitty](kitty/.config/kitty/kitty.conf), [LazyVim](nvim/.config/nvim/),
[Fastfetch](fastfetch/.config/fastfetch/config.jsonc),
[Luciole](luciole/.config/luciole/settings.toml) and [Git](git/.gitconfig).

### 3. Keep Git identity local

The shared Git configuration includes `~/.gitconfig.local`. Set the identity
there so personal details stay out of the shared file. Replace both examples
with your own name and GitHub noreply address.

```sh
touch ~/.gitconfig.local
chmod 600 ~/.gitconfig.local
git config --file ~/.gitconfig.local user.name "Your Name"
git config --file ~/.gitconfig.local user.email "YOUR_GITHUB_NOREPLY_ADDRESS"
git config --show-origin --get user.email
```

I use the [commit template](git/.gitmessage.txt) and Gitleaks for staged
changes. With Git 2.54 or newer, check the configured pre-commit hook with
`git hook list --show-scope pre-commit`.

### 4. Link one Umbriel profile

Install Umbriel, Noctalia and the applications used by the profile first.
In Fish, choose **one** profile. Run `set machine desktop` on Fedora or
`set machine laptop` on EndeavourOS. Then preview the links from the
repository root.

```fish
umbriel config validate -c "$HOME/dotfiles/machines/$machine/umbriel/.config/umbriel/config.toml"
stow -nv --no-folding -d "machines/$machine" -t "$HOME" umbriel
```

Resolve any conflicts before applying the links. If Umbriel already created a
local configuration, compare it with the profile and back it up first.

```fish
stow -v --no-folding -d "machines/$machine" -t "$HOME" umbriel
readlink -f ~/.config/umbriel/config.toml
```

The resolved path should point into the chosen machine's `umbriel` directory.
In a running Umbriel session, check the active settings.

```sh
umbriel msg config-reload
umbriel config get general.autostart
```

The list should include `noctalia`, `kitty` and
`env GDK_BACKEND=x11 ulauncher --hide-window`. I run Ulauncher through
XWayland because its results were clipped under native Wayland. Log out
and back in to test autostart. If the screen is blank, press Super + Enter
to open Kitty and check the link and autostart list again.

On the laptop I also keep [default applications](machines/laptop/xdg/.config/mimeapps.list)
and Sway. Preview those separately and repeat with `-v` in place of `-nv`
to apply them.

```sh
stow -nv --no-folding -d machines/laptop -t "$HOME" xdg
stow -nv --no-folding -t "$HOME" sway
```

### 5. Restore local settings

- **Noctalia** — Compare the machine's filtered export with the live
  configuration. Restore the settings you want and set location, wallpaper
  and monitor names locally. Leave the export outside Stow.
- **Kitty** — I use Tokyo Night Storm and keep Noctalia's Kitty template
  disabled. If the theme snapshot is unavailable, select it with
  `kitten themes`.
- **Ulauncher** — Quit Ulauncher before copying its preferences. The commands
  below preserve existing files. Compare any skipped files manually.
- **System** — Review the selected files under `machines/<profile>/system/etc/`
  individually, particularly greetd and zram. I maintain kernel parameters
  by hand.

```sh
mkdir -p ~/.config/ulauncher ~/.config/kitty ~/Pictures/Wallpaper ~/Pictures/Screenshots
cp -n ulauncher/.config/ulauncher/settings.json ~/.config/ulauncher/
cp -n ulauncher/.config/ulauncher/shortcuts.json ~/.config/ulauncher/
cp -n ulauncher/.config/ulauncher/extensions.json ~/.config/ulauncher/
cp -n kitty/.config/kitty/current-theme.conf ~/.config/kitty/
```

#### Restore the themes

Git stores the palettes. I restore the original wallpapers from a separate
backup. The [screenshots](#desktop-appearance) include the status bar.

| Profile | Noctalia palette | Wallpaper to restore in `~/Pictures/Wallpaper/` |
| --- | --- | --- |
| Fedora desktop | [Alpine Blue](machines/desktop/noctalia/.config/noctalia/palettes/Alpine-Blue.json) | `Night-Desert-by-Daniel-Olah.jpg` |
| EndeavourOS laptop | [Titan Nova Tide](machines/laptop/noctalia/.config/noctalia/palettes/Titan%20Nova%20-%20Tide.json) | `EndeavourOS-Titan_Nova.png` |

With `$machine` set to `desktop` or `laptop` from step 4, run this in Fish.
It copies the selected profile’s palettes and leaves existing files alone.
Fedora also includes [Zorin Ice](machines/desktop/noctalia/.config/noctalia/palettes/Zorin-Ice.json).

```fish
cd ~/dotfiles
set palettes "machines/$machine/noctalia/.config/noctalia/palettes"
mkdir -p ~/.config/noctalia/palettes ~/Pictures/Wallpaper
cp -n "$palettes"/*.json ~/.config/noctalia/palettes/
```

Restore the matching wallpaper from backup. In Noctalia, select the custom
palette and choose the image for each display. Enable **Umbriel** under
**Settings → Templates → Compositors** to apply the colours to window borders.
Noctalia generates `~/.config/umbriel/noctalia.toml` locally. Git ignores it.

### 6. Install the Fedora desktop font and cursor

I use Symbols Nerd Font Mono for icons and Redglass for the pointer.
These files live in my home directory, so the DNF inventory and
`dots-refresh` leave them out. Run the following in Fish on the desktop
with `curl`, `tar`, `zstd` and `fontconfig` installed.

```fish
mkdir -p ~/.local/share/fonts ~/.icons
set assets (mktemp -d)
and curl -fL https://raw.githubusercontent.com/ryanoasis/nerd-fonts/v3.5.1/patched-fonts/NerdFontsSymbolsOnly/SymbolsNerdFontMono-Regular.ttf -o "$assets/SymbolsNerdFontMono-Regular.ttf"
and install -m 644 "$assets/SymbolsNerdFontMono-Regular.ttf" ~/.local/share/fonts/
and fc-cache -f ~/.local/share/fonts
and curl -fL https://archlinux.org/packages/extra/any/xcursor-themes/download/ -o "$assets/cursors.tar.zst"
and tar --zstd -xf "$assets/cursors.tar.zst" -C ~/.icons --strip-components=3 usr/share/icons/redglass
```

Only the Redglass files are extracted from the Arch archive. The
[desktop Umbriel configuration](machines/desktop/umbriel/.config/umbriel/config.toml)
already selects `redglass` at size `24`. In an Umbriel session, reload and
check the active settings.

```fish
fc-match 'Symbols Nerd Font Mono'
umbriel msg config-reload
umbriel config get input.cursor.theme
umbriel config get input.cursor.size
```

## Development tools

The [LazyVim extras](nvim/.config/nvim/lazyvim.json) enable Python, SQL,
clangd and debugging. I check `:Mason` for `clangd`, `codelldb` and
`sqlfluff`. I track Mason and uv tools separately from the system package
inventories. I review `lazyvim.json` and `lazy-lock.json` together when changing
the editor setup.

### Fedora desktop

```fish
cd ~/dotfiles
sudo dnf5 install gcc gcc-c++ make cmake python3-neovim uv moby-engine docker-cli docker-compose
for tool in (cat packages/fedora/uv-tools.txt)
    uv tool install "$tool"
end
fish_add_path (uv tool dir --bin)
```

Restart Neovim and check `:echo exepath('debugpy-adapter')`. The adapter
lives in uv's tool environment. The `python3-neovim` package supplies the
editor's Python provider.

#### Local databases

I run DuckDB directly and keep PostgreSQL 18 in Docker. For a throwaway
session, run `duckdb`. To keep the data, open `duckdb analytics.duckdb`
in a project directory. Upgrade the CLI with `uv tool upgrade duckdb-cli`.

On a fresh Fedora install, run these commands in Fish. Stow manages the
[shortcuts](machines/desktop/local-sql/.config/fish/conf.d/local-postgres.fish).
The [Compose file](machines/desktop/postgres/compose.yaml) is a template.
Compare any existing copy before replacing it.

```fish
cd ~/dotfiles
stow -nv --no-folding -d machines/desktop -t "$HOME" local-sql
and stow -v --no-folding -d machines/desktop -t "$HOME" local-sql
and source ~/.config/fish/conf.d/local-postgres.fish

mkdir -p ~/Projects/local-postgres
cp -n machines/desktop/postgres/compose.yaml ~/Projects/local-postgres/
cd ~/Projects/local-postgres
if not test -e .env
    python3 -c 'import os, secrets; os.umask(0o077); open(".env", "x").write("POSTGRES_PASSWORD=" + secrets.token_hex(32) + "\n")'
end
sudo systemctl disable docker.service docker.socket
sudo docker compose config --quiet
and pgstart
and pgshell -c 'SELECT current_database(), version();'
```

Keep `.env` in the live project. The image uses its password when
initializing an empty volume. Changing the file later does not rotate
the database password. The named volume survives container replacement.
Keep a separate backup of important data and avoid `docker compose down -v`.

| Fish command | What it does |
| --- | --- |
| `pgstart` | Start Docker and wait for PostgreSQL to become healthy. |
| `pgstatus` | Check the container without starting Docker. |
| `pgshell` | Open the container's psql as `postgres` on `analytics`. Exit with `\q`. |
| `pgstop` | Stop PostgreSQL and keep its data. |
| `dockerstop` | Stop Docker and its socket when no containers are running. |

PostgreSQL has networking disabled. In Neovim I can use `:terminal pgshell`
with Fish as the shell. A host-side Dadbod connection needs separate setup.

### EndeavourOS laptop

I install `uv`, `ruff`, `ty` and `python-debugpy` through pacman.
The `gcc` package supplies both `gcc` and `g++`.

### Check the editor

| Language | What I check |
| --- | --- |
| Python | Open a project file and run `:checkhealth vim.lsp`. Look for active `ruff` and `ty` clients. Set a breakpoint and start debugging. |
| C and C++ | Check that `clangd` attaches. For CMake projects, configure a debug build with `-DCMAKE_EXPORT_COMPILE_COMMANDS=ON`. Point CodeLLDB at the compiled executable. |
| SQL | Open Dadbod, choose a connection and start a new query. Run `SELECT 1;` and check `:ConformInfo` for SQLFluff. |

On a machine with the SQLite CLI, run this from a directory containing
`analytics.db`. The connection lasts for that Neovim process.

```sh
env DBUI_URL="sqlite:$PWD/analytics.db" DBUI_NAME="Analytics" nvim query.sql
```

## Shortcuts

I swap Caps Lock and left Ctrl. These shortcuts use the remapped keys.

| Where | Keys | Action |
| --- | --- | --- |
| Umbriel and Sway | `Ctrl + Space` | Toggle Ulauncher |
| Umbriel and Sway | `Super + Enter` | Open Kitty |
| Umbriel and Sway | `Print Screen` | Capture a region |
| Sway | `Super + B` / `Super + V` | Split horizontally / vertically |
| Sway | `Super + Ctrl + L` | Lock the session |
| Sway | `Super + P` | Open the Noctalia display panel |
| Sway | `Shift + Print Screen` | Extract text from a region |
| LazyVim | `Space e` | Toggle the right-hand file explorer |
| LazyVim | `Space r p` | Run the saved Python file with uv |
| LazyVim | `Space d b` / `Space d c` | Toggle a breakpoint / start or continue debugging |
| LazyVim | `Space D` / `Space S` | Toggle Dadbod / execute a query in a Dadbod query buffer |
| LazyVim | `Space w m` | Toggle window zoom |

The Sway display and OCR shortcuts use Noctalia's
`jonilchan/display-manager` and `alexander/screen-toolkit` plugins.
In Ulauncher I use `g`, `so` and `wiki` to search Google, Stack Overflow
and Wikipedia.

## Refresh snapshots

Run the [refresh script](scripts/dots_refresh.py) through Fish on the
configured machine. It needs the Noctalia CLI, read access to the selected
system files and either pacman or DNF5 and Flatpak. It matches the short hostname to exactly one
`machines/*/profile.toml` and verifies the distribution and package manager.
If the profile is wrong, stop and check the hostname and profile first.

```fish
cd ~/dotfiles
dots-refresh --dry-run
```

| Source | What gets refreshed |
| --- | --- |
| Fedora | DNF5 user-installed packages, enabled repository IDs, Flatpak apps with origin and installation, and [uv tool names](packages/fedora/uv-tools.txt) |
| EndeavourOS | Explicitly installed native and foreign packages from pacman |
| Both machines | The active machine's filtered Noctalia export, `/etc/greetd/config.toml` and zram configuration when present |
| Desktop only | `/etc/tmpfiles.d/noctalia-greeter.conf` when present |
| Shared snapshots | Ulauncher settings, shortcuts, extensions and Kitty's `current-theme.conf` |

The Fedora uv list records top-level tool names for reinstalling from the
default index. Review it before installing. Versions, extras, sources and
executable aliases stay out of the list. If uv is missing, the previous
list stays in place. I maintain the PostgreSQL template by hand.

The laptop refreshes shared snapshots by default. On the desktop, preview
an intentional shared update with `dots-refresh --dry-run --include-shared`
and apply it with `dots-refresh --include-shared`. Missing optional files
keep their previous snapshots. The shared package manifest and linked
Umbriel files are maintained separately.

After reviewing the preview, I refresh and inspect the changes.

```fish
dots-refresh
git status --short -uall
git diff
```

The script asks Noctalia to omit credentials, removes location settings,
shortens home paths and validates the export before replacing snapshots.
I adjust Night Light throughout the day. Both profiles leave
`nightlight.temperature_day` and `nightlight.temperature_night` out of
the snapshot and retain the rest of my Night Light settings. Refreshing
does not change the running shell.

I check new files, private URLs and personal paths before publishing.
Stage only the intended paths, then run `git diff --cached --check` and
`git diff --cached`. The script leaves staging, committing and pushing to me.

## Checks

Run these from the repository root. The tests simulate both profiles.
The package check and dry run inspect the current machine.

```sh
python3 -B -m unittest discover -s tests -v
python3 scripts/shared_packages.py
```

In Fish, run `dots-refresh --dry-run` again after a refresh. An unchanged
machine should report that its snapshots are up to date.

---

## In loving memory of Zorin OS 🫡

Zorin, you were my gateway into Linux. I installed you because I wanted
a desktop that just worked.

I now write unit tests for my dotfiles.

When it came time to say goodbye, I backed up 123 GB and verified all
468,276 entries. Only then did I realize I’d forgotten the wallpaper.

So I went back for the mountains.

They’re still on my desktop. I built an entire colour palette around
them and called it **Alpine Blue**.

You served me well, old friend.

*Gone from the SSD. Somehow still my wallpaper.*
