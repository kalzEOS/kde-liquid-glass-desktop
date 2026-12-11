from pathlib import Path
import tempfile
import unittest
import gzip
import shutil
from contextlib import redirect_stdout
from io import StringIO
import json
from types import SimpleNamespace
from unittest.mock import patch


from installer import kde_glass as installer
from installer import plasma_theme
from installer import sources
from installer import backup as appearance_backup


class InstallerTests(unittest.TestCase):
    @staticmethod
    def _seed_breeze(root):
        path = root / ".local/share/color-schemes/Breeze.colors"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("[General]\nName=Breeze\n\n[Colors:Window]\nBackgroundNormal=239,240,241\nForegroundNormal=35,38,39\n")

    def test_complete_install_and_restore_stays_inside_temporary_home(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            components = list(installer.COMPONENTS)
            source = Path.home() / "Git/plasma-liquid-glass"
            base = Path("/usr/share/plasma/desktoptheme/klassy-dark")
            self.assertEqual(installer.install(root, components, False, source, base), 0)
            self.assertTrue((root / ".config/glassrc").is_file())
            self.assertTrue((root / ".config/klassy/klassyrc").is_file())
            self.assertTrue((root / ".config/kwinrc").is_file())
            self.assertTrue((root / ".local/share/color-schemes/GlassDarkCustom.colors").is_file())
            self.assertTrue((root / ".local/share/color-schemes/GlassLightCustom.colors").is_file())
            self.assertTrue((root / ".local/share/konsole/Glassy.colorscheme").is_file())
            self.assertEqual(installer.uninstall(root, False), 0)
            self.assertFalse((root / ".config/glassrc").exists())
            self.assertFalse((root / ".config/kwinrc").exists())
            self.assertFalse((root / ".local/share/konsole/Glassy.colorscheme").exists())

    def test_dry_run_does_not_create_files(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            self.assertEqual(installer.install(root, ["glass-style"], True), 0)
            self.assertFalse((root / ".config" / "glassrc").exists())
            self.assertFalse((root / installer.STATE_REL).exists())

    def test_merges_only_allowlisted_keys_and_restores_preexisting_config(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            target = root / ".config" / "glassrc"
            target.parent.mkdir(parents=True)
            original = "[Other]\nKeep=yes\n\n[Style]\nMenuOpacity=77\n"
            target.write_text(original)
            installer.install(root, ["glass-style"], False)
            installed = target.read_text()
            self.assertIn("[Other]\nKeep=yes", installed)
            self.assertIn("MenuOpacity=40", installed)
            self.assertIn("ToolBarOpacity=0", installed)
            installer.uninstall(root, False)
            self.assertEqual(target.read_text(), original)

    def test_assets_restore_overwrite_and_remove_new_files(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            target = root / ".local/share/konsole/Glassy.colorscheme"
            target.parent.mkdir(parents=True)
            target.write_bytes(b"previous scheme\n")
            profile = root / ".local/share/konsole/Glassy.profile"
            profile.write_bytes(b"[General]\nName=previous profile\n")
            installer.install(root, ["konsole"], False)
            self.assertNotEqual(target.read_bytes(), b"previous scheme\n")
            self.assertNotEqual(profile.read_bytes(), b"[General]\nName=previous profile\n")
            installer.uninstall(root, False)
            self.assertEqual(target.read_bytes(), b"previous scheme\n")
            self.assertEqual(profile.read_bytes(), b"[General]\nName=previous profile\n")
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            target = root / ".local/share/konsole/Glassy.colorscheme"
            installer.install(root, ["konsole"], False)
            installer.uninstall(root, False)
            self.assertFalse(target.exists())

    def test_konsole_profile_is_created_and_default_is_restored_without_existing_profiles(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            config = root / ".config/konsolerc"
            config.parent.mkdir(parents=True)
            original = "[Desktop Entry]\nDefaultProfile=Existing.profile\n\n[UiSettings]\nTabBarVisibility=AlwaysShow\n"
            config.write_text(original)
            installer.install(root, ["konsole"], False)
            profile = root / ".local/share/konsole/Glassy.profile"
            self.assertIn("Parent=FALLBACK/", profile.read_text())
            self.assertIn("ColorScheme=Glassy", profile.read_text())
            self.assertEqual(installer.parse_ini_text(config.read_text())[("Desktop Entry", "DefaultProfile")], "Glassy.profile")
            installer.uninstall(root, False)
            self.assertEqual(config.read_text(), original)
            self.assertFalse(profile.exists())
            self.assertFalse((root / ".local/share/konsole/Glassy.colorscheme").exists())

    def test_konsole_component_handles_account_with_no_custom_profiles(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            installer.install(root, ["konsole"], False)
            self.assertEqual(
                installer.parse_ini_text((root / ".config/konsolerc").read_text())[("Desktop Entry", "DefaultProfile")],
                "Glassy.profile",
            )
            installer.uninstall(root, False)
            self.assertFalse((root / ".config/konsolerc").exists())

    def test_dry_run_previews_profile_and_dark_activation_without_writes(self):
        source = Path.home() / "Git/plasma-liquid-glass"
        base = Path("/usr/share/plasma/desktoptheme/klassy-dark")
        selected = ["glass-style", "klassy", "color-schemes", "konsole", "plasma-theme"]
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory) / "home"
            output = StringIO()
            with redirect_stdout(output):
                installer.install(root, selected, True, source, base, True, "dark")
            preview = output.getvalue()
            self.assertIn("DefaultProfile=Glassy.profile", preview)
            self.assertIn("apply KDE color scheme GlassDarkCustom", preview)
            self.assertIn("name=klassy-glass", preview)
            self.assertIn("Glassy.profile", preview)
            self.assertFalse(root.exists())

    def test_activation_requires_all_appearance_components_before_writing(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory) / "home"
            with self.assertRaisesRegex(ValueError, "requires components"):
                installer.install(root, ["glass-style", "konsole"], False, activate=True)
            self.assertFalse(root.exists())

    def test_new_config_file_is_removed_on_uninstall(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            target = root / ".config/glassrc"
            installer.install(root, ["glass-style"], False)
            installer.uninstall(root, False)
            self.assertFalse(target.exists())

    def test_refuses_symlink_targets(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / ".config").symlink_to(Path(directory) / "elsewhere")
            with self.assertRaisesRegex(RuntimeError, "symlink target"):
                installer.install(root, ["glass-style"], False)

    def test_plasma_themes_generate_from_pinned_source_and_match_working_assets(self):
        source = Path.home() / "Git/plasma-liquid-glass"
        base = Path("/usr/share/plasma/desktoptheme/klassy-dark")
        templates = Path(__file__).parents[1] / "assets/plasma"
        generated = plasma_theme.generate_themes(base, source, templates)
        local_root = Path.home() / ".local/share/plasma/desktoptheme"
        for theme in ("klassy-glass", "klassy-glass-light"):
            prefix = f".local/share/plasma/desktoptheme/{theme}/"
            local = local_root / theme
            generated_names = {name.removeprefix(prefix) for name in generated if name.startswith(prefix)}
            local_names = {path.relative_to(local).as_posix() for path in local.rglob("*") if path.is_file()}
            self.assertEqual(generated_names - {"LICENSE-PLASMA-LIQUID-GLASS", "ATTRIBUTION.txt"}, local_names)
            for name in local_names:
                actual = generated[prefix + name]
                expected = (local / name).read_bytes()
                self.assertEqual(actual, expected, f"{theme}/{name}")
        differences = [
            name for name in generated
            if name.startswith(".local/share/plasma/desktoptheme/klassy-glass/")
            and generated[name] != generated[name.replace("klassy-glass/", "klassy-glass-light/", 1)]
        ]
        self.assertEqual(
            {name.rsplit("/", 1)[-1] for name in differences},
            {"colors", "metadata.json"},
        )

    def test_plasma_component_installs_and_restores_only_temporary_home(self):
        source = Path.home() / "Git/plasma-liquid-glass"
        base = Path("/usr/share/plasma/desktoptheme/klassy-dark")
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            self.assertEqual(installer.install(root, ["plasma-theme"], False, source, base), 0)
            output = root / ".local/share/plasma/desktoptheme/klassy-glass/dialogs/background.svgz"
            self.assertTrue(output.is_file())
            self.assertEqual(installer.uninstall(root, False), 0)
            self.assertFalse(output.exists())

    def test_plasma_generator_rejects_unpinned_source(self):
        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaisesRegex(ValueError, "Cannot verify Plasma Liquid Glass"):
                plasma_theme.verify_upstream(Path(directory))

    def test_pinned_source_download_dry_run_does_not_create_cache(self):
        with tempfile.TemporaryDirectory() as directory:
            cache = Path(directory) / "cache"
            output = StringIO()
            with redirect_stdout(output):
                result = installer.download_pinned_source(cache, dry_run=True)
            self.assertIsNone(result)
            self.assertFalse(cache.exists())
            self.assertIn(plasma_theme.UPSTREAM_REVISION, output.getvalue())

    def test_pinned_source_download_fetches_exact_revision_to_cache(self):
        success = SimpleNamespace(returncode=0, stdout="", stderr="")
        with tempfile.TemporaryDirectory() as directory:
            cache = Path(directory) / "cache"
            with patch.object(sources.subprocess, "run", return_value=success) as run, patch.object(
                sources, "verify_upstream", return_value=(b"panel", b"dialog", b"license")
            ) as verify:
                result = sources.download_pinned_source(cache)
            self.assertEqual(result, cache / f"plasma-liquid-glass-{plasma_theme.UPSTREAM_REVISION}")
            self.assertTrue(result.is_dir())
            fetch = run.call_args_list[2].args[0]
            self.assertEqual(fetch[-2:], ["origin", plasma_theme.UPSTREAM_REVISION])
            verify.assert_called_once()

    def test_plasma_generator_rejects_unallowlisted_base_file(self):
        source = Path.home() / "Git/plasma-liquid-glass"
        base = Path("/usr/share/plasma/desktoptheme/klassy-dark")
        templates = Path(__file__).parents[1] / "assets/plasma"
        with tempfile.TemporaryDirectory() as directory:
            altered_base = Path(directory) / "klassy-dark"
            shutil.copytree(base, altered_base)
            (altered_base / "unrelated.txt").write_text("do not export")
            with self.assertRaisesRegex(ValueError, "Unexpected file"):
                plasma_theme.generate_themes(altered_base, source, templates)

    def test_dialog_generator_rejects_unexpected_artwork_structure(self):
        with self.assertRaisesRegex(ValueError, "launcherGrad"):
            plasma_theme._dialog_artwork(gzip.compress(b"<svg><linearGradient id='other'/></svg>"))

    def test_post_install_edits_are_not_overwritten_on_uninstall(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            installer.install(root, ["glass-style"], False)
            target = root / ".config/glassrc"
            target.write_text(target.read_text().replace("MenuOpacity=40", "MenuOpacity=55"))
            self.assertEqual(installer.uninstall(root, False), 1)
            self.assertIn("MenuOpacity=55", target.read_text())
            self.assertTrue((root / installer.STATE_REL).exists())

    def test_activation_records_and_restores_previous_selections(self):
        source = Path.home() / "Git/plasma-liquid-glass"
        base = Path("/usr/share/plasma/desktoptheme/klassy-dark")
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            self._seed_breeze(root)
            originals = {
                ".config/kdeglobals": "[KDE]\nwidgetStyle=Breeze\n\n[General]\nColorScheme=Breeze\n",
                ".config/kwinrc": "[org.kde.kdecoration2]\nlibrary=org.kde.kdecoration2\ntheme=Default\n\n[Other]\nKeep=yes\n",
                ".config/plasmarc": "[Theme]\nname=default\n\n[Other]\nKeep=yes\n",
            }
            for name, content in originals.items():
                target = root / name
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_text(content)
            selected = ["glass-style", "klassy", "color-schemes", "plasma-theme"]
            installer.install(root, selected, False, source, base, True, "light")
            self.assertEqual(installer.parse_ini_text((root / ".config/kdeglobals").read_text())[("KDE", "widgetStyle")], "Glass")
            self.assertEqual(installer.parse_ini_text((root / ".config/kdeglobals").read_text())[("General", "ColorScheme")], "GlassLightCustom")
            self.assertEqual(installer.parse_ini_text((root / ".config/plasmarc").read_text())[("Theme", "name")], "klassy-glass-light")
            state = json.loads((root / installer.STATE_REL).read_text())
            self.assertTrue(all(entry.get("phase") == "selection" for entry in state["entries"][-3:]))
            saved = {
                (item["section"], item["key"]): item["before"]
                for entry in state["entries"]
                if entry.get("phase") == "selection"
                if entry.get("kind") == "config"
                for item in entry["keys"]
            }
            self.assertEqual(saved[("KDE", "widgetStyle")], "Breeze")
            palette_entry = next(entry for entry in state["entries"] if entry.get("kind") == "palette")
            self.assertEqual(palette_entry["before_scheme"], "Breeze")
            preview = StringIO()
            with redirect_stdout(preview):
                self.assertEqual(installer.uninstall(root, True), 0)
            preview_text = preview.getvalue()
            self.assertLess(
                preview_text.index("restore managed keys in .config/plasmarc"),
                preview_text.index("restore .local/share/plasma/desktoptheme/klassy-glass-light/"),
            )
            self.assertEqual(
                installer.parse_ini_text((root / ".config/kdeglobals").read_text())[("KDE", "widgetStyle")],
                "Glass",
            )
            restored = StringIO()
            with redirect_stdout(restored):
                self.assertEqual(installer.uninstall(root, False), 0)
            restored_text = restored.getvalue()
            self.assertLess(
                restored_text.index("restore managed keys in .config/plasmarc"),
                restored_text.index("restore .local/share/plasma/desktoptheme/klassy-glass-light/"),
            )
            for name, content in originals.items():
                actual = (root / name).read_text()
                if name == ".config/kdeglobals":
                    actual_values = installer.parse_ini_text(actual)
                    original_values = installer.parse_ini_text(content)
                    for key, value in original_values.items():
                        self.assertEqual(actual_values.get(key), value, key)
                    self.assertFalse(any(section.startswith("Colors:") for section, _ in actual_values))
                else:
                    self.assertEqual(actual, content)
            self.assertFalse(any(path.is_file() for path in (root / ".local/share/plasma/desktoptheme/klassy-glass").rglob("*")))

    def test_dark_activation_selects_dark_colors_and_plasma_theme(self):
        source = Path.home() / "Git/plasma-liquid-glass"
        base = Path("/usr/share/plasma/desktoptheme/klassy-dark")
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            installer.install(root, ["glass-style", "klassy", "color-schemes", "plasma-theme"], False, source, base, True, "dark")
            values = installer.parse_ini_text((root / ".config/kdeglobals").read_text())
            plasma = installer.parse_ini_text((root / ".config/plasmarc").read_text())
            self.assertEqual(values[("General", "ColorScheme")], "GlassDarkCustom")
            self.assertEqual(plasma[("Theme", "name")], "klassy-glass")
            installer.uninstall(root, False)

    def test_selection_conflict_blocks_asset_removal_and_can_be_resolved(self):
        source = Path.home() / "Git/plasma-liquid-glass"
        base = Path("/usr/share/plasma/desktoptheme/klassy-dark")
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            selected = ["glass-style", "klassy", "color-schemes", "plasma-theme"]
            installer.install(root, selected, False, source, base, True, "light")
            globals_path = root / ".config/kdeglobals"
            globals_path.write_text(globals_path.read_text().replace("ColorScheme=GlassLightCustom", "ColorScheme=MyChoice"))
            theme_file = root / ".local/share/plasma/desktoptheme/klassy-glass/metadata.json"
            self.assertEqual(installer.uninstall(root, False), 1)
            self.assertTrue(theme_file.exists(), "theme assets stay installed while a selector conflict remains")
            self.assertNotIn(("KDE", "widgetStyle"), installer.parse_ini_text(globals_path.read_text()))
            globals_path.write_text(globals_path.read_text().replace("ColorScheme=MyChoice", "ColorScheme=GlassLightCustom"))
            self.assertEqual(installer.uninstall(root, False), 0)
            self.assertFalse(theme_file.exists())
            self.assertFalse((root / installer.STATE_REL).exists())

    def test_persistent_backup_is_validated_immutable_and_reused_after_reinstall(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            installer.install(root, ["glass-style"], False)
            backup_path = root / appearance_backup.BACKUP_REL
            first = backup_path.read_bytes()
            snapshot = json.loads(first)
            appearance_backup.validate_snapshot(snapshot)
            self.assertIn(".config/glassrc", snapshot["configs"])
            self.assertIn(".local/share/color-schemes/GlassDarkCustom.colors", snapshot["files"])
            installer.uninstall(root, False)
            installer.install(root, ["glass-style"], False)
            self.assertEqual(backup_path.read_bytes(), first)

    def test_corrupt_backup_blocks_uninstall_without_removing_assets(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            installer.install(root, ["glass-style"], False)
            backup_path = root / appearance_backup.BACKUP_REL
            backup_path.write_text(backup_path.read_text().replace('"integrity_sha256"', '"tampered_checksum"'))
            with self.assertRaisesRegex(ValueError, "checksum"):
                installer.uninstall(root, False)
            self.assertTrue((root / ".config/glassrc").exists())
            self.assertTrue((root / installer.STATE_REL).exists())

    def test_complete_palette_restore_preserves_unrelated_kdeglobals_edits(self):
        source = Path.home() / "Git/plasma-liquid-glass"
        base = Path("/usr/share/plasma/desktoptheme/klassy-dark")
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            self._seed_breeze(root)
            original = (
                "[KDE]\nwidgetStyle=Breeze\n\n[General]\nColorScheme=Breeze\n\n"
                "[Colors:Window]\nBackgroundNormal=12,34,56\nForegroundNormal=210,220,230\n"
                "\n[Colors:View]\nBackgroundNormal=44,55,66\nForegroundNormal=200,201,202\n"
                "\n[Unrelated]\nKeep=before\n"
            )
            config = root / ".config/kdeglobals"
            config.parent.mkdir(parents=True)
            config.write_text(original)
            selected = ["glass-style", "klassy", "color-schemes", "plasma-theme"]
            installer.install(root, selected, False, source, base, True, "dark")
            installed_text = config.read_text().replace("Keep=before", "Keep=user-change")
            config.write_text(installed_text)
            self.assertEqual(installer.uninstall(root, False), 0)
            restored = installer.parse_ini_text(config.read_text())
            expected = installer.parse_ini_text(original)
            for key, value in expected.items():
                if key == ("Unrelated", "Keep"):
                    continue
                self.assertEqual(restored.get(key), value, key)
            self.assertEqual(restored[("Unrelated", "Keep")], "user-change")
            self.assertFalse(any(section.startswith("Colors:") and value in {"255,255,255", "0,0,0,0"}
                                 for (section, _), value in restored.items()))

    def test_initially_absent_palette_and_selection_keys_are_removed_again(self):
        source = Path.home() / "Git/plasma-liquid-glass"
        base = Path("/usr/share/plasma/desktoptheme/klassy-dark")
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            self._seed_breeze(root)
            selected = ["glass-style", "klassy", "color-schemes", "plasma-theme"]
            installer.install(root, selected, False, source, base, True, "light")
            config = root / ".config/kdeglobals"
            self.assertEqual(installer.uninstall(root, False), 0)
            if config.exists():
                values = installer.parse_ini_text(config.read_text())
                self.assertNotIn(("General", "ColorScheme"), values)
                self.assertFalse(any(section.startswith("Colors:") for section, _ in values))

    def test_interrupted_install_leaves_recovery_plan_and_can_be_uninstalled(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            real_write = installer.write_bytes
            calls = 0

            def interrupt_after_first(path, data, dry_run):
                nonlocal calls
                calls += 1
                if calls == 2:
                    raise OSError("simulated interruption")
                return real_write(path, data, dry_run)

            with patch.object(installer, "write_bytes", side_effect=interrupt_after_first):
                with self.assertRaisesRegex(OSError, "simulated interruption"):
                    installer.install(root, ["glass-style", "klassy"], False)
            self.assertTrue((root / installer.STATE_REL).exists())
            self.assertEqual(installer.uninstall(root, False), 0)
            self.assertFalse((root / ".config/glassrc").exists())

    def test_explicit_breeze_recovery_does_not_request_layout_reset(self):
        with patch.object(installer.shutil, "which", return_value="plasma-apply-lookandfeel") as which:
            with patch.object(installer.subprocess, "run", return_value=SimpleNamespace(returncode=0, stdout="", stderr="")) as run:
                self.assertTrue(installer._apply_breeze_global_theme(Path.home(), False))
        self.assertEqual(run.call_args.args[0], ["plasma-apply-lookandfeel", "--apply", "org.kde.breeze.desktop"])
        self.assertNotIn("--resetLayout", run.call_args.args[0])


if __name__ == "__main__":
    unittest.main()
