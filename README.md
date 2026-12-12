# KDE Liquid Glass Desktop

A modular KDE Plasma 6 desktop customization built around the KWin Glass compositor effect, transparent application surfaces, and readable menus. This project packages reviewed user settings and small compatibility patches for existing open-source projects. It is not a new compositor or a replacement desktop.

> **v0.1.0 Beta: public source repository; no formal release tag yet.** Installation and removal have passed on clean and deliberately customized KDE accounts. Review the documented limitations and licensing information before installing on another environment.

## Screenshots

![Dark KDE desktop with Liquid Glass transparency and the Glassy Konsole profile](assets/screenshots/dark-glass-desktop-showcase.png)

The screenshots are included as supplied from the provided folder. The account-name area is obscured in the edited source captures.

### Light variant

![Light KDE desktop variant with Liquid Glass transparency](assets/screenshots/light-variant-desktop.png)

### Dark variant

![Dark KDE desktop variant with Liquid Glass transparency](assets/screenshots/dark-variant-desktop.png)

### Glass settings and refraction examples

![Light desktop showing KWin Glass effect settings](assets/screenshots/light-glass-effect-settings.png)

![KWin Glass refraction effect shown across the desktop](assets/screenshots/glass-refraction-effect-demo.png)

The settings captures show the desktop's System Settings interface. The project configures KWin Glass only; other effects listed by System Settings are not installer components.

The screenshots also show optional desktop choices that the installer does not provide: wallpaper, panel and dock layout, widgets, icon and cursor themes, and the selected applications. The installer provides only the components listed below and in the installation guide. It does not install or reproduce the screenshot's desktop layout or personal wallpaper.

## What is included

- Allowlisted Glass, Klassy, and KWin configuration values observed on the reference desktop.
- The actual dark and light color schemes and a dedicated Konsole Glassy profile/scheme.
- A modular user-local installer/uninstaller with dry-run, per-component selection, backups, and conflict-aware restoration.
- Optional manual Qt Quick and Kirigami menu fixes. System files are never changed by the installer.
- A notification-only Pacman hook. It never reapplies patches.

The `klassy-glass` and `klassy-glass-light` Plasma themes are generated during installation from the installed Klassy Dark base and an exact pinned Plasma Liquid Glass source checkout. The installer verifies the upstream revision and artwork hashes, applies only the audited SVG changes, and adds the upstream GPL-3.0 license and attribution to both generated themes. It does not bundle full upstream themes. No desktop layout or personal wallpaper is included. The selected reference icon theme is Breeze; the icon theme is not changed by the installer.

## Requirements and verified reference versions

- Python 3.10 or newer; the installer and tests use only the Python standard library.
- KDE Plasma 6 and compatible, separately installed builds of Glass, KWin Glass, and Klassy. This project does not install these dependencies.
- The `plasma-theme` component requires the installed Klassy Dark base at `/usr/share/plasma/desktoptheme/klassy-dark`, Git, and either network access to download the pinned artwork source or a clean checkout supplied with `--plasma-source`.
- KDE's `plasma-apply-colorscheme` is used when available for color-scheme application. The optional `--fallback-breeze` recovery also requires `plasma-apply-lookandfeel`; if it is missing, recovery state and assets are kept for manual resolution.
- The optional manual Qt Quick/Kirigami patches require source and build tools matching the installed Qt and KDE Frameworks versions. They are not installer dependencies.
- Reference versions observed: KWin 6.8.4, KDE Frameworks modules 6.32.0, Qt 6.12.1, QQC2 Desktop Style/Kirigami 6.32.0, and Klassy 6.7.3. The Glass source checkout is 0.5.25 at `7f3ec7c5f2759cece144e6513047bfd5cafe4080`; this checkout is not proven to be the source of the installed, unowned style binary. The KWin Glass binary is also unowned, and its source revision could not be recovered.
- The QQC2 patch source is commit `4ca14c0880c63e605a4bd1e9c179852ad12216a3` on the KDE 6.32.0 line; its patched compiled module was confirmed active at runtime. The Kirigami patch remains optional and experimental, with unverified source revision and runtime behavior. See [credits and licensing](docs/CREDITS.md).

Other distributions and versions are untested. Do not install a compiled plugin made for a different KWin, Qt, or Frameworks build. Exact upstream revisions for the installed KWin Glass and Glass style remain unverified and are listed in the maintenance notes.

