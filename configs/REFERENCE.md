# Reference configuration

These files contain only selected appearance settings. They are not complete replacements for a user's KDE configuration files. The installer merges only the listed keys and records per-key state for safe removal.

| Source | Values exported | Installed destination |
| --- | --- | --- |
| `~/.config/glassrc` | `[Style]` opacity keys | `~/.config/glassrc` |
| `~/.config/klassy/klassyrc` | selected style, title bar opacity, and window-decoration keys | `~/.config/klassy/klassyrc` |
| `~/.config/kwinrc` | `[Plugins]` Glass/stock blur toggles and `[Effect-blurplus]` | `~/.config/kwinrc` |
| `~/.config/kdeglobals` | opt-in Glass widget style and selected custom color scheme | same file; original values stored in installer state |
| `~/.config/plasmarc` | opt-in generated light/dark Plasma theme selection | same file; original value stored in installer state |
| `~/.config/kwinrc` | opt-in Klassy decoration library and theme keys | same file; original values stored in installer state |
| `~/.config/konsolerc` | selected default `Glassy.profile` when `konsole` is installed | same file; original value stored in installer state |
| `~/.local/share/color-schemes/GlassDarkCustom.colors` | complete named color scheme | same filename under `color-schemes/` |
| `~/.local/share/color-schemes/GlassLightCustom.colors` | complete named color scheme | same filename under `color-schemes/` |
| `~/.local/share/konsole/Glassy.colorscheme` | complete named Konsole scheme | same filename under `konsole/` |
| `~/.local/share/konsole/Glassy.profile` | minimal profile using the Glassy scheme and Konsole fallback defaults | same filename under `konsole/` |

## Live values recorded

- Current global selections in `kdeglobals` / `kwinrc` / `plasmarc`: widget style `Glass`, color scheme `GlassLightCustom`, icon theme `breeze`, window decoration `org.kde.klassy`, Plasma theme `klassy-glass-light`.
- Glass application style: `DolphinSidebarOpacity=0`, `MenuBarOpacity=0`, `MenuOpacity=40`, `TabBarOpacity=0`, `ToolBarOpacity=0`.
- Klassy: menu opacity `90`; frame corner radius `5`; selected style toggles preserved; active and inactive title bar opacity overrides enabled at `0`; opaque maximized title bars disabled; Oxygen button icons; title bar matches application color.
- KWin config: `glassEnabled=true`, stock `blurEnabled=false`. `[Effect-blurplus]` has `BlurStrength=4`, `DecorationBlurStrength=4`, `DockBlurStrength=4`, `BlurMenus=true`, `BlurDocks=true`, `BlurDecorations=true`, `FakeBlur=true`, `IgnoreContentBlurRegion=true`, `PaintAsTranslucent=true`, `PhysicallyBasedRefraction=true`, and `RefractionStrength=13`.
- Konsole `Glassy.colorscheme`: `Opacity=0`.

KWin settings show that Glass is configured on. Runtime loading could not be queried in the collection environment because access to the user's session D-Bus was denied. Do not describe the effect as runtime-verified until `qdbus6 org.kde.KWin /Effects org.kde.kwin.Effects.loadedEffects` succeeds in the active session.

## Withheld from this export

The full Plasma theme directories are not bundled. The installer generates them from eight explicitly allowlisted files under `/usr/share/plasma/desktoptheme/klassy-dark`, the four reviewed color/metadata templates under `assets/plasma/`, and a clean Plasma Liquid Glass checkout at the pinned revision documented in `docs/CREDITS.md`. It overlays only the two transparent panel variants and the audited dialog artwork; solid/opaque panel files remain from the base theme. Unexpected base files cause generation to stop. No panel layout, wallpaper, icon files, or unrelated configuration is exported.
