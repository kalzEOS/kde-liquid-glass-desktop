import importlib.util
from pathlib import Path
import tempfile
import unittest


MODULE_PATH = Path(__file__).parents[1] / "installer" / "kde_glass.py"
SPEC = importlib.util.spec_from_file_location("kde_glass", MODULE_PATH)
installer = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(installer)


class InstallerTests(unittest.TestCase):
    def test_complete_install_and_restore_stays_inside_temporary_home(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            components = list(installer.COMPONENTS)
            self.assertEqual(installer.install(root, components, False), 0)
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