## Release status and known limitations

- Original project contributions are licensed under GPL-3.0-only; see [LICENSE](LICENSE). Third-party files retain their own licenses and notices.
- **Known compatibility issue:** some Qt applications with built-in themes, including DuckStation, RPCS3, and PCSX2, may show black backgrounds or unreadable text when set to follow the system theme. This is a compatibility issue with transparent color values used by this appearance; it is not established as an upstream application bug. Select that application's built-in light or dark theme instead of System/Default. Not all Qt applications are affected; qBittorrent renders correctly with this Glass theme. The project color schemes and native KDE transparency remain unchanged.
- The KWin Glass and Glass application-style binaries are external dependencies. Their installed source revisions and full build provenance are not verified.
- KWin Glass was confirmed loaded through KWin's D-Bus effects interface. The locally patched compiled QQC2 menu module was confirmed active at runtime.
- Clean-account installation and the appearance flow have passed, and installation/removal have now passed on a deliberately customized account with unrelated user changes preserved. Automated tests use isolated temporary homes.
- The explicit Breeze global-theme recovery has automated command coverage but has not been run against a live Plasma session. Other distributions, Plasma/KWin versions, and Qt/Frameworks combinations need testing.

## Install

Review [installation](docs/INSTALL.md), then preview or run the installer from the repository root:

```sh
python3 installer/kde_glass.py --dry-run
python3 installer/kde_glass.py
```

The installer prompts for components. To select them directly, pass `--components glass-style,klassy,kwin-glass,color-schemes,konsole,plasma-theme --download-sources`. It fetches the pinned Plasma Liquid Glass revision into `~/.cache/kde-liquid-glass/sources/`; an existing checkout can be supplied with `--plasma-source`. Plasma theme generation uses `/usr/share/plasma/desktoptheme/klassy-dark` by default and rejects unpinned/dirty sources, unexpected hashes, and incompatible artwork. The KWin component checks that KWin 6 is detectable; you must still confirm the installed Glass effect was built for that exact KWin version.

Global appearance activation is opt-in: add `--activate --variant light` or `--activate --variant dark`. It selects Glass, the matching custom colors, generated Plasma theme, and Klassy decoration. Activation requires the `glass-style`, `klassy`, `color-schemes`, and `plasma-theme` components; the interactive installer asks before changing these selections. Selecting `konsole` installs a dedicated `Glassy.profile` and scheme and makes that profile Konsole's default, including on accounts without existing custom profiles. The previous default profile and global appearance selections are backed up and restored before managed theme assets are removed. For an isolated test, pass `--root /tmp/kde-glass-test-home`.

Before the first write, the installer creates and validates an immutable, mode-0600 original-appearance snapshot at `~/.local/state/kde-liquid-glass/original-appearance.json`. It records allowlisted settings and key presence, complete `Colors:*` palette groups, existing managed appearance assets, and user Konsole profile/scheme files. Later installs reuse this snapshot and never replace it. The installer state separately records the files and selectors this installation changes. Uninstall restores the original palette and selections before removing assets, retains unrelated edits, and verifies selections before asset removal. The snapshot remains available after successful recovery.

To restore managed settings and files:

```sh
python3 installer/kde_glass.py --uninstall --dry-run
python3 installer/kde_glass.py --uninstall
```

If a selector cannot be restored and you explicitly want a recovery theme, add `--fallback-breeze`. It applies the standard Breeze global theme without requesting a desktop layout reset. The default uninstall preserves conflicts and leaves referenced assets in place.

## Menu readability fixes

Both optional patches set menu fill alpha to 85%. The 40% value in the Glass application style is separate. The tested QQC2 module is not bundled; build against your installed dependencies and follow [the manual system-patch guide](docs/INSTALL.md#3-optional-system-level-menu-fixes). The update hook is advisory only.

## Documentation

- [Reference settings](configs/REFERENCE.md)
- [Installation and optional patches](docs/INSTALL.md)
- [Credits and licensing](docs/CREDITS.md)
- [Maintenance and recovery](docs/MAINTENANCE.md)
- [Troubleshooting](docs/TROUBLESHOOTING.md)

This is an independent community customization, not an official KDE or Apple project.
