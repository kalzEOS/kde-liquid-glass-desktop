# Advanced installation and system patches

For normal installation and removal, see the [quick installation guide](INSTALL.md).

The installer writes only user-local, allowlisted files. It does not install packages, run privileged commands, change panel layouts, or modify system files.

## Requirements

- Python 3.10 or newer. The installer uses the standard library only.
- KDE Plasma 6. Install the compatible Glass application style, KWin Glass effect, and Klassy decoration separately; this project does not provide their binaries.
- To generate `plasma-theme`, install the Klassy Dark desktop theme at `/usr/share/plasma/desktoptheme/klassy-dark`. Git is required to verify a supplied source checkout and to download the pinned checkout. Network access is needed only when downloading it.
- `plasma-apply-colorscheme` is used when available to apply color schemes. `plasma-apply-lookandfeel` is needed only for explicit `--fallback-breeze` recovery.
- The optional manual patches require matching KDE/Qt source and build tools. See the separate system-patch section below.

## 1. Preview and install

Review `configs/REFERENCE.md` and the component list in `installer/kde_glass.py`. On a disposable account, first preview the default selections:

```sh
python3 installer/kde_glass.py --dry-run
```

Then run interactively:

```sh
python3 installer/kde_glass.py
```

When the component selection menu appears, press **Enter** at the `Components, comma-separated [all]:` prompt to select all six components. If you only want certain components, enter their menu numbers separated by commas (for example, `1,4,5` for Glass application style, color schemes, and Konsole).

Available components:

1. `glass-style`
2. `klassy`
3. `kwin-glass`
4. `color-schemes`
5. `konsole`
6. `plasma-theme`

Selecting `kwin-glass` triggers a KWin 6 major-version check; it cannot verify the installed Glass plugin's exact ABI. Confirm that effect was built for your exact KWin version. `--skip-compatibility` is available only after you verify this yourself.

Before changing anything, the installer writes and validates an immutable, mode-0600 original-appearance snapshot at `~/.local/state/kde-liquid-glass/original-appearance.json`. It records every allowlisted key's prior presence/value, full KDE `Colors:*` palette groups, managed appearance files, and existing user Konsole profiles and color schemes. A checksum protects the snapshot; missing, invalid, or modified backups stop installation/restoration. Subsequent installations reuse the first snapshot rather than replacing it. The separate `installer-state.json` records the keys and assets created or changed by each install so restoration can preserve later user edits.

### Generate the Plasma themes

The `plasma-theme` component copies the installed `/usr/share/plasma/desktoptheme/klassy-dark` base into user-local `klassy-glass` and `klassy-glass-light` themes. It then replaces the `widgets/` and `translucent/widgets/` panel artwork with the verified upstream file and generates the popup artwork from the pinned source. The `solid/` and `opaque/` panel assets remain from Klassy. Colors and metadata come from the four small templates under `assets/plasma/`.

