"""KDE color-scheme application and allowlisted palette restoration helpers."""

from __future__ import annotations

import os
from pathlib import Path
import re
import shutil
import subprocess

try:
    from .backup import palette_from_text
except ImportError:  # Direct script execution.
    from backup import palette_from_text

PALETTE_GROUP_PREFIX = "Colors:"


def _parse_ini(text: str) -> dict[tuple[str, str], str]:
    found = {}
    section = ""
    for line in text.splitlines():
        stripped = line.strip()
        if stripped.startswith("[") and stripped.endswith("]"):
            section = stripped[1:-1]
        elif "=" in line and not stripped.startswith(("#", ";")):
            key, value = line.split("=", 1)
            found[(section, key.strip())] = value.strip()
    return found


def _update_ini(text: str, section: str, key: str, value: str | None) -> str:
    lines = text.splitlines(keepends=True)
    current = ""
    section_seen = False
    key_seen = False
    section_end = len(lines)
    for index, line in enumerate(lines):
        stripped = line.strip()
        if stripped.startswith("[") and stripped.endswith("]"):
            if current == section and not key_seen:
                section_end = index
            current = stripped[1:-1]
            if current == section:
                section_seen = True
        elif current == section and "=" in line:
            existing, _ = line.split("=", 1)
            if existing.strip() == key:
                key_seen = True
                if value is None:
                    lines[index] = ""
                else:
                    ending = "\n" if line.endswith("\n") else ""
                    lines[index] = f"{existing}={value}{ending}"
                break
    if not key_seen and value is not None:
        if section_seen:
            lines.insert(section_end, f"{key}={value}\n")
        else:
            if lines and not lines[-1].endswith("\n"):
                lines[-1] += "\n"
            if lines and lines[-1].strip():
                lines.append("\n")
            lines.extend([f"[{section}]\n", f"{key}={value}\n"])
    return "".join(lines)


def replace_palette(text: str, palette: dict[str, dict[str, str]], scheme: str | None) -> str:
    desired = {(section, key): value for section, values in palette.items() for key, value in values.items()}
    lines = text.splitlines(keepends=True)
    current_section = ""
    updated_lines = []
    for line in lines:
        stripped = line.strip()
        if stripped.startswith("[") and stripped.endswith("]"):
            current_section = stripped[1:-1]
            if current_section.startswith(PALETTE_GROUP_PREFIX) and current_section not in palette:
                continue
        if current_section.startswith(PALETTE_GROUP_PREFIX):
            if current_section not in palette and not stripped:
                continue
            if "=" in line:
                continue
        updated_lines.append(line)
    updated = "".join(updated_lines)
    for (section, key), value in desired.items():
        updated = _update_ini(updated, section, key, value)
    return _update_ini(updated, "General", "ColorScheme", scheme)


def _scheme_paths(root: Path, name: str) -> list[Path]:
    if not name or Path(name).name != name:
        return []
    paths = [root / ".local/share/color-schemes" / f"{name}.colors"]
    data_dirs = os.environ.get("XDG_DATA_DIRS", "/usr/local/share:/usr/share").split(":")
    paths.extend(Path(directory) / "color-schemes" / f"{name}.colors" for directory in data_dirs if directory)
    paths.append(Path("/usr/share/color-schemes") / f"{name}.colors")
    return paths


def find_scheme_text(root: Path, name: str, backup: dict | None = None) -> str | None:
    for path in _scheme_paths(root, name):
        if path.is_file() and not path.is_symlink():
            try:
                return path.read_text(encoding="utf-8")
            except (OSError, UnicodeDecodeError):
                continue
    target_name = f".local/share/color-schemes/{name}.colors"
    saved = (backup or {}).get("files", {}).get(target_name, {})
    if saved.get("existed"):
        try:
            return __import__("base64").b64decode(saved["data"], validate=True).decode("utf-8")
        except (ValueError, UnicodeDecodeError):
            return None
    return None


def _listed_schemes(root: Path) -> set[str] | None:
    command = shutil.which("plasma-apply-colorscheme")
    if not command:
        return None
    result = subprocess.run([command, "--list-schemes"], capture_output=True, text=True, check=False)
    if result.returncode:
        return None
    names = set()
    for line in result.stdout.splitlines():
        value = line.strip().lstrip("*+ ").strip()
        value = re.sub(r"\s+\((?:current|active).*\)$", "", value, flags=re.IGNORECASE)
        if value and not value.lower().startswith(("available ", "color schemes", "usage:")):
            names.add(value)
    return names


def scheme_available(root: Path, name: str, backup: dict | None = None) -> bool:
    if not name:
        return False
    listed = _listed_schemes(root)
    if listed is not None and name in listed:
        return True
    return find_scheme_text(root, name, backup) is not None


def apply_scheme(
    root: Path,
    name: str,
    dry_run: bool = False,
    scheme_text: str | None = None,
    scheme_file: Path | None = None,
) -> None:
    """Apply through KDE on the live home; use file-level simulation for isolated roots."""
    config = root / ".config/kdeglobals"
    if dry_run:
        print(f"[dry-run] apply KDE color scheme {name}")
        return
    live_root = root.resolve() == Path.home().resolve()
    command = shutil.which("plasma-apply-colorscheme") if live_root else None
    if command:
        result = subprocess.run([command, name], capture_output=True, text=True, check=False)
        if result.returncode:
            detail = result.stderr.strip() or result.stdout.strip() or "unknown error"
            raise RuntimeError(f"KDE could not apply color scheme {name}: {detail}")
        return
    text = scheme_text
    if text is None and scheme_file is not None and scheme_file.is_file():
        text = scheme_file.read_text(encoding="utf-8")
    if text is None:
        text = find_scheme_text(root, name)
    if text is None:
        raise RuntimeError(f"Cannot apply color scheme {name}: its .colors file is unavailable")
    before = config.read_text(encoding="utf-8") if config.is_file() else ""
    updated = replace_palette(before, palette_from_text(text), name)
    config.parent.mkdir(parents=True, exist_ok=True)
    config.write_text(updated, encoding="utf-8")


def restore_saved_palette(
    root: Path,
    before_palette: dict[str, dict[str, str]],
    preserved_user_palette: dict[tuple[str, str], str | None],
    scheme: str | None,
    restore_original_palette: bool = True,
) -> None:
    config = root / ".config/kdeglobals"
    before_text = config.read_text(encoding="utf-8") if config.is_file() else ""
    palette = {section: dict(values) for section, values in before_palette.items()} if restore_original_palette else palette_from_text(before_text)
    for (section, key), value in preserved_user_palette.items():
        values = palette.setdefault(section, {})
        if value is None:
            values.pop(key, None)
        else:
            values[key] = value
    palette = {section: values for section, values in palette.items() if values}
    restored = replace_palette(before_text, palette, scheme)
    config.parent.mkdir(parents=True, exist_ok=True)
    config.write_text(restored, encoding="utf-8")
