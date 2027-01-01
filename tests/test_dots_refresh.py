"""Run from the repository root with python3 -B -m unittest discover -s tests."""

import io
import subprocess
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

from scripts import dots_refresh as dr


def write(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


class RefreshTests(unittest.TestCase):
    def setUp(self):
        root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.repo = root / "repo"
        self.home = root / "home"
        self.etc = root / "etc"
        self.config = self.home / ".config"
        self.enterContext(patch.multiple(dr, REPO=self.repo, HOME=self.home,
                                        SYSTEM=self.etc, CONFIG=self.config))
        self.stdout = self.enterContext(redirect_stdout(io.StringIO()))
        (self.repo / ".git").mkdir(parents=True)
        self.profile("laptop", "C940", "endeavouros", "pacman")
        self.profile("desktop", "MS-7E06", "fedora", "dnf")
        self.node = self.enterContext(patch.object(dr.platform, "node", return_value="c940.local"))
        self.release = self.enterContext(patch.object(
            dr.platform, "freedesktop_os_release", return_value={"ID": "endeavouros"}
        ))
        write(self.etc / "greetd/config.toml", "[terminal]\nvt = 1\n")
        write(self.etc / "systemd/zram-generator.conf", "[zram0]\n")
        write(self.etc / "tmpfiles.d/noctalia-greeter.conf", "d /var/lib/greeter 0755 - -\n")
        write(self.config / "kitty/current-theme.conf", "background #111111\n")
        write(self.config / "ulauncher/settings.json", '{"show": true}\n')
        self.results = {
            ("pacman", "-Qqen"): "bat\nfish\n",
            ("pacman", "-Qqem"): "",
            ("uv", "tool", "list", "--color", "never"):
                "duckdb-cli v2.0.1\n- duckdb\n- duckdb-cli\n"
                "debugpy v1.8.23\n- debugpy\n- debugpy-adapter\n",
            ("dnf5", "repoquery", "--userinstalled",
             r"--queryformat=%{name}\n"): "fish\nbat\nfish\n",
            ("dnf5", "repo", "list", "--enabled", "--json"):
                '[{"id":"fedora","is_enabled":true},{"id":"disabled","is_enabled":false}]',
            ("flatpak", "list", "--app", "--columns=application,origin,installation"):
                "app.zen_browser.zen\tflathub\tuser\n",
            ("noctalia", "config", "export", "merged", "--credentials", "omit"):
                f'[location]\ncity = "private"\n[location.coords]\nlat = 1\n'
                f'[wallpaper]\npath = "{self.home}/Downloads/wall.png"\n',
        }
        self.collect = self.enterContext(patch.object(
            dr, "run", side_effect=lambda *cmd: self.results[cmd]
        ))
        self.execute = self.enterContext(patch.object(
            dr.subprocess, "run", side_effect=self.check_command
        ))

    def profile(self, role, hostname, distro, manager):
        write(self.repo / "machines" / role / "profile.toml",
              f'[machine]\nname = "{role}"\nhostname = "{hostname}"\n'
              f'distribution = "{distro}"\npackage_manager = "{manager}"\n')

    def desktop(self):
        self.node.return_value = "ms-7e06"
        self.release.return_value = {"ID": "fedora"}

    def check_command(self, cmd, *, cwd, check):
        self.assertEqual(cwd, self.repo)
        self.assertTrue(check)
        if cmd == ["git", "status", "--short"]:
            return
        self.assertEqual(cmd[:3], ["noctalia", "config", "validate"])
        staged = Path(cmd[3])
        self.assertTrue(staged.is_relative_to(self.repo / ".git"))
        self.assertEqual(staged.read_text(), '[wallpaper]\npath = "~/Pictures/Wallpaper/wall.png"\n')

    def snapshot(self):
        return {p.relative_to(self.repo): p.read_bytes()
                for p in self.repo.rglob("*") if p.is_file()}

    def test_laptop_keeps_manual_and_desktop_files(self):
        kernel = self.repo / "machines/laptop/system/etc/kernel/custom-parameters.txt"
        write(kernel, "hand-filtered\n")
        write(self.etc / "kernel/custom-parameters.txt", "do not copy\n")
        dr.refresh()
        self.assertEqual(kernel.read_text(), "hand-filtered\n")
        self.assertEqual((self.repo / "packages/endeavour/foreign.txt").read_bytes(), b"")
        self.assertEqual((self.repo / "packages/endeavour/pacman.txt").read_text(), "bat\nfish\n")
        self.assertFalse((self.repo / "packages/fedora").exists())
        self.assertTrue((self.repo / "machines/laptop/system/etc/systemd/zram-generator.conf").is_file())
        self.assertFalse((self.repo / "machines/laptop/system/etc/tmpfiles.d").exists())
        self.assertTrue((self.repo / "ulauncher/.config/ulauncher/settings.json").is_file())
        self.assertEqual([p.name for p in (self.repo / "machines/desktop").iterdir()], ["profile.toml"])

    def test_desktop_isolation_and_missing_zram(self):
        self.desktop()
        (self.etc / "systemd/zram-generator.conf").unlink()
        theme = self.repo / "kitty/.config/kitty/current-theme.conf"
        write(theme, "original\n")
        dr.refresh()
        packages = self.repo / "packages/fedora"
        self.assertEqual((packages / "dnf.txt").read_text(), "bat\nfish\n")
        self.assertEqual((packages / "uv-tools.txt").read_text(), "debugpy\nduckdb-cli\n")
        self.assertEqual((packages / "repositories.txt").read_text(), "fedora\n")
        self.assertIn("app.zen_browser.zen", (packages / "flatpak.txt").read_text())
        self.assertFalse((self.repo / "packages/endeavour").exists())
        self.assertEqual(theme.read_text(), "original\n")
        self.assertFalse((self.repo / "ulauncher").exists())
        self.assertTrue((self.repo / "machines/desktop/noctalia/.config/noctalia/config.toml").is_file())
        self.assertTrue((self.repo / "machines/desktop/system/etc/tmpfiles.d/noctalia-greeter.conf").is_file())
        self.assertEqual([p.name for p in (self.repo / "machines/laptop").iterdir()], ["profile.toml"])

    def test_uv_missing_preserves_the_previous_list(self):
        with patch.object(dr, "run", side_effect=FileNotFoundError):
            self.assertEqual(dr.uv_tools(), {})

    def test_uv_dry_run_and_empty_inventory(self):
        self.desktop()
        before = self.snapshot()
        dr.refresh(dry_run=True)
        self.assertEqual(self.snapshot(), before)
        self.assertIn("Would update packages/fedora/uv-tools.txt", self.stdout.getvalue())
        self.results["uv", "tool", "list", "--color", "never"] = ""
        dr.refresh()
        self.assertEqual((self.repo / "packages/fedora/uv-tools.txt").read_bytes(), b"")

    def test_uv_source_details_stay_local(self):
        with patch.object(dr, "run", return_value="example v1.0 (from file:///home/me)\n- run\n"):
            self.assertEqual(dr.uv_tools(), {"packages/fedora/uv-tools.txt": "example\n"})

    def test_uv_unknown_format_aborts_before_writing(self):
        self.desktop()
        before = self.snapshot()
        for output in ("- example\n", "unknown output with private data\n"):
            self.results["uv", "tool", "list", "--color", "never"] = output
            with self.assertRaises(ValueError) as caught:
                dr.refresh()
            self.assertNotIn("private", str(caught.exception))
            self.assertEqual(self.snapshot(), before)

    def test_desktop_opt_in(self):
        self.desktop()
        dr.refresh(include_shared=True)
        self.assertTrue((self.repo / "kitty/.config/kitty/current-theme.conf").is_file())

    def test_dry_run_validates_without_writes(self):
        before = self.snapshot()
        dr.refresh(dry_run=True)
        self.assertEqual(self.snapshot(), before)
        self.assertEqual(self.execute.call_count, 2)
        self.assertIn("Would update machines/laptop/noctalia/", self.stdout.getvalue())
        self.assertEqual(list((self.repo / ".git").iterdir()), [])

    def test_second_run_is_unchanged(self):
        dr.refresh()
        before = self.snapshot()
        with patch.object(Path, "replace", side_effect=AssertionError):
            dr.refresh()
        self.assertEqual(self.snapshot(), before)
        self.assertIn("Snapshots are up to date.", self.stdout.getvalue())

    def test_mismatched_os_and_unknown_or_ambiguous_hosts_stop_early(self):
        for host, distro in [("c940", "fedora"), ("unknown", "fedora"), ("ms-7e06", "endeavouros")]:
            self.node.return_value = host
            self.release.return_value = {"ID": distro}
            with self.assertRaises(ValueError):
                dr.refresh()
        self.profile("desktop", "C940", "fedora", "dnf")
        self.node.return_value = "c940"
        with self.assertRaises(ValueError):
            dr.refresh()
        self.collect.assert_not_called()

    def test_validation_failure_prevents_all_replacements(self):
        before = self.snapshot()
        self.execute.side_effect = subprocess.CalledProcessError(1, "noctalia")
        with self.assertRaises(subprocess.CalledProcessError):
            dr.refresh()
        self.assertEqual(self.snapshot(), before)

    def test_personal_paths_and_credentials_rejected(self):
        before = self.snapshot()
        for data in [r'{"path":"\/home\/someone\/file"}', '{"nested":[{"api_key":"sensitive"}]}',
                     '{"url":"https://example.org/?token=sensitive"}']:
            write(self.config / "ulauncher/settings.json", data)
            with self.assertRaises(ValueError) as caught:
                dr.refresh()
            self.assertNotIn("sensitive", str(caught.exception))
            self.assertEqual(self.snapshot(), before)

    def test_manual_temperatures_do_not_change_snapshot(self):
        for day, night in ((3200, 4000), (4000, 4000), (6500, 3000)):
            with self.subTest(day=day, night=night):
                raw = ("[nightlight]\nenabled = true\nforce = true\n"
                       f"temperature_day = {day}\n  temperature_night={night}\n"
                       "\n[theme]\ncustom_palette = \"Alpine-Blue\"\n")
                expected = ('[nightlight]\nenabled = true\nforce = true\n'
                            '\n[theme]\ncustom_palette = "Alpine-Blue"\n')
                self.assertEqual(dr.portable_config(raw), expected)
                self.assertEqual(dr.portable_config(expected), expected)

    def test_temperature_only_table_does_not_leave_an_empty_section(self):
        raw = "[nightlight]\ntemperature_day = 3200\n\n[bar.default]\nradius = 0\n"
        self.assertEqual(dr.portable_config(raw), "[bar.default]\nradius = 0\n")
        raw = "[dock]\nradius = 0\n\n[nightlight]\ntemperature_night = 3100\n"
        self.assertEqual(dr.portable_config(raw), "[dock]\nradius = 0\n")

    def test_only_direct_nightlight_temperatures_are_ignored(self):
        raw = ("[nightlight]\ntemperature_night = 3400\nenabled = false\n"
               "[nightlight.custom]\ntemperature_day = 1\n"
               "[other]\ntemperature_night = 2\n")
        self.assertEqual(dr.portable_config(raw), raw.replace("temperature_night = 3400\n", ""))

    def test_unfiltered_location_rejected(self):
        with self.assertRaises(ValueError):
            dr.portable_config('location.city = "private"\n[wallpaper]\npath = "ok"\n')

    def test_redirected_destination_rejected(self):
        (self.repo / "packages").symlink_to(self.home, target_is_directory=True)
        with self.assertRaises(ValueError):
            dr.refresh()
        self.assertFalse((self.home / "endeavour").exists())

    def test_stow_link_preserved(self):
        target = self.repo / "kitty/.config/kitty/current-theme.conf"
        write(target, "original\n")
        source = self.config / "kitty/current-theme.conf"
        source.unlink()
        source.symlink_to(target)
        dr.refresh()
        self.assertTrue(source.is_symlink())
        self.assertEqual(target.read_text(), "original\n")

    def test_empty_native_inventory_rejected(self):
        self.results["pacman", "-Qqen"] = ""
        with self.assertRaises(ValueError):
            dr.refresh()
        self.assertFalse((self.repo / "packages").exists())
