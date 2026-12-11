# Installation

The installer writes only user-local, allowlisted files. It does not install packages, run privileged commands, change panel layouts, or modify system files.

## 1. Preview and install

Review `configs/REFERENCE.md` and the component list in `installer/kde_glass.py`. On a disposable account, first preview the default selections:

```sh
python3 installer/kde_glass.py --dry-run
```

Then run interactively:

```sh
python3 installer/kde_glass.py
```

Choose one or more components: `glass-style`, `klassy`, `kwin-glass`, `color-schemes`, `konsole`, and `plasma-theme`. Selecting `kwin-glass` triggers a KWin 6 major-version check; it cannot verify the installed Glass plugin's exact ABI. Confirm that effect was built for your exact KWin version. `--skip-compatibility` is available only after you verify this yourself. The installer merges only keys shipped in the config snippets, writes individual scheme files, and stores backups/restore data under `~/.local/state/kde-liquid-glass/`.

### Generate the Plasma themes

The `plasma-theme` component copies the installed `/usr/share/plasma/desktoptheme/klassy-dark` base into user-local `klassy-glass` and `klassy-glass-light` themes. It then replaces the `widgets/` and `translucent/widgets/` panel artwork with the verified upstream file and generates the popup artwork from the pinned source. The `solid/` and `opaque/` panel assets remain from Klassy. Colors and metadata come from the four small templates under `assets/plasma/`.

Provide a clean checkout of [Plasma Liquid Glass](https://github.com/artyommargaryan/plasma-liquid-glass) at revision `b03d2ee9bbdbfbb0e5b58de9011bc75d60862c11`:

```sh
python3 installer/kde_glass.py --components plasma-theme --plasma-source /path/to/clean/pinned/plasma-liquid-glass --dry-run
python3 installer/kde_glass.py --components plasma-theme --plasma-source /path/to/clean/pinned/plasma-liquid-glass
```

The generator checks the checkout origin, revision, clean state, GPL-3.0 license text, panel/dialog SHA-256 values, base theme metadata, and an exact eight-file Klassy base whitelist. It also validates the SVG structure and exact target pattern counts. It stops on any mismatch. It includes the source license and an attribution notice in each generated theme. It does not modify the upstream checkout or the system base theme.

For an isolated review, set a temporary target home with `--root /tmp/kde-glass-test-home`. The automated checks use temporary directories and never access the live home.

If a file already exists, its exact contents are saved before replacement. On removal, configuration keys are restored individually; an asset is restored or removed only if it still matches the version installed by this project. Changed values/files are left untouched and reported as conflicts. Resolve the conflict and run uninstall again.

## 2. Select appearance in System Settings

In System Settings, select Glass as Application Style, Klassy as Window Decorations, and the matching Glass Custom color scheme. Choose `Glassy` for the Konsole profile. Current global selections are Glass style, `GlassLightCustom` colors, Breeze icons, Klassy decoration, and `klassy-glass-light` Plasma theme. The installer does not change these global selections. Enable the KWin **Glass** effect and disable stock Blur only if those are the settings you intend. The exported config sets these two plugin flags, but installed configurations can have other effects enabled; review `kwinrc` before applying. The installer generates the Plasma artwork from the verified source checkout. It leaves panel layouts alone.

Restart affected applications after changing their style. Log out and back in if Plasma does not refresh the styles/effect immediately.

## 3. Optional system-level menu fixes

These two patches add a tinted 85% alpha fill to Qt Quick menus; they do not add independent backdrop blur. They are not needed for compositor refraction and are not run by the user-local installer. The Glass application style's regular menu opacity remains 40%.

The reference machine has QQC2 Desktop Style and Kirigami 6.32.0. The successful local QQC2 source commit is `4ca14c0880c63e605a4bd1e9c179852ad12216a3`, based on the 6.32.0 line. The compiled module's SHA-256 matched the installed module at collection time. For another environment, verify the installed versions, fetch matching KDE source, apply with `git apply --check`, and build against the installed Qt/KF dependencies:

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
