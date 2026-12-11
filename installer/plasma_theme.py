"""Generate the two Klassy Glass Plasma themes from installed/source assets."""

from __future__ import annotations

import gzip
import hashlib
import json
from pathlib import Path
import re
import subprocess
import xml.etree.ElementTree as ET

UPSTREAM_URL = "https://github.com/artyommargaryan/plasma-liquid-glass.git"
UPSTREAM_REVISION = "b03d2ee9bbdbfbb0e5b58de9011bc75d60862c11"
PANEL_SHA256 = "4848931e2f8ab9bf9c8676ec4cf9e404d09f897a41c63014493e67b8beb82e6d"
DIALOG_SHA256 = "1dedd1786f211617c3ffd94719a017933e322bde99e122eccb66c9f04446c372"
PANEL_SOURCE = Path("theme/WhiteSur-dark/widgets/panel-background.svgz")
DIALOG_SOURCE = Path("theme/WhiteSur-dark/dialogs/background.svgz")
LICENSE_SOURCE = Path("LICENSE")
EXPECTED_THEME_IDS = {
    "klassy-glass": "klassy-glass",
    "klassy-glass-light": "klassy-glass-light",
}
BASE_FILE_WHITELIST = frozenset({
    "colors",
    "metadata.json",
    "plasmarc",
    "opaque/widgets/panel-background.svgz",
    "solid/widgets/panel-background.svgz",
    "translucent/widgets/panel-background.svgz",
    "widgets/panel-background.svgz",
    "widgets/scrollbar.svgz",
})


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _git(source: Path, *args: str) -> str:
    result = subprocess.run(
        ["git", "-C", str(source), *args],
        capture_output=True,
        text=True,
        check=False,
    )
    if result.returncode:
        raise ValueError(f"Cannot verify Plasma Liquid Glass checkout ({' '.join(args)})")
    return result.stdout.strip()


def verify_upstream(source: Path) -> tuple[bytes, bytes, bytes]:
    source = source.resolve()
    if _git(source, "rev-parse", "HEAD") != UPSTREAM_REVISION:
        raise ValueError(f"Plasma Liquid Glass must be pinned at {UPSTREAM_REVISION}")
    if _git(source, "remote", "get-url", "origin") != UPSTREAM_URL:
        raise ValueError(f"Unexpected Plasma Liquid Glass origin; expected {UPSTREAM_URL}")
    if _git(source, "status", "--porcelain"):
        raise ValueError("Plasma Liquid Glass checkout has local changes; use a clean pinned checkout")

    panel_path = source / PANEL_SOURCE
    dialog_path = source / DIALOG_SOURCE
    license_path = source / LICENSE_SOURCE
    if any(path.is_symlink() or not path.is_file() for path in (panel_path, dialog_path, license_path)):
        raise ValueError("Required upstream artwork/license files are missing or symlinked")
    panel, dialog, license_text = panel_path.read_bytes(), dialog_path.read_bytes(), license_path.read_bytes()
    if sha256(panel) != PANEL_SHA256:
        raise ValueError("WhiteSur-dark panel artwork hash does not match the audited source")
    if sha256(dialog) != DIALOG_SHA256:
        raise ValueError("WhiteSur-dark dialog artwork hash does not match the audited source")
    if b"GNU GENERAL PUBLIC LICENSE" not in license_text or b"Version 3" not in license_text:
        raise ValueError("Upstream license is not the audited GPL-3.0 text")
    return panel, dialog, license_text


def _validate_base(base_theme: Path) -> dict[str, bytes]:
    if base_theme.is_symlink():
        raise ValueError("Refusing symlink for Klassy base theme")
    base_theme = base_theme.resolve()
    if not base_theme.is_dir():
        raise ValueError(f"Klassy base theme is unavailable: {base_theme}")
    metadata_path = base_theme / "metadata.json"
    if metadata_path.is_symlink() or not metadata_path.is_file():
        raise ValueError("Klassy base theme has no regular metadata.json")
    try:
        metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        raise ValueError("Klassy base theme metadata is invalid") from error
    plugin = metadata.get("KPlugin", {})
    if plugin.get("Id") != "klassy-dark" or plugin.get("License", "").upper() != "LGPL":
        raise ValueError("Base theme must identify as the LGPL Klassy Dark theme")
    files: dict[str, bytes] = {}
    for path in sorted(base_theme.rglob("*")):
        relative = path.relative_to(base_theme)
        if path.is_symlink():
            raise ValueError(f"Refusing symlink in base theme: {relative}")
        if path.is_file():
            name = relative.as_posix()
            if name not in BASE_FILE_WHITELIST:
                raise ValueError(f"Unexpected file in Klassy base theme: {name}")
            files[name] = path.read_bytes()
    missing = BASE_FILE_WHITELIST - files.keys()
    if missing:
        raise ValueError(f"Klassy base theme is missing allowlisted file: {sorted(missing)[0]}")
    return files


