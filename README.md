# KDE Liquid Glass Desktop

A modular KDE Plasma 6 desktop customization built around the KWin Glass compositor effect, transparent application surfaces, and readable menus. This project packages reviewed user settings and small compatibility patches for existing open-source projects. It is not a new compositor or a replacement desktop.

> **Development preview:** based on a working CachyOS desktop. Some third-party asset provenance and runtime compatibility checks remain open. Use a disposable account first.

<!-- Screenshot placeholder: add a fresh, privacy-reviewed capture at assets/screenshots/desktop.webp. -->

## What is included

- Allowlisted Glass, Klassy, and KWin configuration values observed on the reference desktop.
- The actual dark and light color schemes and a dedicated Konsole Glassy profile/scheme.
- A modular user-local installer/uninstaller with dry-run, per-component selection, backups, and conflict-aware restoration.
- Optional manual Qt Quick and Kirigami menu fixes. System files are never changed by the installer.
- A notification-only Pacman hook. It never reapplies patches.

The `klassy-glass` and `klassy-glass-light` Plasma themes are generated during installation from the installed Klassy Dark base and an exact pinned Plasma Liquid Glass source checkout. The installer verifies the upstream revision and artwork hashes, applies only the audited SVG changes, and adds the upstream GPL-3.0 license and attribution to both generated themes. It does not bundle full upstream themes. No desktop layout or personal wallpaper is included. The selected reference icon theme is Breeze; the icon theme is not changed by the installer.

## Requirements and verified reference versions

- KDE Plasma 6 on Wayland and compatible builds of Glass, KWin Glass, and Klassy.
- Reference versions observed: KWin 6.8.4, KDE Frameworks modules 6.32.0, Qt 6.12.1, QQC2 Desktop Style/Kirigami 6.32.0, and Klassy 6.7.3. The Glass source checkout is 0.5.25 at `7f3ec7c5f2759cece144e6513047bfd5cafe4080`; this checkout is not proven to be the source of the installed, unowned style binary. The KWin Glass binary is also unowned, and its source revision could not be recovered.
- The QQC2 patch source is commit `4ca14c0880c63e605a4bd1e9c179852ad12216a3` on the KDE 6.32.0 line. Its local build and installed module SHA-256 match, while the package-owned `Menu.qml` text still matches its original backup; runtime resolution of the compiled fix is unverified. See [credits and licensing](docs/CREDITS.md).

Other distributions and versions are untested. Do not install a compiled plugin made for a different KWin, Qt, or Frameworks build. Exact upstream revisions for the installed KWin Glass and Glass style remain unverified and are listed in the maintenance notes.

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

Both optional patches set menu fill alpha to 85%. The 40% value in the Glass application style is separate. The tested QQC2 module is not bundled; build against your installed dependencies and follow [the manual system-patch guide](docs/INSTALL.md#optional-system-level-menu-fixes). The update hook is advisory only.

## Documentation

- [Reference settings](configs/REFERENCE.md)
- [Installation and optional patches](docs/INSTALL.md)
- [Credits and licensing](docs/CREDITS.md)
- [Maintenance and recovery](docs/MAINTENANCE.md)
- [Troubleshooting](docs/TROUBLESHOOTING.md)

Screenshots are pending privacy review. This is an independent community customization, not an official KDE or Apple project. Original project documentation/configuration still needs an owner-selected license before publication.
