# Troubleshooting

## Glass looks configured but does not appear

The exported `kwin-glass.ini` only sets the Glass and stock Blur plugin flags and selected Glass settings. Check that a KWin Glass build compatible with the installed KWin version is installed, then inspect loaded effects from the active Plasma session:

```sh
qdbus6 org.kde.KWin /Effects org.kde.kwin.Effects.loadedEffects
```

The value `glassEnabled=true` in `kwinrc` means configured, not loaded. Restarting KWin/session may be required after installing a compatible effect.

## Application surfaces remain opaque

Confirm Glass is selected under Application Style and restart the application. Some applications use Qt Quick, GTK, or a custom style and do not use the Glass Qt Widgets style.

## Menus show text through the background

The two optional patches address separate code paths: QQC2 standard menus and Kirigami action menus. Both use 85% alpha. Confirm the relevant patched source/module is the one the app loads. The 40% Glass style menu value controls regular application menus and is separate.

## Installer reports a conflict

The installer detected a key or file that changed after installation. It leaves that changed item alone. For a global appearance selector or Konsole default-profile conflict, it pauses asset removal so the selected theme/profile remains available. Review the choice, keep or restore a valid selection, then rerun uninstall. Successfully restored keys are removed from pending state. State is under `~/.local/state/kde-liquid-glass/installer-state.json`.

## Pinned source download or generation fails

`--download-sources` fetches only the recorded Plasma Liquid Glass commit. Check network access and Git availability. An invalid or edited cached checkout is never replaced automatically; use a new `--source-cache` path or remove that cache entry after reviewing it. A dry run only previews a download when the checkout is not already cached.

## Konsole does not use Glassy

The `konsole` component creates `~/.local/share/konsole/Glassy.profile`, installs its `Glassy.colorscheme`, and sets `DefaultProfile=Glassy.profile` in `konsolerc`. Existing Konsole windows keep their current profile until reopened. During uninstall, the prior default is restored before the profile is removed.

## Light and dark colors are inconsistent

Choose the matching `GlassLightCustom` or `GlassDarkCustom` scheme in System Settings, then restart affected apps. Generate the matching Plasma theme with the `plasma-theme` installer component and the pinned source checkout described in [installation](INSTALL.md#generate-the-plasma-themes).

## Updates replace a menu fix

The Pacman hook is notification-only. Check the updated package version, review/rebuild the optional patch against matching source, and use the distribution's supported packaging process. Never automatically reapply an old patch or binary.
