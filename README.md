# EndeavourOS dotfiles

My Sway and Noctalia setup for a Lenovo Yoga C940. I launch apps with
Ulauncher, use Fish in Kitty and work in LazyVim. I use Python and SQL
for data work, C for learning and C++ for competitive programming.

[Shortcuts](#shortcuts) · [Restore a machine](#restore-a-machine) · [Refresh snapshots](#refresh-snapshots)

## Where things live

GNU Stow links the following packages into my home directory. Editing a
linked file changes the copy in this repository.

| Package | What I use it for |
| --- | --- |
| [sway](sway/.config/sway/config) | Window management, keyboard shortcuts, Ulauncher startup and the Redglass cursor |
| [kitty](kitty/.config/kitty/kitty.conf) | Terminal settings and the Tokyo Night Storm theme |
| [fish](fish/.config/fish/config.fish) | File listings with eza, previews with bat, navigation with zoxide and fuzzy search with fzf |
| [nvim](nvim/.config/nvim/) | LazyVim, a right-hand file explorer, Python tooling, C and C++ with clangd, and SQL with Dadbod |
| [git](git/.gitmessage.txt) | Commit message template |
| [fastfetch](fastfetch/.config/fastfetch/config.jsonc) | System information in the terminal |
| [luciole](luciole/.config/luciole/settings.toml) | File manager preferences |
| [xdg](xdg/.config/mimeapps.list) | Default applications |

I manage these files **outside Stow**.

- [noctalia](noctalia/.config/noctalia/config.toml) holds a filtered export of my desktop settings.
- `ulauncher/.config/ulauncher/` holds snapshots of preferences, shortcuts and extension settings.
- [packages](packages/) lists explicitly installed packages.
- [system](system/etc/) holds selected system settings.

## Shortcuts

I swap Caps Lock and left Ctrl in Sway. The shortcuts below use the
remapped keys.

| Where | Keys | Action |
| --- | --- | --- |
| Sway | `Ctrl` + `Space` | Toggle Ulauncher |
| Sway | `Super` + `Enter` | Open Kitty |
| Sway | `Super` + `B` | Split the focused window horizontally for side-by-side windows |
| Sway | `Super` + `V` | Split the focused window vertically to open the next window below it |
| Sway | `Super` + `P` | Open the Noctalia display panel |
| Sway | `Super` + `Ctrl` + `L` | Lock the session |
| Sway | `Print Screen` | Capture a region |
| Sway | `Shift` + `Print Screen` | Extract text from a region |
| LazyVim | `Space e` | Toggle the file explorer on the right |
| LazyVim | `Space r p` | Run the saved Python file with uv |
| LazyVim | `Space d b` | Toggle a breakpoint |
| LazyVim | `Space d c` | Start or continue debugging |
| LazyVim | `Space D` | Open the database interface |

In Ulauncher, I type `g youtube` to search Google in my default browser.
The other search keywords are `so` for Stack Overflow and `wiki` for Wikipedia.

### Development tools

I install uv, Ruff, ty and debugpy through pacman. In a Python buffer,
`Ctrl-S` saves and formats with Ruff. I use ty for type checking and
debugpy for breakpoints.

For C and C++, LazyVim's `lang.clangd` extra provides editor support.
On EndeavourOS, the `gcc` package supplies both `gcc` and `g++`. I compile
single-file programs from Fish.

## Restore a machine

Start with Git and GNU Stow on EndeavourOS.
The [refresh function](fish/.config/fish/functions/dots-refresh.fish)
expects the checkout at `~/dotfiles`.

```sh
git clone https://github.com/OrangeBellyJuice/dotfiles.git ~/dotfiles
cd ~/dotfiles
```

For a checkout with push access over SSH, use
`git@github.com:OrangeBellyJuice/dotfiles.git` as the clone URL.

### 1. Choose packages and preview the links

Use the [native](packages/pacman.txt) and [foreign](packages/foreign.txt)
package lists to choose what to install. For this desktop, install
`ulauncher` from the AUR and `xcursor-themes` for the Redglass cursor.

Preview the links for the packages you want. For just the terminal setup,
use `fish git kitty` at the end of both Stow commands.

```sh
stow --simulate --verbose --no-folding --target="$HOME" fastfetch fish git kitty luciole nvim sway xdg
```

If Stow reports a conflict, compare the files and back up anything you want
to keep. Once the preview looks right, create the links.

```sh
stow --no-folding --target="$HOME" fastfetch fish git kitty luciole nvim sway xdg
```

### 2. Restore desktop settings

**Ulauncher.** Before starting Ulauncher, copy the saved JSON files from
the repository root. The commands below leave existing files untouched.
Compare those files manually. If the snapshot is missing, skip this step
and configure Ulauncher in Preferences.

```sh
mkdir -p ~/.config/ulauncher
cp --update=none ulauncher/.config/ulauncher/settings.json ~/.config/ulauncher/
cp --update=none ulauncher/.config/ulauncher/shortcuts.json ~/.config/ulauncher/
cp --update=none ulauncher/.config/ulauncher/extensions.json ~/.config/ulauncher/
```

Sway starts Ulauncher hidden at login, binds `Ctrl` + `Space` to
`ulauncher-toggle` and removes the launcher border. If Sway is already
running and Ulauncher is closed, run `swaymsg 'exec ulauncher --hide-window'`
after reloading the configuration.

**Noctalia and Kitty.** Compare the [Noctalia export](noctalia/.config/noctalia/config.toml)
with the local configuration. Restore the settings you want before running
`dots-refresh`. I use Noctalia's built-in Nord palette and leave its Kitty
template disabled. Kitty loads Tokyo Night Storm from `current-theme.conf`.
If that file is missing, select Tokyo Night Storm with `kitten themes`.

- Set up the `alexander/screen-toolkit` and `jonilchan/display-manager`
  plugins for the OCR and display shortcuts.
- Put wallpapers in `~/Pictures/Wallpaper` and create
  `~/Pictures/Screenshots` for captures. Check the selected image and monitor
  names on the new machine.
- Review [greetd](system/etc/greetd/config.toml),
  [zram](system/etc/systemd/zram-generator.conf) and
  [kernel parameters](system/etc/kernel/custom-parameters.txt) individually.
  Login and boot settings depend on the machine.

### 3. Set up Git

Set your own `user.name` and `user.email` with `git config --global`.
I use my GitHub noreply address for public commits and keep my personal Git
configuration outside the repository.

These commands set defaults for **all repositories for this user**.
Install Neovim and Gitleaks first. The hook configuration requires Git
2.54 or newer.

```sh
git config --global core.editor nvim
git config --global init.defaultBranch main
git config --global commit.template '~/.gitmessage.txt'
git config --global hook.gitleaks.command 'gitleaks git --pre-commit --staged --redact=100 --verbose'
git config --global hook.gitleaks.event pre-commit
git hook list --show-scope pre-commit
```

Run `git commit` to open the template in Neovim. Gitleaks checks staged
changes before the commit. I also review the diff for personal paths,
location data and other details a secret scanner can miss.

## Refresh snapshots

After changing packages, desktop settings, Ulauncher or Kitty, I run this from Fish on the
configured machine. **The data flows from the machine into the repository.**
Running it on a fresh install too early can replace the snapshots I want
to restore.

```fish
cd ~/dotfiles
dots-refresh --dry-run
```

If the preview lists the changes I expect, I update the snapshots and
review the diff.

```fish
dots-refresh
git status --short
git diff
```

The function requires Python 3.11+, pacman, the Noctalia CLI and read
access to both system files below. It refreshes five core snapshots and
up to four application files.

| Source | Destination |
| --- | --- |
| `pacman -Qqen` | [Native packages](packages/pacman.txt) |
| `pacman -Qqem` | [Foreign packages](packages/foreign.txt) |
| Noctalia merged export | [Desktop settings](noctalia/.config/noctalia/config.toml) |
| `/etc/greetd/config.toml` | [Login manager](system/etc/greetd/config.toml) |
| `/etc/systemd/zram-generator.conf` | [Compressed swap](system/etc/systemd/zram-generator.conf) |
| `~/.config/ulauncher/settings.json` | `ulauncher/.config/ulauncher/settings.json` |
| `~/.config/ulauncher/shortcuts.json` | `ulauncher/.config/ulauncher/shortcuts.json` |
| `~/.config/ulauncher/extensions.json` | `ulauncher/.config/ulauncher/extensions.json` |
| `~/.config/kitty/current-theme.conf` | `kitty/.config/kitty/current-theme.conf` |

The function asks Noctalia to omit credentials, removes the location
section, shortens home paths to `~/` and validates the resulting TOML.
It leaves staging, committing and pushing to me.

For Ulauncher and Kitty, the function reads from `$XDG_CONFIG_HOME` when
set. It skips missing files and keeps their previous snapshots. It also
skips files that already point to their repository copies. If Kitty replaces
a Stow link with a regular theme file, the next refresh copies that file
back to the repository. It leaves the local file in place.

The function checks Ulauncher JSON for personal paths and common credential
fields before writing any snapshots. I still review shortcuts and extension
settings for private URLs and tokens. New files only appear in `git status`
until staged, so I check `git diff --cached` before committing.

I update kernel parameters by hand. I also review changes to
`lazyvim.json` and `lazy-lock.json` together after enabling a LazyVim extra.
