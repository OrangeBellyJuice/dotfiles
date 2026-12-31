"""Check installed shared packages or list requirements for one distribution."""

import argparse
import platform
import re
import subprocess
import sys
import tomllib
from pathlib import Path

MANIFEST = Path(__file__).resolve().parents[1] / "packages" / "shared.toml"
QUERIES = {
    "endeavouros": ["pacman", "-Qq"],
    "fedora": ["rpm", "-qa", "--qf", r"%{NAME}\n"],
}


def requirements():
    with MANIFEST.open("rb") as file:
        config = tomllib.load(file)
    groups = config["groups"]
    names = config["names"]
    if set(names) != set(QUERIES):
        raise ValueError("Expected name mappings for EndeavourOS and Fedora")
    if not groups or not all(isinstance(g, list) and g for g in groups.values()):
        raise ValueError("Each group must be a nonempty list of tools")
    tools = [tool for group in groups.values() for tool in group]
    if len(tools) != len(set(tools)):
        raise ValueError("A shared tool is listed more than once")
    result = {}
    for distro, aliases in names.items():
        unknown = set(aliases).difference(tools)
        if unknown:
            raise ValueError(f"Unused names for {distro}: {sorted(unknown)}")
        packages = [aliases.get(tool, tool) for tool in tools]
        if not all(re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9+_.-]*", p) for p in packages):
            raise ValueError(f"Invalid package name for {distro}")
        if len(set(packages)) != len(tools):
            raise ValueError(f"Duplicate package name for {distro}")
        result[distro] = sorted(packages)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--list", choices=QUERIES, dest="target",
                        help="Print package names without checking this machine")
    args = parser.parse_args()
    packages = requirements()
    if args.target:
        print(*packages[args.target], sep="\n")
        return 0

    distro = platform.freedesktop_os_release()["ID"]
    if distro not in QUERIES:
        raise ValueError(f"Unsupported distribution: {distro}")
    installed = set(subprocess.check_output(QUERIES[distro], text=True).splitlines())
    if not installed:
        raise ValueError("The local package database returned no names")
    wanted = packages[distro]
    missing = sorted(set(wanted) - installed)
    print(f"{distro}: {len(wanted) - len(missing)}/{len(wanted)} shared packages installed")
    if missing:
        print("Missing:", *missing)
        return 1
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, KeyError, TypeError, AttributeError, ValueError,
            subprocess.CalledProcessError) as error:
        sys.exit(f"Shared package check failed: {error}")
