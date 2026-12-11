# Maintenance and recovery

The user-local installer owns only its recorded configuration keys and individual scheme files. Run `python3 installer/kde_glass.py --uninstall --dry-run` to preview restoration, then omit `--dry-run` to restore. If a file/key changed after installation, the uninstaller reports a conflict and leaves that value alone. Resolve it manually and run uninstall again.

The optional QQC2 and Kirigami patches affect distribution-owned system files. Package upgrades can replace them. Never reinstall an old compiled library over a newer KDE package, even when the filename is unchanged.

When the Pacman hook warns:

1. Check the installed KWin, Qt, Frameworks, `kirigami`, and `qqc2-desktop-style` versions.
2. Inspect the matching upstream source and review both patches. Require a clean apply check; do not force or fuzz.
3. Build compiled components against the installed KDE and Qt versions, then test in an isolated application/session or VM.
4. Follow distribution packaging and recovery guidance. Test ordinary menus and Kirigami action menus in light and dark schemes.

The hook only prints a reminder after matching package upgrades. It never patches, pins, rebuilds, or installs anything. KWin or Qt changes may affect compatibility without triggering it.

## Recovery

Restore the user-local settings through the project uninstaller, or use the backups recorded in `~/.local/state/kde-liquid-glass/`. Restore only exact system-file backups made during a manual patch install, or reinstall the matching official packages. Do not reuse old backups after a package version change. Remove the optional Pacman hook only if you installed it. Log out and back in if Plasma retains a loaded style/effect.

## Current limitations

- Runtime loaded-effect state was not inspectable during collection because session D-Bus access was denied. `kwinrc` only confirms Glass is configured on.
- Plasma theme generation requires the exact pinned, clean upstream checkout and the installed Klassy Dark base; incompatible source artwork is rejected.
- KWin Glass and Glass application-style installed source revisions/packages remain unverified.
- Clean-account and VM appearance/performance checks have not been completed.
- Transparent surfaces can reduce contrast; Qt Quick popup opacity does not provide independent backdrop blur; some apps do not use the Glass Qt Widgets style.
