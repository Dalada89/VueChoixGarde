# ADR 0005: Theme mechanism and icon set

- Status: Accepted with requirements version 0.10 (product owner confirmed).

## Context

The interface was dark only. The product owner wants a light variant, a selectable theme with the operating system as default, a more compact top bar with icons, and a thin progress strip. The dark look came only from a style sheet applied to the main window; the application palette stayed light, so palette-colored elements (for example the image-panel triangle) were drawn in the wrong color.

## Options considered

1. Two static style sheets (dark, light): duplicated rules, palette still not set.
2. Operating-system palette only: no control over contrast, dark and light cannot be chosen explicitly.
3. One style-sheet template with color tokens, a matching `QPalette` and the Fusion style, rendered per theme.
4. Icons: hand-drawn with `QPainter`; Qt SVG icon loading through plugins; Lucide SVG files rendered directly with `QSvgRenderer`.
5. Slot colors: recolor stored values per theme; adapt them only for display.

## Decision

- Option 3: `ui/theme.py` holds the token sets `DARK` and `LIGHT`; `resources/theme.qss` is rendered with them; palette and style are set on the `QApplication`. The setting `theme` (`system`, `light`, `dark`; default `system`, unknown system scheme means dark) is stored in `settings.json`, schema version 3, with migration of versions 1 and 2 (FR-060, FR-089).
- Icons: Lucide SVG files (ISC licence, pinned lucide-static 1.95.0) in `resources/icons/`, recolored by replacing `currentColor` and rendered with `QSvgRenderer`. This needs the module `QtSvg` in the bundle, but no image-format or icon-engine plugins.
- Slot colors are never changed in storage; `ensure_contrast()` lightens or darkens them for display so that NFR-022 holds in both themes.
- The reconcile command moves into the drop-down menu of the settings button (FR-070, FR-090).

## Consequences

- `QtSvg` is bundled and removed from the PyInstaller excludes (`QtSvgWidgets` stays excluded); the icon licence is listed in `THIRD_PARTY_NOTICES.md`.
- Every color pair is tested in both themes; a new color needs a token in both sets.
- Older application versions cannot read a version-3 `settings.json`.

## Reversibility

Remove the setting and the light token set (settings schema back to 2 needs a reverse migration), or replace the icon files; no stored profile or slot data is affected.
