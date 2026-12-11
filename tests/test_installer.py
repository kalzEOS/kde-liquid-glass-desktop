from pathlib import Path
import tempfile
import unittest
import gzip
import shutil


from installer import kde_glass as installer
from installer import plasma_theme


class InstallerTests(unittest.TestCase):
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
            installer.install(root, ["konsole"], False)
            self.assertNotEqual(target.read_bytes(), b"previous scheme\n")
            installer.uninstall(root, False)
            self.assertEqual(target.read_bytes(), b"previous scheme\n")
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            target = root / ".local/share/konsole/Glassy.colorscheme"
            installer.install(root, ["konsole"], False)
            installer.uninstall(root, False)
            self.assertFalse(target.exists())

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


if __name__ == "__main__":
    unittest.main()
