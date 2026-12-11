"""Private, integrity-checked snapshot of settings and files this project manages."""

from __future__ import annotations

import base64
import hashlib
import json
import os
from pathlib import Path
import tempfile

BACKUP_REL = Path(".local/state/kde-liquid-glass/original-appearance.json")


def _parse_ini(text: str) -> dict[tuple[str, str], str]:
    values = {}
    section = ""
    for line in text.splitlines():
        stripped = line.strip()
        if stripped.startswith("[") and stripped.endswith("]"):
            section = stripped[1:-1]
        elif "=" in line and not stripped.startswith(("#", ";")):
            key, value = line.split("=", 1)
            values[(section, key.strip())] = value.strip()
    return values


def palette_from_text(text: str) -> dict[str, dict[str, str]]:
    values = _parse_ini(text)
    palette: dict[str, dict[str, str]] = {}
    for (section, key), value in values.items():
        if section.startswith("Colors:"):
            palette.setdefault(section, {})[key] = value
    return palette


def scheme_from_text(text: str) -> str | None:
    return _parse_ini(text).get(("General", "ColorScheme"))


def _canonical(value: dict) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":")).encode("utf-8")


def _digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _read_regular(root: Path, relative: str) -> bytes | None:
    path = root / relative
    if path.is_symlink():
        raise ValueError(f"Refusing symlink in appearance backup target: {relative}")
    if not path.exists():
        return None
    if not path.is_file():
        raise ValueError(f"Appearance backup target is not a regular file: {relative}")
    return path.read_bytes()


def build_snapshot(
    root: Path,
    config_keys: dict[str, set[tuple[str, str]]],
    file_targets: set[str],
    konsole_directory: str = ".local/share/konsole",
    colors_directory: str = ".local/share/color-schemes",
) -> dict:
    configs = {}
    for relative, keys in sorted(config_keys.items()):
        data = _read_regular(root, relative)
        values = _parse_ini(data.decode("utf-8")) if data is not None else {}
        configs[relative] = {
            "existed": data is not None,
            "keys": [
                {
                    "section": section,
                    "key": key,
                    "present": (section, key) in values,
                    "value": values.get((section, key)),
                }
                for section, key in sorted(keys)
            ],
        }

    kdeglobals = _read_regular(root, ".config/kdeglobals")
    palettes = {
        ".config/kdeglobals": {
            "existed": kdeglobals is not None,
            "scheme": scheme_from_text(kdeglobals.decode("utf-8")) if kdeglobals is not None else None,
            "groups": palette_from_text(kdeglobals.decode("utf-8")) if kdeglobals is not None else {},
        }
    }

    targets = set(file_targets)
    for directory, suffixes in ((konsole_directory, (".profile", ".colorscheme")), (colors_directory, (".colors",))):
        base = root / directory
        if base.is_symlink():
            raise ValueError(f"Refusing symlink in appearance backup directory: {directory}")
        if base.is_dir():
            for path in base.iterdir():
                if path.is_symlink():
                    raise ValueError(f"Refusing symlink in appearance backup target: {path.relative_to(root)}")
                if path.is_file() and path.suffix in suffixes:
                    targets.add(path.relative_to(root).as_posix())

    files = {}
    for relative in sorted(targets):
        data = _read_regular(root, relative)
        files[relative] = {
            "existed": data is not None,
            "data": base64.b64encode(data).decode("ascii") if data is not None else None,
            "sha256": _digest(data) if data is not None else None,
        }
    return {
        "version": 1,
        "configs": configs,
        "palettes": palettes,
        "files": files,
        "created_files": [path for path, item in files.items() if not item["existed"]],
        "created_config_files": [path for path, item in configs.items() if not item["existed"]],
    }


