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

The installer detected a key or file that changed after installation. It leaves that changed item alone. Review it manually, preserve any desired edit, then rerun uninstall. State is under `~/.local/state/kde-liquid-glass/installer-state.json`.

## Light and dark colors are inconsistent

Choose the matching `GlassLightCustom` or `GlassDarkCustom` scheme in System Settings, then restart affected apps. Generate the matching Plasma theme with the `plasma-theme` installer component and the pinned source checkout described in [installation](INSTALL.md#generate-the-plasma-themes).

## Updates replace a menu fix

The Pacman hook is notification-only. Check the updated package version, review/rebuild the optional patch against matching source, and use the distribution's supported packaging process. Never automatically reapply an old patch or binary.
