# Troubleshooting

## Glass looks configured but does not appear

The exported `kwin-glass.ini` only sets the Glass and stock Blur plugin flags and selected Glass settings. Check that a KWin Glass build compatible with the installed KWin version is installed, then inspect loaded effects from the active Plasma session:

```sh
qdbus6 org.kde.KWin /Effects org.kde.kwin.Effects.loadedEffects
```

The value `glassEnabled=true` in `kwinrc` means configured, not loaded. Restarting KWin/session may be required after installing a compatible effect.

## Application surfaces remain opaque

Confirm Glass is selected under Application Style and restart the application. Some applications use Qt Quick, GTK, or a custom style and do not use the Glass Qt Widgets style.

## Black backgrounds or unreadable text in themed Qt applications

For v0.1.0 Beta, some Qt applications with built-in theming systems, including DuckStation, RPCS3, and PCSX2, may show black backgrounds or unreadable text when configured to follow the system theme. This is a compatibility issue with the transparent color values used by the Liquid Glass appearance; it has not been established as an upstream application bug. Open the affected application's appearance or interface settings and choose one of its built-in light or dark themes instead of System/Default. Not all Qt applications are affected: qBittorrent renders correctly with the Glass theme. The project color schemes and native KDE transparency are left unchanged.

## Menus show text through the background

The two optional patches address separate code paths: QQC2 standard menus and Kirigami action menus. Both use 85% alpha. Confirm the relevant patched source/module is the one the app loads. The 40% Glass style menu value controls regular application menus and is separate.

## Installer reports a conflict

The installer detected a key or file that changed after installation. It leaves that changed item alone. For a global appearance selector or Konsole default-profile conflict, it pauses asset removal so the selected theme/profile remains available. Review the choice, keep or restore a valid selection, then rerun uninstall. If you want KDE's standard recovery theme, rerun with `--fallback-breeze`; it applies Breeze without requesting a desktop layout reset. A missing or invalid `original-appearance.json` is never replaced automatically. The snapshot and journal are under `~/.local/state/kde-liquid-glass/`.

## Pinned source download or generation fails

`--download-sources` fetches only the recorded Plasma Liquid Glass commit. Check network access and Git availability. An invalid or edited cached checkout is never replaced automatically; use a new `--source-cache` path or remove that cache entry after reviewing it. A dry run only previews a download when the checkout is not already cached.

## Konsole does not use Glassy

The `konsole` component creates `~/.local/share/konsole/Glassy.profile`, installs its `Glassy.colorscheme`, and sets `DefaultProfile=Glassy.profile` in `konsolerc`. Existing Konsole windows keep their current profile until reopened. During uninstall, the complete saved profile/scheme files and prior default are restored before project assets are removed. User edits made after installation are kept and reported as conflicts.

## Original palette or selections remain after uninstall

The original snapshot records every managed key's previous presence and value, plus all `Colors:*` groups. Check that `~/.local/state/kde-liquid-glass/original-appearance.json` exists and validates; the uninstaller refuses to proceed when its checksum is invalid. Resolve any active-selector conflict and retry. The project leaves the snapshot in place after success so you can inspect it. The uninstaller does not reset wallpaper or panel layout.

## Light and dark colors are inconsistent

Choose the matching `GlassLightCustom` or `GlassDarkCustom` scheme in System Settings, then restart affected apps. Generate the matching Plasma theme with the `plasma-theme` installer component and the pinned source checkout described in [installation](INSTALL.md#generate-the-plasma-themes).

## Updates replace a menu fix

The Pacman hook is notification-only. Check the updated package version, review/rebuild the optional patch against matching source, and use the distribution's supported packaging process. Never automatically reapply an old patch or binary.
