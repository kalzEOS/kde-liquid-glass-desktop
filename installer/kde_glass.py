#!/usr/bin/env python3
"""Install and remove the reviewed user-local KDE Liquid Glass subset."""

from __future__ import annotations

import argparse
import base64
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
STATE_REL = Path(".local/state/kde-liquid-glass/installer-state.json")
DEFAULT_PLASMA_BASE = Path("/usr/share/plasma/desktoptheme/klassy-dark")
try:
    from .appearance import APPEARANCE_SELECTIONS, KONSOLE_DEFAULT, validate_activation
    from .backup import BACKUP_REL, build_snapshot, load_persistent, original_config_value, original_file, persist_or_load
    from .palette import apply_scheme, find_scheme_text, palette_from_text, replace_palette, restore_saved_palette, scheme_available
    from .plasma_theme import BASE_FILE_WHITELIST, generate_themes
    from .sources import download_pinned_source
except ImportError:  # Direct `python3 installer/kde_glass.py` execution.
    from appearance import APPEARANCE_SELECTIONS, KONSOLE_DEFAULT, validate_activation
    from backup import BACKUP_REL, build_snapshot, load_persistent, original_config_value, original_file, persist_or_load
    from palette import apply_scheme, find_scheme_text, palette_from_text, replace_palette, restore_saved_palette, scheme_available
    from plasma_theme import BASE_FILE_WHITELIST, generate_themes
    from sources import download_pinned_source

COMPONENTS = {
    "glass-style": {"configs": [("configs/glassrc", ".config/glassrc")]},
    "klassy": {"configs": [("configs/klassyrc", ".config/klassy/klassyrc")]},
    "kwin-glass": {"configs": [("configs/kwin-glass.ini", ".config/kwinrc")]},
    "color-schemes": {"files": [
        ("assets/color-schemes/GlassDarkCustom.colors", ".local/share/color-schemes/GlassDarkCustom.colors"),
        ("assets/color-schemes/GlassLightCustom.colors", ".local/share/color-schemes/GlassLightCustom.colors"),
    ]},
    "konsole": {"files": [
        ("assets/konsole/Glassy.colorscheme", ".local/share/konsole/Glassy.colorscheme"),
        ("assets/konsole/Glassy.profile", ".local/share/konsole/Glassy.profile"),
    ]},
    "plasma-theme": {"generated": True},
}


def backup_scope() -> tuple[dict[str, set[tuple[str, str]]], set[str]]:
    config_keys: dict[str, set[tuple[str, str]]] = {}
    for spec in COMPONENTS.values():
        for source_name, target_name in spec.get("configs", []):
            config_keys.setdefault(target_name, set()).update(load_desired(ROOT / source_name))
    for selections in APPEARANCE_SELECTIONS.values():
        for target_name, desired in selections.items():
            config_keys.setdefault(target_name, set()).update(desired)
    for target_name, desired in KONSOLE_DEFAULT.items():
        config_keys.setdefault(target_name, set()).update(desired)

    files = {target for spec in COMPONENTS.values() for _, target in spec.get("files", [])}
    plasma_files = set(BASE_FILE_WHITELIST) | {
        "dialogs/background.svgz",
        "LICENSE-PLASMA-LIQUID-GLASS",
        "ATTRIBUTION.txt",
    }
    for theme in ("klassy-glass", "klassy-glass-light"):
        files.update(f".local/share/plasma/desktoptheme/{theme}/{name}" for name in plasma_files)
    return config_keys, files


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def parse_ini_text(text: str) -> dict[tuple[str, str], str]:
    found: dict[tuple[str, str], str] = {}
    section = ""
    for line in text.splitlines():
        stripped = line.strip()
        if stripped.startswith("[") and stripped.endswith("]"):
            section = stripped[1:-1]
        elif "=" in line and not stripped.startswith(("#", ";")):
            key, value = line.split("=", 1)
            found[(section, key.strip())] = value.strip()
    return found


