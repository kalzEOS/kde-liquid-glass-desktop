# Maintenance and recovery

The user-local installer owns only its recorded configuration keys and individual scheme/profile files. Run `python3 installer/kde_glass.py --uninstall --dry-run` to preview restoration, then omit `--dry-run` to restore. The immutable original snapshot lives at `~/.local/state/kde-liquid-glass/original-appearance.json`; it contains a checksum, presence-aware key values, full KDE color palettes, and exact managed-file bytes, including pre-existing Konsole profiles/schemes. Each install plan is separately journaled in `installer-state.json` before writes, allowing an interrupted install to be rolled back. A later install reuses the original snapshot.

Uninstall restores the original palette and global appearance selectors, KWin/Klassy/Glass settings, and Konsole default/profile appearance before removing assets. It preserves unrelated settings and post-install edits, refuses corrupt/missing snapshots, and checks that no managed selector still refers to an asset slated for removal. Conflicts leave the recovery journal and referenced assets in place for a retry. The original snapshot is retained after successful restoration. If selector recovery fails and you explicitly choose the standard fallback, use `python3 installer/kde_glass.py --uninstall --fallback-breeze`; this invokes KDE's global-theme application without requesting layout reset. Wallpaper and panel layout are outside the installer scope.

The optional QQC2 and Kirigami patches affect distribution-owned system files. Package upgrades can replace them. Never reinstall an old compiled library over a newer KDE package, even when the filename is unchanged.

When the Pacman hook warns:

1. Check the installed KWin, Qt, Frameworks, `kirigami`, and `qqc2-desktop-style` versions.
2. Inspect the matching upstream source and review both patches. Require a clean apply check; do not force or fuzz.
3. Build compiled components against the installed KDE and Qt versions, then test in an isolated application/session or VM.
4. Follow distribution packaging and recovery guidance. Test ordinary menus and Kirigami action menus in light and dark schemes.

The hook only prints a reminder after matching package upgrades. It never patches, pins, rebuilds, or installs anything. KWin or Qt changes may affect compatibility without triggering it.

## Recovery

Restore the user-local settings through the project uninstaller, or use the validated snapshot and journal in `~/.local/state/kde-liquid-glass/`. If the original theme is unavailable, color recovery uses Breeze; the optional `--fallback-breeze` path applies the standard Breeze global theme without resetting the layout. Keep the original snapshot until the restored appearance has been checked. Restore only exact system-file backups made during a manual patch install, or reinstall the matching official packages. Do not reuse old backups after a package version change. Remove the optional Pacman hook only if you installed it. Log out and back in if Plasma retains a loaded style/effect.

## Current limitations

- Runtime loaded-effect state was not inspectable during collection because session D-Bus access was denied. `kwinrc` only confirms Glass is configured on.
- Plasma theme generation requires the exact pinned, clean upstream checkout and the installed Klassy Dark base; incompatible source artwork is rejected.
- KWin Glass and Glass application-style installed source revisions/packages remain unverified.
- The earlier clean-account installation and appearance test completed successfully on CachyOS with existing system dependencies. The new optional activation, source download, and Konsole profile changes still need a fresh clean-account retest; a separate VM/performance check also remains outstanding.
- Automatic source download covers the pinned Plasma Liquid Glass checkout; it requires network access and leaves its verified checkout in the user's cache.
- Uninstall leaves the pinned source cache in place; it is separate from installed desktop assets and can be removed manually from the documented cache path.
- Transparent surfaces can reduce contrast; Qt Quick popup opacity does not provide independent backdrop blur; some apps do not use the Glass Qt Widgets style.
