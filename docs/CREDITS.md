# Credits and licensing

This project integrates existing open-source components and exports a small set of settings. It does not claim authorship of upstream code, shaders, or icon/theme artwork.

| Component | Upstream | Observed license / provenance |
| --- | --- | --- |
| KWin Glass | [4v3ngR/kwin-effects-glass](https://github.com/4v3ngR/kwin-effects-glass) | Installed plugin identifies as GPL and is built against KWin 6.8.4, but no package owns it and its source revision could not be recovered. |
| Glass application style | [4v3ngR/Glass](https://github.com/4v3ngR/Glass) | Local clean upstream checkout is version 0.5.25 at `7f3ec7c5f2759cece144e6513047bfd5cafe4080`; its `COPYING` is GPL-2.0. Installed binary is unowned, so its exact build provenance is not established. |
| Klassy | [paulmcauley/klassy](https://github.com/paulmcauley/klassy) | Installed package reports Klassy 6.7.3; upstream release tag resolves to `ab86a63`. Package metadata lists GPL-2.0-only, GPL-3.0-only, GPL-2.0-or-later, LGPL-2.1-or-later, and MIT. Theme metadata identifies Klassy Glass as LGPL. Review upstream license texts before redistributing derived art. |
| Plasma Liquid Glass | [artyommargaryan/plasma-liquid-glass](https://github.com/artyommargaryan/plasma-liquid-glass) | Generation pins commit `b03d2ee9bbdbfbb0e5b58de9011bc75d60862c11`; the checkout declares GPL-3.0 and its license text is copied into each generated theme. Panel SHA-256: `4848931e2f8ab9bf9c8676ec4cf9e404d09f897a41c63014493e67b8beb82e6d`; dialog SHA-256: `1dedd1786f211617c3ffd94719a017933e322bde99e122eccb66c9f04446c372`. |
| WhiteSur KDE | [vinceliuice/WhiteSur-kde](https://github.com/vinceliuice/WhiteSur-kde) | Upstream identifies GPL-3.0 licensing and Plasma Liquid Glass credits it as the source of its theme artwork. The original WhiteSur commit used by Plasma Liquid Glass is not separately recorded; this installer pins the intermediary Plasma Liquid Glass commit and verifies its exact artwork blobs. |
| MacTahoe icons | [vinceliuice/MacTahoe-icon-theme](https://github.com/vinceliuice/MacTahoe-icon-theme) | Optional upstream dependency; repository reports GPL-3.0. Not bundled. |
| QQC2 Desktop Style | [KDE/qqc2-desktop-style](https://invent.kde.org/frameworks/qqc2-desktop-style) | Source is `v6.32.0-1-g4ca14c0` (`4ca14c0880c63e605a4bd1e9c179852ad12216a3`); package version 6.32.0; package reports LGPL-2.0-only and LGPL-3.0-only. Local and installed module SHA-256 is `73c88ceb84712c1b416491fc4b2f241227ccaf062d036ddc042b2c0115347cd8`. Installed loose `Menu.qml` equals its package backup, so compiled-module runtime behavior is still unverified. |
| Kirigami | [KDE/Kirigami](https://invent.kde.org/frameworks/kirigami) | Package version 6.32.0; package reports LGPL-2.0-only and LGPL-3.0-only. Patch file is provided separately. |
| Konsole | [KDE/Konsole](https://invent.kde.org/utilities/konsole) | Upstream application; the included scheme is a configuration file, not Konsole source. |

The source patch and configuration files are independently authored modifications/integration material. The project owner must choose a license for original contributions before publication. No license is asserted over third-party files or assets.

The generated Plasma themes preserve the Klassy Dark base metadata and include a separate attribution notice for the GPL-3.0 Plasma Liquid Glass/WhiteSur-derived artwork. No screenshot is included. The existing wallpaper files are not part of the installer or documented components; their publication status remains pending review. Do not add personal desktop captures.

Tahoe dotfiles were evaluated during experimentation but are not a dependency. The KWin effect in scope is KWin Glass only; Emerald Glass is excluded from this project.
