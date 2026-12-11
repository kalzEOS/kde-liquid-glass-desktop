"""Allowlisted global appearance selections managed by this installer."""

from __future__ import annotations

ACTIVATION_COMPONENTS = frozenset({"glass-style", "klassy", "color-schemes", "plasma-theme"})

APPEARANCE_SELECTIONS = {
    "light": {
        ".config/kdeglobals": {
            ("KDE", "widgetStyle"): "Glass",
            ("General", "ColorScheme"): "GlassLightCustom",
        },
        ".config/kwinrc": {
            ("org.kde.kdecoration2", "library"): "org.kde.klassy",
            ("org.kde.kdecoration2", "theme"): "Klassy",
        },
        ".config/plasmarc": {("Theme", "name"): "klassy-glass-light"},
    },
    "dark": {
        ".config/kdeglobals": {
            ("KDE", "widgetStyle"): "Glass",
            ("General", "ColorScheme"): "GlassDarkCustom",
        },
        ".config/kwinrc": {
            ("org.kde.kdecoration2", "library"): "org.kde.klassy",
            ("org.kde.kdecoration2", "theme"): "Klassy",
        },
        ".config/plasmarc": {("Theme", "name"): "klassy-glass"},
    },
}

KONSOLE_DEFAULT = {
    ".config/konsolerc": {("Desktop Entry", "DefaultProfile"): "Glassy.profile"},
}


def validate_activation(components: list[str], variant: str) -> None:
    missing = ACTIVATION_COMPONENTS - set(components)
    if missing:
        raise ValueError(
            "Appearance activation requires components: " + ", ".join(sorted(missing))
        )
    if variant not in APPEARANCE_SELECTIONS:
        raise ValueError(f"Unknown appearance variant: {variant}")