def update_ini(text: str, section: str, key: str, value: str | None) -> str:
    lines = text.splitlines(keepends=True)
    current = ""
    section_seen = False
    key_seen = False
    section_end = len(lines)
    for index, line in enumerate(lines):
        match = re.fullmatch(r"\[([^]]+)\]", line.strip())
        if match:
            if current == section and not key_seen:
                section_end = index
            current = match.group(1)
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


def load_desired(source: Path) -> dict[tuple[str, str], str]:
    values = parse_ini_text(source.read_text(encoding="utf-8"))
    if not values:
        raise ValueError(f"No configuration keys found in {source}")
    return values


def write_bytes(path: Path, data: bytes, dry_run: bool) -> None:
    if not dry_run:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)


def ensure_no_symlink_path(root: Path, relative: Path) -> None:
    cursor = root
    for part in relative.parts:
        cursor = cursor / part
        if cursor.is_symlink():
            raise RuntimeError(f"Refusing symlink target: {relative}")


def install(
    root: Path,
    selected: list[str],
    dry_run: bool,
    plasma_source: Path | None = None,
    plasma_base: Path = DEFAULT_PLASMA_BASE,
    activate: bool = False,
    variant: str = "light",
    download_sources: bool = False,
    source_cache: Path | None = None,
) -> int:
    state_path = root / STATE_REL
    ensure_no_symlink_path(root, STATE_REL)
    if state_path.exists():
        raise RuntimeError(f"Installation state already exists: {state_path}; uninstall first")
    for component in selected:
        spec = COMPONENTS[component]
        for source_name, _ in spec.get("configs", []) + spec.get("files", []):
            if not (ROOT / source_name).is_file():
                raise RuntimeError(f"Required project file is missing: {source_name}")
    if activate:
        validate_activation(selected, variant)
    generated_plasma = {}
    if "plasma-theme" in selected:
        if plasma_source is None:
            if not download_sources:
                raise RuntimeError("plasma-theme needs --plasma-source or --download-sources")
            cache = source_cache or (Path.home() / ".cache/kde-liquid-glass/sources")
            plasma_source = download_pinned_source(cache, dry_run)
        if plasma_source is not None:
            generated_plasma = generate_themes(plasma_base, plasma_source, ROOT / "assets/plasma")
        else:
            print("[dry-run] generate klassy-glass and klassy-glass-light from the pinned source after download")
    config_keys, backup_files = backup_scope()
    backup, backup_path = persist_or_load(
        root, build_snapshot(root, config_keys, backup_files), dry_run
    )

    config_ops: list[dict] = []
    file_ops: list[dict] = []
    entries: list[dict] = []

    def prepare_config(target_name: str, desired: dict[tuple[str, str], str], phase: str | None = None) -> None:
        target = root / target_name
        ensure_no_symlink_path(root, Path(target_name))
        if target.exists() and not target.is_file():
            raise RuntimeError(f"Refusing to replace non-file target: {target_name}")
        current = parse_ini_text(target.read_text(encoding="utf-8") if target.is_file() else "")
        updates = []
        for (section, key), value in desired.items():
            present, before = original_config_value(backup, target_name, section, key)
            original_value = before if present else None
            actual = current.get((section, key))
            if actual not in (original_value, value):
                raise RuntimeError(f"Configuration conflict before install: {target_name} [{section}] {key}")
            updates.append({"section": section, "key": key, "before": original_value, "installed": value})
        entry = {"kind": "config", "target": target_name, "existed": backup["configs"][target_name]["existed"], "keys": updates}
        if phase:
            entry["phase"] = phase
        entries.append(entry)
        config_ops.append({"target": target_name, "desired": desired, "phase": phase})

    grouped_configs: dict[str, dict[tuple[str, str], str]] = {}
    for component in selected:
        for source_name, target_name in COMPONENTS[component].get("configs", []):
            grouped_configs.setdefault(target_name, {}).update(load_desired(ROOT / source_name))
    for target_name, desired in grouped_configs.items():
        prepare_config(target_name, desired)

    selections = dict(KONSOLE_DEFAULT) if "konsole" in selected else {}
    if activate:
        for target_name, desired in APPEARANCE_SELECTIONS[variant].items():
            selections.setdefault(target_name, {}).update(desired)

    color_scheme = None
    if activate:
        color_scheme = selections[".config/kdeglobals"].pop(("General", "ColorScheme"))
        if not selections[".config/kdeglobals"]:
            selections.pop(".config/kdeglobals")
    for target_name, desired in selections.items():
        prepare_config(target_name, desired, phase="selection")

    if activate:
        scheme_relative = f".local/share/color-schemes/{color_scheme}.colors"
        scheme_file = root / scheme_relative
        if not scheme_file.is_file():
            scheme_file = ROOT / "assets/color-schemes" / f"{color_scheme}.colors"
        if not scheme_file.is_file():
            raise RuntimeError(f"Selected KDE color scheme file is unavailable: {color_scheme}")
        palette_entry = {
            "kind": "palette",
            "phase": "selection",
            "target": ".config/kdeglobals",
            "before_scheme": backup["palettes"][".config/kdeglobals"]["scheme"],
            "installed_scheme": color_scheme,
            "before_palette": backup["palettes"][".config/kdeglobals"]["groups"],
            "installed_palette": palette_from_text(scheme_file.read_text(encoding="utf-8")),
        }
        entries.append(palette_entry)

    for component in selected:
        for source_name, target_name in COMPONENTS[component].get("files", []):
            incoming = (ROOT / source_name).read_bytes()
            existed, original = original_file(backup, target_name)
            target = root / target_name
            ensure_no_symlink_path(root, Path(target_name))
            if target.exists() and not target.is_file():
                raise RuntimeError(f"Refusing to replace non-file target: {target_name}")
            actual = target.read_bytes() if target.is_file() else None
            if actual not in (original, incoming):
                raise RuntimeError(f"File conflict before install: {target_name}")
            entry = {"kind": "file", "target": target_name, "before": original.hex() if original is not None else None, "installed_sha256": digest(incoming)}
            entries.append(entry)
            file_ops.append({"target": target_name, "incoming": incoming, "source": source_name})
        if component == "plasma-theme":
            for target_name, incoming in generated_plasma.items():
                existed, original = original_file(backup, target_name)
                target = root / target_name
                ensure_no_symlink_path(root, Path(target_name))
                if target.exists() and not target.is_file():
                    raise RuntimeError(f"Refusing to replace non-file target: {target_name}")
                actual = target.read_bytes() if target.is_file() else None
                if actual not in (original, incoming):
                    raise RuntimeError(f"File conflict before install: {target_name}")
                entries.append({"kind": "file", "target": target_name, "before": original.hex() if original is not None else None, "installed_sha256": digest(incoming)})
                file_ops.append({"target": target_name, "incoming": incoming, "source": None})

    palette_entries = [entry for entry in entries if entry.get("kind") == "palette"]
    entries = (
        [entry for entry in entries if not entry.get("phase")]
        + [entry for entry in entries if entry.get("phase") == "selection" and entry.get("kind") != "palette"]
        + palette_entries
    )

    # Persist the complete recovery plan before touching user appearance settings or assets.
    state = {
        "version": 2,
        "status": "installing",
        "backup": BACKUP_REL.as_posix(),
        "backup_sha256": backup["integrity_sha256"],
        "entries": entries,
    }
    if not dry_run:
        state_path.parent.mkdir(parents=True, exist_ok=True)
        state_path.write_text(json.dumps(state, indent=2) + "\n", encoding="utf-8")

    for operation in (op for op in config_ops if not op["phase"]):
        target_name = operation["target"]
        target = root / target_name
        ensure_no_symlink_path(root, Path(target_name))
        text = target.read_text(encoding="utf-8") if target.is_file() else ""
        updated = text
        for (section, key), value in operation["desired"].items():
            updated = update_ini(updated, section, key, value)
        if updated != text:
            label = "appearance selections" if operation["phase"] else target_name
            print(f"{'[dry-run] ' if dry_run else ''}merge {label} -> {target_name}")
            if dry_run and operation["phase"]:
                for (section, key), value in operation["desired"].items():
                    print(f"[dry-run] set {target_name} [{section}] {key}={value}")
            write_bytes(target, updated.encode(), dry_run)
    for operation in file_ops:
        target_name, incoming = operation["target"], operation["incoming"]
        target = root / target_name
        ensure_no_symlink_path(root, Path(target_name))
        current = target.read_bytes() if target.is_file() else None
        if current != incoming:
            action = f"generate {target_name}" if operation["source"] is None else f"install {operation['source']} -> {target_name}"
            print(f"{'[dry-run] ' if dry_run else ''}{action}")
            write_bytes(target, incoming, dry_run)

    if activate:
        print(f"{'[dry-run] ' if dry_run else ''}apply KDE color scheme {color_scheme}")
        if not dry_run:
            apply_scheme(root, color_scheme, scheme_file=scheme_file)
            current_text = (root / ".config/kdeglobals").read_text(encoding="utf-8")
            palette_entry["installed_palette"] = palette_from_text(current_text)
            state_path.write_text(json.dumps(state, indent=2) + "\n", encoding="utf-8")
    for operation in (op for op in config_ops if op["phase"]):
        target_name = operation["target"]
        target = root / target_name
        ensure_no_symlink_path(root, Path(target_name))
        text = target.read_text(encoding="utf-8") if target.is_file() else ""
        updated = text
        for (section, key), value in operation["desired"].items():
            updated = update_ini(updated, section, key, value)
        if updated != text:
            print(f"{'[dry-run] ' if dry_run else ''}merge appearance selections -> {target_name}")
            if dry_run:
                for (section, key), value in operation["desired"].items():
                    print(f"[dry-run] set {target_name} [{section}] {key}={value}")
            write_bytes(target, updated.encode(), dry_run)
    if not dry_run:
        state["status"] = "installed"
        state_path.write_text(json.dumps(state, indent=2) + "\n", encoding="utf-8")
        print(f"state recorded at {STATE_REL}; original backup retained at {BACKUP_REL}")
    return 0