Provide a clean checkout of [Plasma Liquid Glass](https://github.com/artyommargaryan/plasma-liquid-glass) at revision `b03d2ee9bbdbfbb0e5b58de9011bc75d60862c11`, or ask the installer to fetch that exact revision:

```sh
python3 installer/kde_glass.py --components plasma-theme --plasma-source /path/to/clean/pinned/plasma-liquid-glass --dry-run
python3 installer/kde_glass.py --components plasma-theme --plasma-source /path/to/clean/pinned/plasma-liquid-glass
python3 installer/kde_glass.py --components plasma-theme --download-sources --dry-run
python3 installer/kde_glass.py --components plasma-theme --download-sources
```

Downloaded checkouts are cached under `~/.cache/kde-liquid-glass/sources/`; override this with `--source-cache`. A dry run never downloads or writes the cache. If the pinned checkout is not cached, it previews the download and notes that full artwork validation/generation will run after fetching. The generator checks checkout origin/revision/clean state, GPL-3.0 license text, artwork hashes, base metadata and its exact eight-file whitelist, SVG structure, and target-pattern counts. It stops on any mismatch and includes the upstream license and attribution in each generated theme. It does not modify the upstream checkout or system base theme.

### Appearance activation and Konsole profile

Global desktop activation is opt-in. The interactive installer asks; command-line use can pass `--activate --variant light` or `--activate --variant dark`. Activation requires `glass-style`, `klassy`, `color-schemes`, and `plasma-theme`. It changes only these recorded selections: Glass application style, the matching custom color scheme, the matching generated Plasma theme, and Klassy window decoration. `--no-activate` leaves the global selections unchanged. Before changing them, the installer records the old key values, including keys that were absent.

Selecting the `konsole` component installs `Glassy.colorscheme` and the small `Glassy.profile` based on Konsole's built-in fallback profile, then sets `konsolerc`'s default profile to `Glassy.profile`. It creates the user profile directory when needed and snapshots the previous default profile; other profiles and profile settings are not exported. Konsole stores user profiles in its local data directory and uses the configured default profile for new windows/tabs ([Konsole handbook](https://docs.kde.org/stable_kf6/en/konsole/konsole/profiles.html), [KConfig profile notes](https://docs.getbor.dev/policy-types/kconfig/)).

For an isolated review, set a temporary target home with `--root /tmp/kde-glass-test-home`. The automated checks use temporary directories and never access the live home.

On removal, the complete original color palette, global appearance selections, KWin/Klassy/Glass settings, and Konsole default/profile appearance are restored before managed assets are removed. KDE's color-scheme application command is used when available; palette restoration then puts back the saved values while preserving unrelated current settings. Missing original keys/files are removed again. If a selector or asset changed after installation, the uninstaller preserves it and keeps referenced assets plus recovery state for a retry. It verifies managed selectors before removing assets. The persistent original snapshot remains after successful uninstall.

If normal selector restoration cannot complete and you choose Breeze recovery, run `python3 installer/kde_glass.py --uninstall --fallback-breeze`. This applies `org.kde.breeze.desktop` with KDE's `plasma-apply-lookandfeel --apply` mechanism and does not pass a layout-reset option. It does not reset desktop panels or wallpaper. Without this explicit option, conflicts remain untouched and assets stay available.

## 2. Select appearance in System Settings

Without `--activate`, select Glass as Application Style, Klassy as Window Decorations, and the matching Glass Custom color scheme in System Settings. Selecting `konsole` sets `Glassy` as the default Konsole profile. Optional activation uses the matching light/dark values. Enable the KWin **Glass** effect and disable stock Blur only if those are the settings you intend. The exported config sets these two plugin flags, but installed configurations can have other effects enabled; review `kwinrc` before applying. The installer generates Plasma artwork from the verified source checkout and leaves panel layouts alone.

Restart affected applications after changing their style. Log out and back in if Plasma does not refresh the styles/effect immediately.

## 3. Optional, experimental system-level menu patches

These experimental patches add a tinted 85% alpha fill to Qt Quick menus; they do not add independent backdrop blur. They are not required for installation or compositor refraction, and are never run by the user-local installer. The Glass application style's regular menu opacity remains 40%.

The reference machine has QQC2 Desktop Style and Kirigami 6.32.0. The QQC2 patch source commit is `4ca14c0880c63e605a4bd1e9c179852ad12216a3`, based on the 6.32.0 line; the patched compiled module was confirmed loaded at runtime. The Kirigami patch is experimental, its exact source revision is unknown, although the visual fix was tested on the reference desktop. For either patch, verify installed versions, fetch matching KDE source, apply with `git apply --check`, and build against the installed Qt/KF dependencies:

```sh
git clone --branch v6.32.0 --depth 1 https://invent.kde.org/frameworks/qqc2-desktop-style.git
cd qqc2-desktop-style
git switch -c glass-menu-fix
git apply --check /path/to/kde-liquid-glass-desktop/patches/qqc2-desktop-menu.patch
git apply /path/to/kde-liquid-glass-desktop/patches/qqc2-desktop-menu.patch
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release -DCMAKE_INSTALL_PREFIX=/usr
cmake --build build -j4
```

Close System Settings before testing and verify Users and Get New Stuff dropdowns. Test the built QML module in a disposable user/session first; verify the loaded library through `/proc/<pid>/maps` or equivalent. Do not copy a prebuilt binary from this repository: none is included.

For Kirigami, inspect the target `org/kde/kirigami/controls/private/ActionsMenu.qml`, confirm the patch applies cleanly, and use `patch --dry-run` before applying it. Back up the original file and follow the distribution's supported packaging process. Some distributions embed QML or use different paths.

The system patches remain optional and manual. Keep backups outside package-owned directories. To recover, reinstall the matching official packages or restore only the exact reviewed backups. See [maintenance](MAINTENANCE.md).

## 4. Optional Pacman warning hook

The hook only prints a compatibility reminder after `kirigami` or `qqc2-desktop-style` upgrades. Review it before manually installing it as a system hook. It does not patch, pin, rebuild, or reinstall anything.
