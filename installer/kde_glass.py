#!/usr/bin/env python3
"""Install and remove the reviewed user-local KDE Liquid Glass subset."""

from __future__ import annotations

import argparse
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
    from .plasma_theme import generate_themes
except ImportError:  # Direct `python3 installer/kde_glass.py` execution.
    from plasma_theme import generate_themes

COMPONENTS = {
    "glass-style": {"configs": [("configs/glassrc", ".config/glassrc")]},
    "klassy": {"configs": [("configs/klassyrc", ".config/klassy/klassyrc")]},
    "kwin-glass": {"configs": [("configs/kwin-glass.ini", ".config/kwinrc")]},
    "color-schemes": {"files": [
        ("assets/color-schemes/GlassDarkCustom.colors", ".local/share/color-schemes/GlassDarkCustom.colors"),
        ("assets/color-schemes/GlassLightCustom.colors", ".local/share/color-schemes/GlassLightCustom.colors"),
    ]},
    "konsole": {"files": [("assets/konsole/Glassy.colorscheme", ".local/share/konsole/Glassy.colorscheme")]},
    "plasma-theme": {"generated": True},
}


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
    generated_plasma = {}
    if "plasma-theme" in selected:
        if plasma_source is None:
            raise RuntimeError("plasma-theme needs --plasma-source pointing to the clean pinned upstream checkout")
        generated_plasma = generate_themes(plasma_base, plasma_source, ROOT / "assets/plasma")
    entries: list[dict] = []
    for component in selected:
        spec = COMPONENTS[component]
        for source_name, target_name in spec.get("configs", []):
            source = ROOT / source_name
            target = root / target_name
            ensure_no_symlink_path(root, Path(target_name))
            desired = load_desired(source)
            existed = target.exists()
            before_text = target.read_text(encoding="utf-8") if existed else ""
            current = parse_ini_text(before_text)
            updates = []
            after_text = before_text
            for (section, key), value in desired.items():
                updates.append({"section": section, "key": key, "before": current.get((section, key)), "installed": value})
                after_text = update_ini(after_text, section, key, value)
            if after_text != before_text:
                print(f"{'[dry-run] ' if dry_run else ''}merge {source_name} -> {target_name}")
                write_bytes(target, after_text.encode(), dry_run)
            entries.append({"kind": "config", "target": target_name, "existed": existed, "keys": updates})
        for source_name, target_name in spec.get("files", []):
            source = ROOT / source_name
            target = root / target_name
            ensure_no_symlink_path(root, Path(target_name))
            incoming = source.read_bytes()
            original = target.read_bytes() if target.is_file() else None
            if target.exists() and not target.is_file():
                raise RuntimeError(f"Refusing to replace non-file target: {target_name}")
            if original != incoming:
                print(f"{'[dry-run] ' if dry_run else ''}install {source_name} -> {target_name}")
                write_bytes(target, incoming, dry_run)
            entries.append({"kind": "file", "target": target_name, "before": original.hex() if original is not None else None, "installed_sha256": digest(incoming)})
        if component == "plasma-theme":
            for target_name, incoming in generated_plasma.items():
                target = root / target_name
                ensure_no_symlink_path(root, Path(target_name))
                original = target.read_bytes() if target.is_file() else None
                if target.exists() and not target.is_file():
                    raise RuntimeError(f"Refusing to replace non-file target: {target_name}")
                if original != incoming:
                    print(f"{'[dry-run] ' if dry_run else ''}generate {target_name}")
                    write_bytes(target, incoming, dry_run)
                entries.append({"kind": "file", "target": target_name, "before": original.hex() if original is not None else None, "installed_sha256": digest(incoming)})
    if not dry_run:
        state_path.parent.mkdir(parents=True, exist_ok=True)
        state_path.write_text(json.dumps({"version": 1, "entries": entries}, indent=2) + "\n", encoding="utf-8")
        print(f"state recorded at {STATE_REL}")
    return 0


def uninstall(root: Path, dry_run: bool) -> int:
    state_path = root / STATE_REL
    ensure_no_symlink_path(root, STATE_REL)
    if not state_path.is_file():
        print("No KDE Liquid Glass installation state found; nothing to restore.")
        return 0
    state = json.loads(state_path.read_text(encoding="utf-8"))
    if state.get("version") != 1:
        raise RuntimeError("Unsupported installation-state version")
    conflicts = 0
    for entry in reversed(state["entries"]):
        target = root / entry["target"]
        ensure_no_symlink_path(root, Path(entry["target"]))
        if entry["kind"] == "config":
            if not target.is_file():
                continue
            original_text = target.read_text(encoding="utf-8")
            content = original_text
            values = parse_ini_text(content)
            for item in reversed(entry["keys"]):
                key = (item["section"], item["key"])
                if values.get(key) != item["installed"]:
                    print(f"conflict, left unchanged: {entry['target']} [{key[0]}] {key[1]}")
                    conflicts += 1
                    continue
                content = update_ini(content, *key, item["before"])
                values = parse_ini_text(content)
            if not dry_run and content != original_text:
                if not entry.get("existed") and not parse_ini_text(content):
                    target.unlink()
                else:
                    target.write_text(content, encoding="utf-8")
            print(f"{'[dry-run] ' if dry_run else ''}restore managed keys in {entry['target']}")
        else:
            if not target.is_file():
                continue
            current = target.read_bytes()
            if digest(current) != entry["installed_sha256"]:
                print(f"conflict, left unchanged: {entry['target']} was edited after installation")
                conflicts += 1
                continue
            previous = bytes.fromhex(entry["before"]) if entry["before"] is not None else None
            print(f"{'[dry-run] ' if dry_run else ''}restore {entry['target']}")
            if not dry_run:
                if previous is None:
                    target.unlink()
                else:
                    target.write_bytes(previous)
    if conflicts == 0:
        print(f"{'[dry-run] ' if dry_run else ''}remove installation state")
        if not dry_run:
            state_path.unlink()
    else:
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
    parser.add_argument("--components", help="comma-separated component names; omit for interactive selection")
    parser.add_argument("--plasma-source", type=Path, help="clean plasma-liquid-glass checkout at the audited revision")
    parser.add_argument("--plasma-base", type=Path, default=DEFAULT_PLASMA_BASE, help="installed Klassy Dark base theme")
    parser.add_argument("--root", type=Path, default=Path.home(), help="target home directory (for isolated testing)")
    parser.add_argument("--dry-run", action="store_true", help="show actions without changing files")
    parser.add_argument("--skip-compatibility", action="store_true", help="skip KWin version detection after checking compatibility manually")
    args = parser.parse_args(argv)
    try:
        if args.uninstall:
            return uninstall(args.root.resolve(), args.dry_run)
        selected = [part.strip() for part in args.components.split(",")] if args.components else choose_components()
        if not selected or any(name not in COMPONENTS for name in selected):
            raise ValueError("Choose one or more valid components")
        plasma_source = args.plasma_source
        if "plasma-theme" in selected and plasma_source is None:
            answer = input("Path to the clean pinned plasma-liquid-glass checkout: ").strip()
            plasma_source = Path(answer) if answer else None
        check_compatibility(selected, args.skip_compatibility)
        return install(args.root.resolve(), list(dict.fromkeys(selected)), args.dry_run, plasma_source, args.plasma_base)
    except (OSError, ValueError, RuntimeError, json.JSONDecodeError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
