# KDE Liquid Glass Desktop

Give KDE Plasma 6 a Liquid Glass look with transparent windows, real-time glass refraction, and matching light and dark themes.

The installer backs up your original appearance so you can try the customization without rebuilding your desktop afterward.

**v0.1.0 Beta** · [Installation guide](docs/INSTALL.md) · [Troubleshooting](docs/TROUBLESHOOTING.md) · [Release notes](docs/RELEASE_NOTES_v0.1.0-beta.md)

![Dark KDE desktop with Liquid Glass transparency and the Glassy Konsole profile](assets/screenshots/dark-glass-desktop-showcase.png)

## Features

- Glass transparency, blur and refraction.
- Matching light and dark Plasma themes and color schemes.
- Klassy window decorations and a transparent Konsole profile.
- Install everything or choose individual components.
- Back up and restore your original appearance without resetting your wallpaper or panel layout.

## Screenshots

| Light variant | Dark variant |
| --- | --- |
| ![Light Glass desktop](assets/screenshots/light-variant-desktop.png) | ![Dark Glass desktop](assets/screenshots/dark-variant-desktop.png) |

<details>
<summary>More screenshots: Glass settings and refraction</summary>

![Glass effect settings](assets/screenshots/light-glass-effect-settings.png)

![Glass refraction demonstration](assets/screenshots/glass-refraction-effect-demo.png)

</details>

Wallpapers, panel layouts, widgets, icons, cursors and applications shown are not included in the installer.

## Requirements

Before installing, you need KDE Plasma 6, Python 3.10 or newer, Git, and these separately installed components:

- [Glass application style](https://github.com/4v3ngR/Glass)
- [KWin Glass effect](https://github.com/4v3ngR/kwin-effects-glass)
- [Klassy](https://github.com/paulmcauley/klassy), including its Dark Plasma theme

The installer downloads the required pinned [Plasma Liquid Glass](https://github.com/artyommargaryan/plasma-liquid-glass) artwork when requested. It does not install system dependencies.

Tested on CachyOS with Plasma/KWin 6.8.4, Qt 6.12.1, Frameworks modules 6.32.0 and Klassy 6.7.3. Other environments are untested. Use plugins built for your exact installed versions.

## Install

After installing the dependencies, follow the [installation guide](docs/INSTALL.md). Trying this beta on a disposable test account first is recommended.

```sh
git clone https://github.com/kalzEOS/kde-liquid-glass-desktop.git
cd kde-liquid-glass-desktop
python3 installer/kde_glass.py --download-sources --activate --variant dark
```

**Press Enter** to select all components, or enter individual menu numbers separated by commas. Replace `dark` with `light` for the light theme. Add `--dry-run` to preview changes without applying them. For a partial installation without automatic desktop activation, use `--no-activate` instead of `--activate`.

Log out and back in to refresh the appearance.

## Uninstall

From the repository directory:

```sh
python3 installer/kde_glass.py --uninstall
```

Log out and back in. Your original managed appearance settings are restored, and unrelated changes are preserved. Conflicts are reported rather than silently overwritten.

The installer keeps and reuses the first recovery snapshot. Restoration after changing the desktop between separate installation cycles is still untested. See [maintenance and recovery](docs/MAINTENANCE.md) for conflicts and the optional Breeze recovery fallback.

## Known limitations

- Some Qt apps (DuckStation, RPCS3 and PCSX2, for example) may show black backgrounds or unreadable text. Choose a built-in light or dark theme in the affected application's settings instead of following the system theme. This is a compatibility limitation, not a confirmed upstream bug. qBittorrent has rendered correctly in testing.
- Other distributions, fresh-system dependency installation and additional KDE/Qt versions still need testing. Exact installed Glass binary provenance is not fully verified.
- Experimental menu patches and the Pacman warning hook are optional. The installer never modifies system files. See [advanced installation](docs/ADVANCED.md).
- The explicit Breeze recovery fallback has automated coverage but has not yet been tested in a live Plasma session.

## Documentation

- [Installation](docs/INSTALL.md)
- [Troubleshooting](docs/TROUBLESHOOTING.md)
- [Advanced installation and optional patches](docs/ADVANCED.md)
- [Maintenance and recovery](docs/MAINTENANCE.md)
- [Reference settings](configs/REFERENCE.md)
- [Credits and licensing](docs/CREDITS.md)
- [Beta release notes](docs/RELEASE_NOTES_v0.1.0-beta.md)

## License and credits

Original contributions are licensed under [GPL-3.0-only](LICENSE). Third-party components retain their respective licenses and attribution. This project builds on the work of the Glass, KWin Glass, Klassy, Plasma Liquid Glass and other upstream developers. See the [full credits](docs/CREDITS.md).

This is an independent community customization, not an official KDE or Apple project.
