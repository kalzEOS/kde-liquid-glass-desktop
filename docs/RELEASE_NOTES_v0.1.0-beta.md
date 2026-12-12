# KDE Liquid Glass Desktop v0.1.0 Beta

This beta packages a modular KDE Plasma 6 appearance setup for a transparent Liquid Glass desktop.

## Included

- User-local installer and uninstaller with component selection, dry-run previews, compatibility checks, persistent appearance backups and conflict-aware restoration.
- Glass application-style settings, KWin Glass configuration, Klassy decoration settings, and generated light and dark Plasma themes.
- Light and dark color schemes and a dedicated Glassy Konsole profile.
- Optional experimental Qt Quick and Kirigami menu patches, plus a notification-only Pacman warning hook. The installer does not apply system-level patches.

## Requirements

Use KDE Plasma 6 with compatible Glass application style, KWin Glass and Klassy dependencies installed separately. Python 3.10 or newer is required. Git and network access are needed only when downloading the pinned Plasma Liquid Glass artwork source for theme generation.

## Validation

- 27 automated installer and uninstaller tests pass using isolated temporary homes.
- Installation and restoration were tested on clean and deliberately customized KDE accounts.
- KWin Glass loaded state was verified through KWin's D-Bus effects interface; the patched compiled QQC2 menu module was verified active at runtime.

## Known beta limitations

- The installed KWin Glass and Glass application-style source revisions and full binary build provenance are unknown.
- Other distributions and Plasma, Qt and Frameworks combinations remain untested. A separate VM and performance assessment remain outstanding.
- Breeze fallback recovery has automated coverage but has not been exercised in a live Plasma session. Restoration after changing the desktop baseline between separate installation cycles also remains untested.
- The optional Kirigami patch's exact source revision is unknown. The optional system patches are experimental and are not installation requirements.
- Some Qt applications, including DuckStation, RPCS3 and PCSX2, may have black backgrounds or unreadable text when set to follow the system theme. Choose a built-in light or dark theme in the affected application; qBittorrent renders correctly in testing.

See the [README](../README.md), [installation guide](INSTALL.md), [troubleshooting guide](TROUBLESHOOTING.md), and [credits and licensing](CREDITS.md) for details.
