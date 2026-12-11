# Maintenance and recovery

The user-local installer owns only its recorded configuration keys and individual scheme/profile files. Run `python3 installer/kde_glass.py --uninstall --dry-run` to preview restoration, then omit `--dry-run` to restore. It restores saved global appearance selectors and the prior Konsole default profile before removing their referenced assets. If a selector changed after installation, it leaves that value alone and pauses asset removal; resolve it and rerun uninstall. State is updated after successful restoration so already restored keys are not reported as conflicts on the next run. Other changed keys/files are also left intact and reported.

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
- The earlier clean-account installation and appearance test completed successfully on CachyOS with existing system dependencies. The new optional activation, source download, and Konsole profile changes still need a fresh clean-account retest; a separate VM/performance check also remains outstanding.
- Automatic source download covers the pinned Plasma Liquid Glass checkout; it requires network access and leaves its verified checkout in the user's cache.
- Uninstall leaves the pinned source cache in place; it is separate from installed desktop assets and can be removed manually from the documented cache path.
- Transparent surfaces can reduce contrast; Qt Quick popup opacity does not provide independent backdrop blur; some apps do not use the Glass Qt Widgets style.
