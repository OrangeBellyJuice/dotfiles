"""Refresh local dotfile snapshots. Requires Python 3.11+ and a regular Git clone."""

import argparse
import json
import os
import platform
import re
import subprocess
import sys
import tempfile
import tomllib
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
HOME = Path.home()
CONFIG = Path(os.environ.get("XDG_CONFIG_HOME") or HOME / ".config")
SYSTEM = Path("/etc")
MANAGERS = {"endeavouros": "pacman", "fedora": "dnf"}
SHARED = (
    "ulauncher/settings.json",
    "ulauncher/shortcuts.json",
    "ulauncher/extensions.json",
    "kitty/current-theme.conf",
)


def run(*args):
    return subprocess.check_output(args, cwd=REPO, text=True)


def identify_machine():
    hostname = platform.node().split(".")[0].casefold()
    distro = platform.freedesktop_os_release()["ID"]
    profiles = []
    for path in sorted((REPO / "machines").glob("*/profile.toml")):
        machine = tomllib.loads(path.read_text(encoding="utf-8"))["machine"]
        if machine["hostname"].casefold() == hostname:
            profiles.append((path.parent.name, machine))
    if not hostname or len(profiles) != 1:
        raise ValueError("Expected exactly one profile matching the hostname")
    name, machine = profiles[0]
    if name != machine["name"] or name not in {"laptop", "desktop"}:
        raise ValueError("Profile name must match its machine directory")
    if distro not in MANAGERS or machine["distribution"] != distro:
        raise ValueError("OS ID does not match the machine profile")
    if machine["package_manager"] != MANAGERS[distro]:
        raise ValueError("Unexpected package manager for this distribution")
    return name, distro


def lines(values):
    return "".join(line + "\n" for line in sorted({v.strip() for v in values if v.strip()}))


def uv_tools():
    """Record top-level packages only. Exclude versions, source URLs and launchers."""
    try:
        output = run("uv", "tool", "list", "--color", "never")
    except FileNotFoundError:
        print("Skipping uv tool inventory because uv is unavailable")
        return {}
    names = []
    for row in output.splitlines():
        row = row.strip()
        if not row or row.startswith("- "):
            continue
        header = re.fullmatch(r"([a-zA-Z0-9][a-zA-Z0-9._-]*)\s+v[0-9]\S*(?:\s+.*)?", row)
        if not header:
            raise ValueError("Unexpected uv tool list output. Check it locally.")
        names.append(header[1])
    if output.strip() and not names:
        raise ValueError("No package names found in uv tool list output")
    return {"packages/fedora/uv-tools.txt": lines(names)}


def inventory(distro):
    if distro == "endeavouros":
        return {
            "packages/endeavour/pacman.txt": run("pacman", "-Qqen"),
            "packages/endeavour/foreign.txt": run("pacman", "-Qqem"),
        }
    if distro != "fedora":
        raise ValueError("Unsupported distribution")
    packages = run("dnf5", "repoquery", "--userinstalled",
                   r"--queryformat=%{name}\n")
    repos = json.loads(run("dnf5", "repo", "list", "--enabled", "--json"))
    apps = run("flatpak", "list", "--app", "--columns=application,origin,installation")
    return {
        "packages/fedora/dnf.txt": lines(packages.splitlines()),
        "packages/fedora/repositories.txt": lines(r["id"] for r in repos if r["is_enabled"]),
        "packages/fedora/flatpak.txt": lines(apps.splitlines()),
        **uv_tools(),
    }


def check_paths(text, rel):
    if str(HOME) in text or re.search(r"/(?:home|Users)/[^/\s]+", text):
        raise ValueError(f"Personal path remains in {rel}. Review locally.")


def check_json(value, rel):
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
        if re.search(r"(?i)https?://[^/\s]+@|[?&](?:api[_-]?key|access_token|token|password)=",
                     value):
            raise ValueError(f"Possible URL credential in {rel}. Review locally.")


def portable_config(raw):
    """Keep location and manual Night Light temperatures out of snapshots."""
    original = tomllib.loads(raw)
    if not original:
        raise ValueError("Empty Noctalia export")
    temperatures = {"temperature_day", "temperature_night"}
    nightlight = original.get("nightlight", {})
    omit_table = bool(nightlight) and set(nightlight) <= temperatures
    result = []
    section = ""
    in_nightlight = False
    for line in raw.splitlines(keepends=True):
        header = re.fullmatch(r"\[+([^\]]+)\]+\s*(?:#.*)?", line.strip())
        if header:
            section = header[1].split(".")[0].strip()
            in_nightlight = header[1].strip() == "nightlight"
        if section == "location":
            continue
        if in_nightlight:
            key, equals, _ = line.partition("=")
            if omit_table or (equals and key.strip() in temperatures):
                continue
        line = line.replace(str(HOME) + "/", "~/")
        if section == "wallpaper" and re.match(r"\s*(path|directory)\s*=", line):
            line = re.sub(r'~/Downloads(?=/|")', "~/Pictures/Wallpaper", line)
        result.append(line)
    if in_nightlight and omit_table and result and not result[-1].strip():
        result.pop()  # Drop the separator before an omitted final table.
    text = "".join(result)
    clean = tomllib.loads(text)
    expected = set(original) - {"location"}
    if omit_table:
        expected.remove("nightlight")
    if not clean or set(clean) != expected:
        raise ValueError("Unexpected Noctalia tables after filtering")
    if temperatures.intersection(clean.get("nightlight", {})):
        raise ValueError("Unexpected Night Light temperature syntax in export")
    return text


