# KDE Liquid Glass Desktop

Bring transparent surfaces, glass refraction, and light and dark themes to KDE Plasma 6. Built on existing open-source KDE components, with a modular installer that backs up your appearance settings and restores them when you uninstall.

> **v0.1.0 Beta:** Public preview. Installation and restoration have been tested on clean and customized KDE accounts. A formal release tag has not yet been published.

## Screenshots

![Dark KDE desktop with Liquid Glass transparency and the Glassy Konsole profile](assets/screenshots/dark-glass-desktop-showcase.png)

### Light variant

![Light KDE desktop variant with Liquid Glass transparency](assets/screenshots/light-variant-desktop.png)

### Dark variant

![Dark KDE desktop variant with Liquid Glass transparency](assets/screenshots/dark-variant-desktop.png)

### Glass settings and refraction

![Light desktop showing KWin Glass effect settings](assets/screenshots/light-glass-effect-settings.png)

![KWin Glass refraction effect shown across the desktop](assets/screenshots/glass-refraction-effect-demo.png)

Wallpapers, panel and dock layouts, widgets, icons, cursors and applications shown are personal desktop customizations and are not installed by this project.

## Features

- Glass application style and KWin Glass effect configuration.
- Klassy window decorations and generated light/dark Plasma themes.
- Custom light and dark color schemes and a transparent Glassy Konsole profile.
- Component selection, dry-run previews, appearance backups and conflict-aware uninstallation.
- Optional experimental menu readability patches and a notification-only Pacman hook.

The installer makes user-local changes only. It does not modify system files or reset desktop layouts.

## Requirements

Install these dependencies separately before running the installer:

- KDE Plasma 6 and Python 3.10 or newer.
- [Glass application style](https://github.com/4v3ngR/Glass).
- [KWin Glass effect](https://github.com/4v3ngR/kwin-effects-glass).
- [Klassy](https://github.com/paulmcauley/klassy), including its Dark Plasma theme at `/usr/share/plasma/desktoptheme/klassy-dark`.
- Git and network access for downloading the pinned [Plasma Liquid Glass](https://github.com/artyommargaryan/plasma-liquid-glass) artwork, or a compatible local checkout.

Tested reference environment: CachyOS, Plasma/KWin 6.8.4, Qt 6.12.1, KDE Frameworks modules 6.32.0 and Klassy 6.7.3. Other distributions and versions remain untested. Use plugins built for your exact KWin, Qt and Frameworks versions. The installer cannot establish exact binary compatibility for you.

## Installation

Review the [installation guide](docs/INSTALL.md) and dependencies first. A disposable test account is recommended for this beta.

From the repository root, preview the changes:

```sh
python3 installer/kde_glass.py --download-sources --activate --variant dark --dry-run
```

Install and activate the dark variant:

```sh
python3 installer/kde_glass.py --download-sources --activate --variant dark
```

Press Enter at the component prompt to select everything. Replace `dark` with `light` for the light variant. Omit `--activate` if you prefer to select the appearance manually; the interactive installer may ask whether to activate it.

The installer downloads and validates pinned artwork, generates the Plasma themes, and creates a dedicated Konsole profile if selected. Log out and back in if the appearance does not refresh.

## Uninstallation

```sh
python3 installer/kde_glass.py --uninstall --dry-run
python3 installer/kde_glass.py --uninstall
```

The installer backs up the original appearance before making changes. Uninstallation restores managed settings and assets while preserving unrelated changes, including wallpaper and panel layout. Conflicts are reported rather than silently overwritten.

The original snapshot is retained after uninstall and reused by subsequent installations. Restoration after changing the baseline between separate installations has not yet been tested. See [maintenance and recovery](docs/MAINTENANCE.md) for details.

An explicit `--fallback-breeze` option is available for recovery; it does not request a layout reset. This fallback has automated coverage but is not yet tested in a live Plasma session.

## Known limitations

- Some Qt applications, including DuckStation, RPCS3 and PCSX2, may show black backgrounds or unreadable text when following the system theme. Select a built-in light or dark theme in the affected application's settings instead. This is a compatibility limitation of transparent palette values, not a confirmed upstream bug. qBittorrent has rendered correctly in testing.
- External Glass plugins must be installed separately. Exact installed source revisions and build provenance are not fully verified.
- Other distributions, dependency installation on a fresh system, and additional Plasma/Qt versions still need testing.
- Optional Qt Quick and Kirigami menu patches are experimental, manual and not required. See the [system patch guide](docs/ADVANCED.md#3-optional-experimental-system-level-menu-patches). Never reuse incompatible compiled plugins.

## Documentation

- [v0.1.0 Beta release notes](docs/RELEASE_NOTES_v0.1.0-beta.md)
- [Installation and optional patches](docs/INSTALL.md)
- [Reference settings](configs/REFERENCE.md)
- [Troubleshooting](docs/TROUBLESHOOTING.md)
- [Maintenance and recovery](docs/MAINTENANCE.md)
- [Credits and licensing](docs/CREDITS.md)

## License

Original project contributions are licensed under [GPL-3.0-only](LICENSE). Third-party components retain their respective licenses and attribution.

This is an independent community customization, not an official KDE or Apple project.