def _apply_breeze_global_theme(root: Path, dry_run: bool) -> bool:
    """Apply Breeze as an explicit recovery choice without requesting layout reset."""
    if dry_run:
        print("[dry-run] offer/apply Breeze global theme without resetting desktop layout")
        return True
    if root.resolve() != Path.home().resolve():
        print("Breeze global-theme recovery is available only for the live home directory")
        return False
    command = shutil.which("plasma-apply-lookandfeel")
    if not command:
        print("Breeze global-theme recovery unavailable: plasma-apply-lookandfeel was not found")
        return False
    result = subprocess.run(
        [command, "--apply", "org.kde.breeze.desktop"],
        capture_output=True,
        text=True,
        check=False,
    )
    if result.returncode:
        detail = result.stderr.strip() or result.stdout.strip() or "unknown error"
        print(f"Breeze global-theme recovery failed: {detail}")
        return False
    return True


def uninstall(root: Path, dry_run: bool, fallback_breeze: bool = False) -> int:
    state_path = root / STATE_REL
    ensure_no_symlink_path(root, STATE_REL)
    if not state_path.is_file():
        print("No KDE Liquid Glass installation state found; nothing to restore.")
        return 0
    state = json.loads(state_path.read_text(encoding="utf-8"))
    if state.get("version") not in (1, 2):
        raise RuntimeError("Unsupported installation-state version")
    backup = load_persistent(root)
    if state.get("version") == 2:
        if backup is None or backup.get("integrity_sha256") != state.get("backup_sha256"):
            raise RuntimeError("Validated original-appearance backup is missing or does not match installer state")
    entries = state["entries"]
    if state.get("version") == 1 and not any(entry.get("kind") == "palette" for entry in entries):
        globals_entry = next((entry for entry in entries if entry.get("target") == ".config/kdeglobals"), None)
        scheme_item = next((item for item in (globals_entry or {}).get("keys", []) if (item["section"], item["key"]) == ("General", "ColorScheme")), None)
        if scheme_item:
            config = root / ".config/kdeglobals"
            current_text = config.read_text(encoding="utf-8") if config.is_file() else ""
            entries.append({
                "kind": "palette",
                "phase": "selection",
                "target": ".config/kdeglobals",
                "before_scheme": scheme_item["before"],
                "installed_scheme": scheme_item["installed"],
                "before_palette": {},
                "installed_palette": palette_from_text(current_text),
                "before_palette_known": False,
            })
            state["entries"] = entries
            if not dry_run:
                state_path.write_text(json.dumps(state, indent=2) + "\n", encoding="utf-8")
    pending: dict[int, dict] = {index: entry for index, entry in enumerate(entries)}
    selection_conflicts = 0
    conflicts = 0

    def persist_pending() -> None:
        if not dry_run:
            state["entries"] = [pending[i] for i in sorted(pending)]
            state["status"] = "uninstalling"
            state_path.write_text(json.dumps(state, indent=2) + "\n", encoding="utf-8")

    def restore_palette_entry(index: int, entry: dict) -> int:
        target = root / entry["target"]
        ensure_no_symlink_path(root, Path(entry["target"]))
        if target.exists() and not target.is_file():
            print(f"conflict, left unchanged: {entry['target']} is not a regular file")
            return 1
        current_text = target.read_text(encoding="utf-8") if target.is_file() else ""
        current_values = parse_ini_text(current_text)
        current_scheme = current_values.get(("General", "ColorScheme"))
        current_palette = palette_from_text(current_text)
        before_scheme = entry.get("before_scheme")
        installed_scheme = entry.get("installed_scheme")
        before_palette = entry.get("before_palette", {})
        known_before = entry.get("before_palette_known", True)
        expected = entry.get("installed_palette", {})

        if current_scheme == before_scheme and current_palette == before_palette and not entry.get("restore_started"):
            pending.pop(index, None)
            return 0
        accepted = {before_scheme, installed_scheme, entry.get("restore_scheme")}
        if current_scheme not in accepted:
            print(f"conflict, left unchanged: {entry['target']} [General] ColorScheme")
            return 1

        if entry.get("restore_started"):
            restore_scheme = entry["restore_scheme"]
            preserved = {
                (item["section"], item["key"]): item.get("value")
                for item in entry.get("preserved_user_palette", [])
            }
            use_original_palette = entry.get("use_original_palette", bool(before_palette))
        else:
            preserved: dict[tuple[str, str], str | None] = {}
            if current_scheme == installed_scheme:
                all_sections = set(current_palette) | set(expected)
                for section in all_sections:
                    all_keys = set(current_palette.get(section, {})) | set(expected.get(section, {}))
                    for key in all_keys:
                        value = current_palette.get(section, {}).get(key)
                        if value != expected.get(section, {}).get(key):
                            preserved[(section, key)] = value

            original_scheme_available = bool(before_scheme) and scheme_available(root, before_scheme, backup)
            if before_scheme == installed_scheme and backup is not None:
                target_scheme_file = f".local/share/color-schemes/{before_scheme}.colors"
                saved_file = backup.get("files", {}).get(target_scheme_file, {})
                if not saved_file.get("existed"):
                    original_scheme_available = False
                elif saved_file.get("existed"):
                    original_scheme_available = True
                    original_bytes = base64.b64decode(saved_file["data"], validate=True)
                    scheme_target = root / target_scheme_file
                    # Put the original same-name scheme back before KDE applies it.
                    current_file = scheme_target.read_bytes() if scheme_target.is_file() else None
                    installed_file_entry = next((file_entry for file_entry in entries if file_entry.get("kind") == "file" and file_entry.get("target") == target_scheme_file), None)
                    if installed_file_entry and current_file is not None and digest(current_file) == installed_file_entry.get("installed_sha256"):
                        print(f"{'[dry-run] ' if dry_run else ''}restore original color scheme file before applying it: {target_scheme_file}")
                        if not dry_run:
                            scheme_target.write_bytes(original_bytes)
                    elif current_file != original_bytes:
                        original_scheme_available = False
            # An originally absent selector is itself restorable: remove the palette
            # keys instead of manufacturing a new user selection during uninstall.
            restore_scheme = None if before_scheme is None else (before_scheme if original_scheme_available else "Breeze")
            use_original_palette = bool(known_before)
            entry["restore_started"] = True
            entry["restore_scheme"] = restore_scheme
            entry["use_original_palette"] = use_original_palette
            entry["preserved_user_palette"] = [
                {"section": section, "key": key, "value": value}
                for (section, key), value in preserved.items()
            ]
            pending[index] = entry
            persist_pending()

        scheme_text = find_scheme_text(root, restore_scheme, backup) if restore_scheme else None
        try:
            if restore_scheme:
                print(f"{'[dry-run] ' if dry_run else ''}apply original KDE color scheme {restore_scheme}")
                apply_scheme(root, restore_scheme, dry_run=dry_run, scheme_text=scheme_text)
        except (OSError, RuntimeError, ValueError) as error:
            if restore_scheme == "Breeze":
                print(f"Breeze color recovery failed: {error}")
                return 1
            print(f"original color scheme could not be restored; trying Breeze: {error}")
            restore_scheme = "Breeze"
            scheme_text = find_scheme_text(root, restore_scheme, backup)
            entry["restore_scheme"] = restore_scheme
            pending[index] = entry
            persist_pending()
            try:
                apply_scheme(root, restore_scheme, dry_run=dry_run, scheme_text=scheme_text)
            except (OSError, RuntimeError, ValueError) as fallback_error:
                print(f"Breeze color recovery failed: {fallback_error}")
                return 1

        if not dry_run:
            restore_saved_palette(root, before_palette, preserved, restore_scheme, use_original_palette)
        elif restore_scheme != before_scheme:
            print("[dry-run] original color scheme is unavailable; use Breeze as the recovery scheme")
        if restore_scheme and restore_scheme != before_scheme:
            print(f"original color scheme unavailable; restored with Breeze: {restore_scheme}")
        pending.pop(index, None)
        return 0

    def restore(index: int, entry: dict) -> int:
        target = root / entry["target"]
        ensure_no_symlink_path(root, Path(entry["target"]))
        if entry["kind"] == "palette":
            return restore_palette_entry(index, entry)
        if entry["kind"] == "config":
            if not target.is_file():
                pending.pop(index, None)
                return 0
            original_text = target.read_text(encoding="utf-8")
            content = original_text
            values = parse_ini_text(content)
            unresolved = []
            found_conflicts = 0
            for item in reversed(entry["keys"]):
                key = (item["section"], item["key"])
                current = values.get(key)
                if current == item["before"]:
                    continue
                if current != item["installed"]:
                    print(f"conflict, left unchanged: {entry['target']} [{key[0]}] {key[1]}")
                    unresolved.insert(0, item)
                    found_conflicts += 1
                    continue
                content = update_ini(content, *key, item["before"])
                values = parse_ini_text(content)
            if not dry_run and content != original_text:
                if not entry.get("existed") and not parse_ini_text(content):
                    target.unlink()
                else:
                    target.write_text(content, encoding="utf-8")
            print(f"{'[dry-run] ' if dry_run else ''}restore managed keys in {entry['target']}")
            if unresolved:
                pending[index] = {**entry, "keys": unresolved}
            else:
                pending.pop(index, None)
            return found_conflicts
        else:
            if not target.is_file():
                pending.pop(index, None)
                return 0
            current = target.read_bytes()
            previous = bytes.fromhex(entry["before"]) if entry["before"] is not None else None
            if current == previous:
                pending.pop(index, None)
                return 0
            if digest(current) != entry["installed_sha256"]:
                print(f"conflict, left unchanged: {entry['target']} was edited after installation")
                return 1
            print(f"{'[dry-run] ' if dry_run else ''}restore {entry['target']}")
            if not dry_run:
                if previous is None:
                    target.unlink()
                else:
                    target.write_bytes(previous)
            pending.pop(index, None)
            return 0

    selection_indices = [i for i, entry in enumerate(entries) if entry.get("phase") == "selection"]
    for index in reversed(selection_indices):
        selection_conflicts += restore(index, entries[index])
    if selection_conflicts:
        conflicts += selection_conflicts
        if not dry_run:
            persist_pending()
        if not fallback_breeze:
            print("appearance selection conflict(s): use --fallback-breeze to apply Breeze without resetting the desktop layout, or resolve them before removing managed theme assets")
            return 1
        if not _apply_breeze_global_theme(root, dry_run):
            return 1

    # Confirm that no key we changed still selects an asset this uninstall will remove.
    if not dry_run:
        active_references = []
        for entry in entries:
            if entry.get("phase") != "selection":
                continue
            if entry.get("kind") == "palette":
                config = root / entry["target"]
                current = parse_ini_text(config.read_text(encoding="utf-8")) if config.is_file() else {}
                selected_scheme = current.get(("General", "ColorScheme"))
                if entry.get("installed_scheme") != entry.get("before_scheme") and selected_scheme == entry.get("installed_scheme"):
                    active_references.append(f"{entry['target']} [General] ColorScheme={selected_scheme}")
            elif entry.get("kind") == "config":
                config = root / entry["target"]
                current = parse_ini_text(config.read_text(encoding="utf-8")) if config.is_file() else {}
                for item in entry.get("keys", []):
                    if item["installed"] != item["before"] and current.get((item["section"], item["key"])) == item["installed"]:
                        active_references.append(f"{entry['target']} [{item['section']}] {item['key']}={item['installed']}")
        if active_references:
            print("active appearance selections still reference managed assets:")
            for reference in active_references:
                print(f"  {reference}")
            if fallback_breeze and _apply_breeze_global_theme(root, False):
                print("Breeze was applied, but selection references still need review; keeping assets and recovery state")
            else:
                print("keeping managed assets and recovery state; resolve selections before retrying uninstall")
            if not dry_run:
                persist_pending()
            return 1

    for index in range(len(entries) - 1, -1, -1):
        if index in selection_indices or index not in pending:
            continue
        conflicts += restore(index, entries[index])
    if conflicts == 0:
        print(f"{'[dry-run] ' if dry_run else ''}remove installation state")
        if not dry_run:
            state_path.unlink()
    else:
        if not dry_run:
            persist_pending()
        print(f"{conflicts} conflict(s): resolve them, then run uninstall again")
    return 1 if conflicts else 0


