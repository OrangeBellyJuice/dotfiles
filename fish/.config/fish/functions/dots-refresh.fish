# Install at ~/.config/fish/functions/dots-refresh.fish (or its Stow source).
# The Python 3.11+ standard library handles TOML validation and temporary files.
function dots-refresh --description 'Refresh local dotfile snapshots without staging or committing'
    command /usr/bin/python3 -I -c '
import argparse
import json
import os
import re
import subprocess
import sys
import tempfile
import tomllib
from pathlib import Path

parser = argparse.ArgumentParser(prog="dots-refresh")
parser.add_argument("--dry-run", action="store_true", help="validate and list changes only")
args = parser.parse_args()
home = Path.home()
repo = home / "dotfiles"
config = Path(os.environ.get("XDG_CONFIG_HOME") or home / ".config")

def run(*cmd):
    return subprocess.check_output(cmd, cwd=repo, text=True)

def portable_config(raw):
    # Noctalia emits conventional TOML tables. Drop location data, including
    # coordinates, without storing the raw GUI export anywhere on disk.
    original = tomllib.loads(raw)
    if not original:
        raise ValueError("Noctalia returned an empty export")
    lines = []
    section = ""
    for line in raw.splitlines(keepends=True):
        header = re.fullmatch(r"\[+([^\]]+)\]+", line.strip())
        if header:
            section = header[1].split(".")[0].strip()
        if section == "location":
            continue
        line = line.replace(str(home) + "/", "~/")
        if section == "wallpaper" and re.match(r"\s*(path|directory)\s*=", line):
            line = re.sub(r"~/Downloads(?=/|\x22)", "~/Pictures/Wallpaper", line)
        lines.append(line)
    result = "".join(lines)
    clean = tomllib.loads(result)
    if "location" in clean or set(clean) != set(original) - {"location"}:
        raise ValueError("Unexpected Noctalia tables after filtering")
    return result

def check_paths(text, rel):
    if str(home) in text or re.search(r"/(?:home|Users)/[^/\s]+", text):
        raise ValueError(f"Personal path remains in {rel}. Review locally.")

def check_json(value, rel):
    # Check decoded strings too, including JSON-escaped paths. Never log values.
    if isinstance(value, dict):
        for key, item in value.items():
            field = re.sub("[^a-z0-9]", "", key.lower())
            if item and field.endswith(("password", "passwd", "secret", "token",
                                        "apikey", "privatekey", "authorization")):
                raise ValueError(f"Possible credential in {rel}. Review locally.")
            check_paths(key, rel)
            check_json(item, rel)
    elif isinstance(value, list):
        for item in value:
            check_json(item, rel)
    elif isinstance(value, str):
        check_paths(value, rel)
        if re.search(r"(?i)https?://[^/\s]+@|"
                     r"[?&](?:api[_-]?key|access_token|token|password)=[^&\s]+", value):
            raise ValueError(f"Possible URL credential in {rel}. Review locally.")

def destination(rel):
    dst = repo / rel
    if dst.is_symlink() or dst.resolve() != repo.resolve() / rel:
        raise ValueError(f"Unexpected symlink at {rel}")
    if dst.exists() and not dst.is_file():
        raise ValueError(f"Expected a regular file at {rel}")
    return dst

def app_snapshots(targets):
    files = (
        "ulauncher/settings.json",
        "ulauncher/shortcuts.json",
        "ulauncher/extensions.json",
        "kitty/current-theme.conf",
    )
    for name in files:
        src = config / name
        rel = f"{Path(name).parent}/.config/{name}"
        dst = destination(rel)
        if not src.exists():
            print("Skipping missing", name)
            continue
        if not src.is_file():
            raise ValueError(f"Expected a regular file for {name}")
        if dst.is_file() and src.samefile(dst):
            print("Already linked", name)
            continue
        if src.is_symlink():
            raise ValueError(f"Unexpected source link for {name}. Review locally.")
        text = src.read_bytes().decode("utf-8")
        if name.endswith(".json"):
            obj = json.loads(text)
            if not isinstance(obj, dict):
                raise ValueError(f"Expected a JSON object in {name}")
            check_json(obj, rel)
        targets[rel] = text

def refresh():
    if not (repo / ".git").is_dir():
        raise ValueError(f"Expected a Git repository at {repo}")
    targets = {
        "packages/endeavour/pacman.txt": run("pacman", "-Qqen"),
        "packages/endeavour/foreign.txt": run("pacman", "-Qqem"),
        "machines/laptop/noctalia/.config/noctalia/config.toml": portable_config(
            run("noctalia", "config", "export", "merged", "--credentials", "omit")
        ),
    }
    # Keep the hand-filtered kernel parameters file intact.
    for src in ("/etc/systemd/zram-generator.conf", "/etc/greetd/config.toml"):
        targets["machines/laptop/system" + src] = Path(src).read_text()

    app_snapshots(targets)

    # Validate the complete batch before replacing any file.
    with tempfile.TemporaryDirectory(dir=repo / ".git") as tmp:
        changes = []
        for rel, text in targets.items():
            dst = destination(rel)
            if not text.strip() and rel != "packages/endeavour/foreign.txt":
                raise ValueError(f"Empty snapshot for {rel}")
            check_paths(text, rel)
            stage = Path(tmp) / rel
            stage.parent.mkdir(parents=True, exist_ok=True)
            stage.write_text(text)
            if rel.startswith("machines/laptop/noctalia/"):
                subprocess.run(["noctalia", "config", "validate", str(stage)], check=True)
            if not dst.is_file() or dst.read_bytes() != stage.read_bytes():
                changes.append((stage, dst))
        if not changes:
            print("Snapshots are up to date.")
        for stage, dst in changes:
            if args.dry_run:
                print("Would update", dst.relative_to(repo))
            else:
                dst.parent.mkdir(parents=True, exist_ok=True)
                stage.replace(dst)
                print("Updated", dst.relative_to(repo))
    subprocess.run(["git", "status", "--short"], cwd=repo, check=True)

try:
    refresh()
except (OSError, ValueError, subprocess.CalledProcessError) as error:
    sys.exit(f"dots-refresh stopped: {error}")
' $argv
end