def _dialog_artwork(source: bytes) -> bytes:
    try:
        raw = gzip.decompress(source)
        ET.fromstring(raw)
    except (OSError, ET.ParseError) as error:
        raise ValueError("Upstream dialog artwork is not valid SVGZ") from error

    gradient = re.compile(rb'<linearGradient\b(?=[^>]*\bid=["\']launcherGrad["\'])[^>]*>.*?</linearGradient>', re.DOTALL)
    matches = list(gradient.finditer(raw))
    if len(matches) != 1:
        raise ValueError("Expected exactly one launcherGrad linear gradient")
    section = matches[0].group(0)
    stop_opacity = re.compile(rb"stop-opacity:[^;\"']+")
    if len(stop_opacity.findall(section)) != 3:
        raise ValueError("launcherGrad stop-opacity structure differs from the audited artwork")
    patched_section = stop_opacity.sub(b"stop-opacity:0", section)
    raw = raw[:matches[0].start()] + patched_section + raw[matches[0].end():]

    for group_id in (b"top", b"topleft", b"topright"):
        pattern = re.compile(rb'<g\b(?=[^>]*\bid="' + group_id + rb'")[^>]*>(?P<body>.*?)</g>', re.DOTALL)
        group_matches = list(pattern.finditer(raw))
        if len(group_matches) != 1:
            raise ValueError(f"Expected exactly one {group_id.decode()} group")
        match = group_matches[0]
        body = match.group("body")
        needle = b"opacity:1;fill:#000000"
        if body.count(needle) != 1:
            raise ValueError(f"Unexpected black fill structure inside {group_id.decode()} group")
        patched = body.replace(needle, b"opacity:0;fill:#000000", 1)
        raw = raw[:match.start("body")] + patched + raw[match.end("body"):]

    try:
        ET.fromstring(raw)
    except ET.ParseError as error:
        raise ValueError("Modified dialog artwork is not valid SVG") from error
    return gzip.compress(raw, compresslevel=9, mtime=0)


def generate_themes(base_theme: Path, upstream: Path, template_root: Path) -> dict[str, bytes]:
    """Return theme-relative output paths and bytes without writing to disk."""
    panel, upstream_dialog, license_text = verify_upstream(upstream)
    base_files = _validate_base(base_theme)
    dialog = _dialog_artwork(upstream_dialog)
    attribution = (
        "Generated from the installed Klassy Dark Plasma theme by Paul A. McAuley.\n"
        "Panel and popup artwork: Plasma Liquid Glass by artyommargaryan, derived from WhiteSur KDE artwork by vinceliuice.\n"
        f"Source: {UPSTREAM_URL.removesuffix('.git')}\n"
        f"Source revision: {UPSTREAM_REVISION}\n"
        "Artwork license: GNU GPL version 3. The dialog artwork has the documented local opacity modifications.\n"
    ).encode("utf-8")

    outputs: dict[str, bytes] = {}
    for theme_name, expected_id in EXPECTED_THEME_IDS.items():
        prefix = Path(".local/share/plasma/desktoptheme") / theme_name
        theme_files = dict(base_files)
        for relative in ("colors", "metadata.json"):
            template = template_root / theme_name / relative
            if template.is_symlink() or not template.is_file():
                raise ValueError(f"Missing reviewed {theme_name} template: {relative}")
            theme_files[relative] = template.read_bytes()
        try:
            metadata = json.loads(theme_files["metadata.json"].decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as error:
            raise ValueError(f"Invalid {theme_name} metadata template") from error
        if metadata.get("KPlugin", {}).get("Id") != expected_id:
            raise ValueError(f"Theme metadata id mismatch for {theme_name}")
        theme_files["widgets/panel-background.svgz"] = panel
        theme_files["translucent/widgets/panel-background.svgz"] = panel
        theme_files["dialogs/background.svgz"] = dialog
        theme_files["LICENSE-PLASMA-LIQUID-GLASS"] = license_text
        theme_files["ATTRIBUTION.txt"] = attribution
        for relative, data in theme_files.items():
            outputs[(prefix / relative).as_posix()] = data
    return outputs