def choose_components() -> list[str]:
    names = list(COMPONENTS)
    print("Select user-local components (system patches are manual):")
    for index, name in enumerate(names, 1):
        print(f"  {index}. {name}")
    answer = input("Components, comma-separated [all]: ").strip().lower()
    if not answer or answer == "all":
        return names
    selected = []
    for value in answer.split(","):
        value = value.strip()
        if value.isdigit() and 1 <= int(value) <= len(names):
            value = names[int(value) - 1]
        if value not in COMPONENTS:
            raise ValueError(f"Unknown component: {value}")
        if value not in selected:
            selected.append(value)
    return selected


def check_compatibility(selected: list[str], skip: bool) -> None:
    if skip or "kwin-glass" not in selected:
        return
    binary = shutil.which("kwin_wayland") or shutil.which("kwin_x11")
    if not binary:
        raise RuntimeError("Cannot verify KWin version; install KWin 6 or pass --skip-compatibility after checking manually")
    result = subprocess.run([binary, "--version"], capture_output=True, text=True, check=False)
    output = f"{result.stdout}\n{result.stderr}"
    match = re.search(r"\bKWin\s*[: ]\s*(\d+)\.(\d+)(?:\.(\d+))?", output, re.IGNORECASE)
    if result.returncode != 0 or not match:
        raise RuntimeError("Could not read KWin version; pass --skip-compatibility only after checking manually")
    if match.group(1) != "6":
        raise RuntimeError(f"KWin {match.group(1)} detected; this configuration is for Plasma 6")
    print(f"compatibility check: KWin {match.group(1)}.{match.group(2)} detected; verify the installed Glass effect was built for this exact KWin version")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--uninstall", action="store_true", help="restore files recorded by a prior install")
    parser.add_argument("--fallback-breeze", action="store_true", help="if selection restoration fails, offer Breeze global-theme recovery without resetting the desktop layout")
    parser.add_argument("--components", help="comma-separated component names; omit for interactive selection")
    parser.add_argument("--plasma-source", type=Path, help="clean plasma-liquid-glass checkout at the audited revision")
    parser.add_argument("--download-sources", action="store_true", help="download required pinned upstream sources into the user cache")
    parser.add_argument("--source-cache", type=Path, help="cache directory for downloaded upstream checkouts")
    parser.add_argument("--plasma-base", type=Path, default=DEFAULT_PLASMA_BASE, help="installed Klassy Dark base theme")
    parser.add_argument("--root", type=Path, default=Path.home(), help="target home directory (for isolated testing)")
    parser.add_argument("--dry-run", action="store_true", help="show actions without changing files")
    activation = parser.add_mutually_exclusive_group()
    activation.add_argument("--activate", dest="activate", action="store_true", help="activate Glass style, color scheme, Plasma theme, and Klassy decoration")
    activation.add_argument("--no-activate", dest="activate", action="store_false", help="install assets without changing global appearance selections")
    parser.set_defaults(activate=None)
    parser.add_argument("--variant", choices=("light", "dark"), default="light", help="appearance variant used with --activate")
    parser.add_argument("--skip-compatibility", action="store_true", help="skip KWin version detection after checking compatibility manually")
    args = parser.parse_args(argv)
    try:
        if args.uninstall:
            return uninstall(args.root.resolve(), args.dry_run, args.fallback_breeze)
        selected = [part.strip() for part in args.components.split(",")] if args.components else choose_components()
        if not selected or any(name not in COMPONENTS for name in selected):
            raise ValueError("Choose one or more valid components")
        plasma_source = args.plasma_source
        if args.download_sources and "plasma-theme" not in selected:
            raise ValueError("--download-sources requires the plasma-theme component")
        if args.download_sources and plasma_source is not None:
            raise ValueError("Choose either --plasma-source or --download-sources")
        if "plasma-theme" in selected and plasma_source is None:
            if args.download_sources:
                pass
            elif args.components is None:
                answer = input("Path to the clean pinned checkout, or blank to download it: ").strip()
                if answer:
                    plasma_source = Path(answer)
                else:
                    args.download_sources = input("Download the pinned Plasma Liquid Glass source now? [y/N]: ").strip().lower() in {"y", "yes"}
                    if not args.download_sources:
                        raise ValueError("Provide --plasma-source or choose --download-sources")
            else:
                raise ValueError("plasma-theme needs --plasma-source or --download-sources")
        activate = args.activate
        if activate is None:
            activation_components = {"glass-style", "klassy", "color-schemes", "plasma-theme"}
            if args.components is None and activation_components.issubset(selected):
                activate = input("Activate the Glass appearance selections now? [y/N]: ").strip().lower() in {"y", "yes"}
            else:
                activate = False
        check_compatibility(selected, args.skip_compatibility)
        return install(
            args.root.resolve(), list(dict.fromkeys(selected)), args.dry_run,
            plasma_source, args.plasma_base, activate, args.variant,
            args.download_sources, args.source_cache,
        )
    except (OSError, ValueError, RuntimeError, json.JSONDecodeError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