def validate_snapshot(snapshot: dict) -> None:
    if snapshot.get("version") != 1:
        raise ValueError("Unsupported original-appearance backup version")
    for relative, item in snapshot.get("files", {}).items():
        data = base64.b64decode(item["data"], validate=True) if item.get("existed") else None
        if item.get("existed"):
            if data is None or _digest(data) != item.get("sha256"):
                raise ValueError(f"Original-appearance backup failed integrity validation: {relative}")
        elif item.get("data") is not None or item.get("sha256") is not None:
            raise ValueError(f"Invalid absent-file record in original-appearance backup: {relative}")
    for relative, item in snapshot.get("configs", {}).items():
        if not isinstance(item.get("keys"), list) or not isinstance(item.get("existed"), bool):
            raise ValueError(f"Invalid config record in original-appearance backup: {relative}")
        for saved in item["keys"]:
            if not isinstance(saved.get("section"), str) or not isinstance(saved.get("key"), str):
                raise ValueError(f"Invalid config key record in original-appearance backup: {relative}")
            if not isinstance(saved.get("present"), bool):
                raise ValueError(f"Invalid config key presence record in original-appearance backup: {relative}")
            if saved["present"] != (saved.get("value") is not None):
                raise ValueError(f"Config key presence and value disagree in original-appearance backup: {relative}")
    if ".config/kdeglobals" not in snapshot.get("palettes", {}):
        raise ValueError("Original-appearance backup has no KDE color palette snapshot")
    expected_created_files = [path for path, item in snapshot["files"].items() if not item["existed"]]
    if sorted(snapshot.get("created_files", [])) != sorted(expected_created_files):
        raise ValueError("Original-appearance backup created-file inventory is inconsistent")
    expected_created_configs = [path for path, item in snapshot["configs"].items() if not item["existed"]]
    if sorted(snapshot.get("created_config_files", [])) != sorted(expected_created_configs):
        raise ValueError("Original-appearance backup created-config inventory is inconsistent")
    palette = snapshot["palettes"][".config/kdeglobals"]
    if not isinstance(palette.get("existed"), bool) or not isinstance(palette.get("groups"), dict):
        raise ValueError("Invalid KDE color palette snapshot")
    payload = {key: value for key, value in snapshot.items() if key != "integrity_sha256"}
    if _digest(_canonical(payload)) != snapshot.get("integrity_sha256"):
        raise ValueError("Original-appearance backup manifest checksum is invalid")


def persist_or_load(root: Path, snapshot: dict, dry_run: bool = False) -> tuple[dict, Path]:
    path = root / BACKUP_REL
    cursor = root
    for part in BACKUP_REL.parts:
        cursor = cursor / part
        if cursor.is_symlink():
            raise ValueError(f"Refusing symlink backup path: {BACKUP_REL}")
    if path.exists():
        if not path.is_file():
            raise ValueError(f"Original-appearance backup path is not a regular file: {path}")
        try:
            existing = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError, UnicodeDecodeError) as error:
            raise ValueError("Original-appearance backup is unreadable; refusing to overwrite it") from error
        validate_snapshot(existing)
        print(f"validated existing original-appearance backup: {BACKUP_REL}")
        return existing, path

    snapshot = dict(snapshot)
    snapshot["integrity_sha256"] = _digest(_canonical(snapshot))
    validate_snapshot(snapshot)
    if dry_run:
        print(f"[dry-run] create and validate original-appearance backup: {BACKUP_REL}")
        return snapshot, path

    path.parent.mkdir(parents=True, exist_ok=True)
    descriptor, temporary_name = tempfile.mkstemp(prefix="original-appearance-", dir=path.parent)
    try:
        os.fchmod(descriptor, 0o600)
        with os.fdopen(descriptor, "w", encoding="utf-8") as stream:
            stream.write(json.dumps(snapshot, sort_keys=True, indent=2) + "\n")
            stream.flush()
            os.fsync(stream.fileno())
        Path(temporary_name).replace(path)
    finally:
        if os.path.exists(temporary_name):
            os.unlink(temporary_name)
    validate_snapshot(json.loads(path.read_text(encoding="utf-8")))
    print(f"created and validated original-appearance backup: {BACKUP_REL}")
    return snapshot, path


def load_persistent(root: Path) -> dict | None:
    path = root / BACKUP_REL
    if not path.exists():
        return None
    if path.is_symlink() or not path.is_file():
        raise ValueError("Original-appearance backup is not a regular file")
    try:
        snapshot = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError, UnicodeDecodeError) as error:
        raise ValueError("Original-appearance backup is unreadable") from error
    validate_snapshot(snapshot)
    return snapshot


def original_config_value(snapshot: dict, relative: str, section: str, key: str) -> tuple[bool, str | None]:
    item = snapshot.get("configs", {}).get(relative)
    if item is None:
        raise ValueError(f"Immutable appearance backup does not cover config file: {relative}")
    for saved in item["keys"]:
        if (saved["section"], saved["key"]) == (section, key):
            return saved["present"], saved.get("value")
    raise ValueError(f"Immutable appearance backup does not cover key: {relative} [{section}] {key}")


def original_file(snapshot: dict, relative: str) -> tuple[bool, bytes | None]:
    item = snapshot.get("files", {}).get(relative)
    if item is None:
        raise ValueError(f"Immutable appearance backup does not cover managed file: {relative}")
    data = base64.b64decode(item["data"], validate=True) if item["existed"] else None
    return item["existed"], data