def destination(rel):
    path = REPO / rel
    if path.is_symlink() or path.resolve() != path or not path.is_relative_to(REPO):
        raise ValueError(f"Unsafe destination for {rel}")
    if path.exists() and not path.is_file():
        raise ValueError(f"Expected a regular file at {rel}")
    return path


def shared_snapshots():
    targets = {}
    for name in SHARED:
        src = CONFIG / name
        rel = f"{Path(name).parent}/.config/{name}"
        dst = destination(rel)
        if not src.exists():
            print("Skipping missing", name)
            continue
        if not src.is_file():
            raise ValueError(f"Expected a regular file for {name}")
        linked = dst.is_file() and src.samefile(dst)
        if src.is_symlink() and not linked:
            raise ValueError(f"Unexpected source link for {name}")
        text = src.read_bytes().decode("utf-8")
        if name.endswith(".json"):
            obj = json.loads(text)
            if not isinstance(obj, dict):
                raise ValueError(f"Expected a JSON object in {name}")
            check_json(obj, rel)
        check_paths(text, rel)
        if not linked:
            targets[rel] = text
    return targets


def refresh(dry_run=False, include_shared=False):
    if not (REPO / ".git").is_dir():
        raise ValueError(f"Expected a Git clone at {REPO}")
    name, distro = identify_machine()
    shared = name == "laptop" or include_shared
    print(f"Profile: {name} ({distro}). Shared snapshots: {'on' if shared else 'off'}")
    targets = inventory(distro)
    base = f"machines/{name}"
    noctalia = f"{base}/noctalia/.config/noctalia/config.toml"
    targets[noctalia] = portable_config(
        run("noctalia", "config", "export", "merged", "--credentials", "omit")
    )
    # Only explicitly managed files. Never collect keys or kernel command lines.
    files = ["greetd/config.toml", "systemd/zram-generator.conf"]
    if name == "desktop":
        files.append("tmpfiles.d/noctalia-greeter.conf")
    for file in files:
        src = SYSTEM / file
        if not src.exists() and file != "greetd/config.toml":
            print("Skipping absent", src)
            continue
        targets[f"{base}/system/etc/{file}"] = src.read_text(encoding="utf-8")
    if shared:
        targets.update(shared_snapshots())

    # Validate the entire batch before replacing individual files on the same filesystem.
    allow_empty = {
        "packages/endeavour/foreign.txt", "packages/fedora/flatpak.txt",
        "packages/fedora/uv-tools.txt",
    }
    with tempfile.TemporaryDirectory(dir=REPO / ".git") as tmp:
        changes = []
        for rel, text in targets.items():
            dst = destination(rel)
            if not text.strip() and rel not in allow_empty:
                raise ValueError(f"Empty snapshot for {rel}")
            check_paths(text, rel)
            stage = Path(tmp) / rel
            stage.parent.mkdir(parents=True, exist_ok=True)
            stage.write_text(text, encoding="utf-8")
            if rel == noctalia:
                subprocess.run(["noctalia", "config", "validate", str(stage)],
                               cwd=REPO, check=True)
            if not dst.exists() or dst.read_bytes() != stage.read_bytes():
                changes.append((stage, dst))
        if not changes:
            print("Snapshots are up to date.")
        for stage, dst in changes:
            if dry_run:
                print("Would update", dst.relative_to(REPO))
            else:
                dst.parent.mkdir(parents=True, exist_ok=True)
                stage.replace(dst)
                print("Updated", dst.relative_to(REPO))
    subprocess.run(["git", "status", "--short"], cwd=REPO, check=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dry-run", action="store_true", help="Validate and preview only")
    parser.add_argument("--include-shared", action="store_true",
                        help="Include Kitty theme and Ulauncher on desktop (default on laptop)")
    args = parser.parse_args()
    try:
        refresh(args.dry_run, args.include_shared)
    except (OSError, ValueError, KeyError, TypeError, AttributeError,
            RuntimeError, subprocess.CalledProcessError) as error:
        sys.exit(f"dots-refresh stopped: {error}")


if __name__ == "__main__":
    main()
