# EndeavourOS dotfiles

My Sway and Noctalia setup for a Lenovo Yoga C940. I use Fish in Kitty
and work on Python and SQL in LazyVim.

[Shortcuts](#shortcuts) · [Restore a machine](#restore-a-machine) · [Refresh snapshots](#refresh-snapshots)

## Where things live

GNU Stow links the following packages into my home directory. Editing a
linked file changes the copy in this repository.

| Package | What I use it for |
| --- | --- |
| [sway](sway/.config/sway/config) | Window management, keyboard shortcuts and Noctalia integration |
| [kitty](kitty/.config/kitty/kitty.conf) | Terminal appearance and behaviour |
| [fish](fish/.config/fish/config.fish) | File listings with eza, previews with bat, navigation with zoxide and fuzzy search with fzf |
| [nvim](nvim/.config/nvim/) | LazyVim, a right-hand file explorer, Python tooling and SQL with Dadbod |
| [git](git/.gitmessage.txt) | Commit message template |
| [fastfetch](fastfetch/.config/fastfetch/config.jsonc) | System information in the terminal |
| [luciole](luciole/.config/luciole/settings.toml) | File manager preferences |
| [xdg](xdg/.config/mimeapps.list) | Default applications |

I keep three directories **outside Stow**. [noctalia](noctalia/.config/noctalia/config.toml)
holds a filtered desktop export, [packages](packages/) lists explicitly
installed packages, and [system](system/etc/) holds selected system settings.

## Shortcuts

| Where | Keys | Action |
| --- | --- | --- |
| Sway | `Super` + `P` | Open the Noctalia display panel |
| Sway | `Super` + `Ctrl` + `L` | Lock the session |
| Sway | `Print Screen` | Capture a region |
| Sway | `Shift` + `Print Screen` | Extract text from a region |
| LazyVim | `Space e` | Toggle the file explorer on the right |
| LazyVim | `Space r p` | Run the saved Python file with uv |
| LazyVim | `Space d b` | Toggle a breakpoint |
| LazyVim | `Space d c` | Start or continue debugging |
| LazyVim | `Space D` | Open the database interface |

I install uv, Ruff, ty and debugpy through pacman. In a Python buffer,
`Ctrl-S` saves and formats with Ruff. I use ty for type checking and
debugpy for breakpoints.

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
package lists to choose what to install. Preview the links for the packages
you want. For just the terminal setup, use `fish git kitty` at the end of
both Stow commands.

```sh
stow --simulate --verbose --no-folding --target="$HOME" fastfetch fish git kitty luciole nvim sway xdg
```

If Stow reports a conflict, compare the files and back up anything you want
to keep. Once the preview looks right, create the links.

```sh
stow --no-folding --target="$HOME" fastfetch fish git kitty luciole nvim sway xdg
```

### 2. Restore desktop settings

- Compare the [Noctalia export](noctalia/.config/noctalia/config.toml) with
  the local configuration. Restore the settings you want before running
  `dots-refresh`. Set up the `alexander/screen-toolkit` and
  `jonilchan/display-manager` plugins for the capture and display shortcuts.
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

After changing packages or desktop settings, I run this from Fish on the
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
access to both system files below. It updates five snapshots.

| Source | Destination |
| --- | --- |
| `pacman -Qqen` | [Native packages](packages/pacman.txt) |
| `pacman -Qqem` | [Foreign packages](packages/foreign.txt) |
| Noctalia merged export | [Desktop settings](noctalia/.config/noctalia/config.toml) |
| `/etc/greetd/config.toml` | [Login manager](system/etc/greetd/config.toml) |
| `/etc/systemd/zram-generator.conf` | [Compressed swap](system/etc/systemd/zram-generator.conf) |

The function asks Noctalia to omit credentials, removes the location
section, shortens home paths to `~/` and validates the resulting TOML.
I update kernel parameters by hand. The function leaves staging, committing
and pushing to me.
