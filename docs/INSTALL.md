# Installation

## 1. Install the dependencies

You need KDE Plasma 6, Python 3.10 or newer, Git, and the following components installed separately:

- [Glass application style](https://github.com/4v3ngR/Glass)
- [KWin Glass effect](https://github.com/4v3ngR/kwin-effects-glass)
- [Klassy](https://github.com/paulmcauley/klassy), including the Dark Plasma theme.

Use a Glass effect built for your exact KWin version. This beta has been tested on CachyOS with Plasma/KWin 6.8.4 and Qt 6.12.1. Other environments are untested.

## 2. Download and install

```sh
git clone https://github.com/kalzEOS/kde-liquid-glass-desktop.git
cd kde-liquid-glass-desktop
```

To preview the installation without changing anything:

```sh
python3 installer/kde_glass.py --download-sources --activate --variant dark --dry-run
```

To install:

```sh
python3 installer/kde_glass.py --download-sources --activate --variant dark
```

For the light theme, replace `dark` with `light`.

When the component menu appears, **press Enter to install everything**, or enter the numbers of the components you want, separated by commas (for example, `1,4,5`).

1. Glass application style
2. Klassy window decorations
3. KWin Glass effect
4. Color schemes
5. Konsole profile
6. Plasma themes

For automatic desktop activation, select all components or at least 1, 2, 4 and 6. If you only want individual components without automatic appearance activation, replace `--activate` with `--no-activate`.

Log out and back in after installation. Your wallpaper, panel layout and icons are not changed.

## 3. Uninstall

From the same repository directory:

```sh
python3 installer/kde_glass.py --uninstall
```

Log out and back in. The installer restores your backed-up appearance settings and preserves unrelated changes. If it reports conflicts, see the [troubleshooting guide](TROUBLESHOOTING.md).

**Beta note:** Keep the recovery snapshot. Subsequent installations reuse the first snapshot, and restoration after changing your desktop between separate installation cycles remains untested.

## Optional features and help

The experimental menu patches and Pacman warning hook are optional and are not needed for normal installation. See the [advanced installation guide](ADVANCED.md) for instructions, manual activation, source validation and recovery options.

If an application shows black backgrounds or unreadable text, try its built-in light or dark theme instead of the system theme. See [troubleshooting](TROUBLESHOOTING.md) for more information.
