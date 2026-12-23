# Plan: UI refresh (light theme, icon top bar, progress strip)

Status: proposed (awaiting approval). Contains four parts that are executed strictly in this order: **A → B → C → D**.
After approval the parts are split into `.deutschlandgpt/plans/ui-refresh-a-requirements.md`, `-b-theme.md`, `-c-toolbar.md`, `-d-progress-strip.md` (one file per part, text copied unchanged); each part is executed with skill `plan-execute`.

## Context (decisions already made by the user)

1. **Theme:** new setting with three values `system` / `light` / `dark`. Default `system`. If the OS colour scheme is unknown, `system` resolves to dark (today's look).
2. **Top bar** (final layout, icon buttons, text only where stated, tooltips with shortcut):

   ```
   [📂 Öffnen] [⟳] │ Ordnername (path as tooltip) ········· [A-Z ↓ / Z-A ↑] │ [⚙▾] [?] [◧]
   ```
   - `⟳` refresh (tooltip "Bildliste aktualisieren (F5)"), no text.
   - Sort button shows text `A-Z ↓` (ascending) / `Z-A ↑` (descending), no icon.
   - `⚙▾` opens a drop-down menu (one click, `InstantPopup`) with two entries: **Einstellungen…** (Ctrl+,) and **Kopierregister abgleichen** (reconcile). The separate "Abgleichen" button is removed.
   - `?` help (tooltip "Hilfe (F1)"), `◧` image-list toggle (tooltip as today, F2). Image-list toggle stays the rightmost element.
3. **Icons:** Lucide (ISC licence; some icons MIT, both texts are in Lucide's `LICENSE`), pinned `lucide-static@1.95.0`, stored as SVG files in the repo, recoloured at runtime with the theme text colour, rendered with `QSvgRenderer` (module `QtSvg`; no Qt image/icon plugins needed because the renderer is used directly).
4. **Progress:** thin strip (3 px, full window width, no side margin) **directly below the image**, above the info row. No text inside. The info row keeps the text, now `1 von 272 (1 %)`, right-aligned.

### Findings that shape the plan (verified in code, 2026-12-22)

- Wrong triangle colour: `_sync_image_list_button` (`main_window.py` ~446) paints with the *palette* colour, but the dark look comes only from `dark.qss`; the palette stays light. Fix = set a real `QPalette` per theme and draw all icons from theme tokens.
- `dark.qss` is applied only to `MainWindow` (`main_window.py:227-229`). No `QPalette`/style is set in `__main__.py`/`bootstrap.py`.
- `store/settings.py`: `_SETTINGS_SCHEMA_VERSION = 2`; `_parse_settings()` compares JSON keys with `_SETTINGS_FIELDS` *exactly* → adding `theme` without a v3 migration would mark every existing `settings.json` as damaged. A 1→2 migration exists (`_migrate_legacy_settings`) and must be extended, not replaced.
- `packaging/vuechoixgarde.spec` lists `PySide6.QtSvg` in `_excludes` → must be removed from the excludes for SVG icons.
- Default slot colours (`core/slots.py:58-62`: `#CE93D8 #64B5F6 #81C784 #FFD54F #FF7B7B`) are pastel and fail 4.5:1 on a light panel. Decision: stored colours stay unchanged; at display time a pure function `ensure_contrast()` darkens/lightens them (hue kept) until NFR-022 holds.
- Progress text is asserted in many UI tests (`text("progress")`, e.g. "1 of 3"); these tests must be updated to the new text.
- Both `_build_ui` edits (Part C and D) touch the same function → they must not run in parallel.

### Global rules for every part

- Code and comments in British English; chat/handoff in German. Strong typing (pyright `standard` must pass), no `# type: ignore` without reason.
- Never read forbidden files (see `dgpt.md`). Do not touch `.env*`, `*secret*`, `*token*` etc.
- After each part run: `QT_QPA_PLATFORM=offscreen uv run pytest -q`, `uv run ruff check src tests`, `uv run ruff format --check`, `uv run pyright`. Fix failures caused by the change; if a failure looks unrelated or needs a decision, stop and report.
- After each part update `.deutschlandgpt/handoff.md` (results, decisions, open points, changed files; plan status table in section 19) and, for B–D, the plan's progress log.
- Read large files only in the ranges named in the steps (`main_window.py` is 1600+ lines; use `searchFiles` + `readFile` with `offset`/`limit`).

---

# Part B — Theme foundation (setting, tokens, QSS, palette, contrast)

Prerequisite: Part A done. No UI layout changes in this part.

### B1. Pure helpers (tests first, `tests-first` style)

1. **`src/vuechoixgarde/core/progress.py`** is Part D. Skip here.
2. **`src/vuechoixgarde/ui/style.py`** (26 lines, read it fully; it holds `contrast_ratio`): add
   - `relative_luminance(colour: str) -> float` (refactor from the existing code, keep `contrast_ratio` behaviour),
   - `ensure_contrast(foreground: str, background: str, minimum: float = 4.5) -> str`: if `contrast_ratio >= minimum` return `foreground` unchanged (uppercased `#RRGGBB`); otherwise blend `foreground` towards black (when `relative_luminance(background) > 0.5`) or towards white (otherwise) in steps of 5 % up to 100 %, return the first blend that reaches `minimum`. Round channel values with `round()`. Result is always `#RRGGBB` uppercase.
   - Tests in `tests/unit/test_contrast.py` (append): unchanged when already sufficient; `#CE93D8` on `#FFFFFF` becomes ≥ 4.5; `#FFD54F` on `#FFFFFF` ≥ 4.5; dark background lightens `#202020`-like colours; invalid input raises `ValueError` (same as `contrast_ratio`).
3. **`src/vuechoixgarde/ui/theme.py`** (new):
   - `ThemeName = Literal["system", "light", "dark"]`, `THEME_NAMES: tuple[ThemeName, ...] = ("system", "light", "dark")`, `DEFAULT_THEME: ThemeName = "system"`.
   - `@dataclass(frozen=True) class ThemeColors` with `str` fields: `window, panel, hover, text, text_dim, border_button, border_input, border_soft, accent, busy, error, focus, handle, track`.
   - Constants (exact values):

     | token | DARK | LIGHT |
     |---|---|---|
     | window | `#2B2B2B` | `#ECECEC` |
     | panel | `#383838` | `#FFFFFF` |
     | hover | `#4A4A4A` | `#DCDCDC` |
     | text | `#F2F2F2` | `#1F1F1F` |
     | text_dim | `#B0B0B0` | `#5A5A5A` |
     | border_button | `#7A7A7A` | `#7A7A7A` |
     | border_input | `#8A8A8A` | `#767676` |
     | border_soft | `#686868` | `#B0B0B0` |
     | accent | `#6FA8DC` | `#1A5FB4` |
     | busy | `#F2D06B` | `#8A5A00` |
     | error | `#FF8A80` | `#B3261E` |
     | focus | `#FFFFFF` | `#000000` |
     | handle | `#777777` | `#A0A0A0` |
     | track | `#4A4A4A` | `#D0D0D0` |

   - `resolve_colours(name: ThemeName, system_is_dark: bool | None) -> ThemeColors`: `dark`→DARK, `light`→LIGHT, `system`→DARK if `system_is_dark is None or system_is_dark` else LIGHT.
   - `render_stylesheet(colours: ThemeColors) -> str`: reads `resources/theme.qss` (path `Path(__file__).parents[1] / "resources" / "theme.qss"`), renders with `string.Template(...).substitute(...)` (`$window`, `$panel`, …).
   - `build_palette(colours: ThemeColors) -> QPalette`: roles Window=window, WindowText=text, Base=panel, AlternateBase=hover, Text=text, Button=panel, ButtonText=text, ToolTipBase=panel, ToolTipText=text, PlaceholderText=text_dim, Highlight=accent, HighlightedText=`#FFFFFF`; Disabled group: WindowText/Text/ButtonText=text_dim.
   - Module state: `_current: ThemeColors = DARK`; `current_colours() -> ThemeColors`.
   - `system_is_dark() -> bool | None`: `QGuiApplication.styleHints().colorScheme()`; `Qt.ColorScheme.Dark`→True, `Light`→False, else `None`.
   - `apply_theme(name: ThemeName) -> ThemeColors`: gets `QApplication.instance()` (raise `RuntimeError` if `None`), `app.setStyle("Fusion")` once, `app.setPalette(build_palette(c))`, `app.setStyleSheet(render_stylesheet(c))`, stores `_current`, returns `c`.
4. **`src/vuechoixgarde/resources/theme.qss`** (new): copy `dark.qss`, replace every colour literal by the token (mapping): `#2B2B2B`→`$window`; `#383838`→`$panel`; `#F2F2F2`→`$text`; `#4A4A4A` (hover)→`$hover`; `#7A7A7A`→`$border_button`; `#8A8A8A`→`$border_input`; `#686868`→`$border_soft`; `#B0B0B0`→`$text_dim`; `#F2D06B`→`$busy`; `#FF8A80`→`$error`; `#FFFFFF` in focus rules→`$focus`; `#FFFFFF` border of `QLabel#colorSample`→`$text`; `#6FA8DC`→`$accent`; `#777777` in `QProgressBar` border→`$border_soft`, in `QScrollBar::handle`→`$handle`. Keep the font rules. Add rules (new):
   - `QToolTip { background-color: $panel; color: $text; border: 1px solid $border_soft; }`
   - `QMenu { background-color: $panel; color: $text; border: 1px solid $border_soft; }` and `QMenu::item:selected { background-color: $hover; }` and `QMenu::item:disabled { color: $text_dim; }`
   - `QComboBox`, `QAbstractItemView` backgrounds follow the generic `QWidget` rule; verify visually (B5).
   Delete `resources/dark.qss`.
5. **Tests `tests/unit/test_theme.py`** (new, no Qt widgets): `resolve_colours` for all name/scheme combinations (including `None`→dark); `render_stylesheet(DARK)` and `(LIGHT)` contain no `$` and no unreplaced token; contrast ≥ 4.5 for both themes for pairs: text/window, text/panel, text/hover, text_dim/window, text_dim/panel, accent/panel, accent/window, busy/window, error/panel, error/window; non-text ≥ 3.0: border_input/panel, focus/window; default slot colours (`DEFAULT_SLOTS` from `vuechoixgarde.core.slots`) after `ensure_contrast(slot.color, colours.panel)` ≥ 4.5 on both panels. If a LIGHT pair fails, darken only that LIGHT token in steps of 8 % lightness until it passes and note the new value in the handoff (do not change DARK values; `test_contrast.py` keeps asserting them).

### B2. Settings model, store, service

Read first: `ports/models.py:81-100`, `store/settings.py:24-60, 91-260`, `app/service.py:775-830, 1320-1345, 1540-1565`, `app/session.py:215-230`, `app/keys.py:10-35`.

1. `ports/models.py` `Settings`: add field `theme: str` directly after `sound_enabled`.
2. `store/settings.py`:
   - `_SETTINGS_SCHEMA_VERSION = 3`; `_SETTINGS_FIELDS` gets `"theme"`; add `_LEGACY_SETTINGS_FIELDS = _SETTINGS_FIELDS - {"theme"}`.
   - `_parse_settings`: accept schema versions 1, 2, 3. For 1 and 2 require the key set `_LEGACY_SETTINGS_FIELDS`, for 3 the key set `_SETTINGS_FIELDS`. Legacy files get `theme="system"`. Keep the existing version-1 slot-mode handling.
   - `_migrate_legacy_settings`: for version < 3 set `schema_version=3`, `theme="system"` (keep the existing version-1 move-slot addition), validate, save (as today).
   - `defaults()`: `theme="system"`. `save` payload: `"theme": settings.theme`. `validate_settings`: `theme` must be one of `"system"`, `"light"`, `"dark"` (raise the same exception type as for `language`).
3. `app/session.py:~218` and `app/keys.py:~17`: pass `theme=settings.theme` in the positional `Settings(...)` reconstruction.
4. `app/service.py`: `save_settings_and_profile_slots(..., language, sound_enabled, theme: str, ...)` (required, directly after `sound_enabled`), pass through both save paths; `save_preferences(..., theme: str | None = None)`; `_settings_with(..., theme: str | None = None)` uses `theme if theme is not None else settings.theme`.
5. Tests: update every `Settings(` construction (`tests/integration/test_store.py:60,86`, `tests/unit/test_app_phase4.py:27`, `tests/unit/test_settings.py:25`) and every call of `save_settings_and_profile_slots` / `save_preferences` found with `searchFiles` in `tests/` (e.g. `test_phase6_service.py`, `test_phase7_combined_save.py`, `test_app_phase4.py`). Add tests in `tests/unit/test_settings.py`: schema-1 file → loads, migrated file on disk has `schema_version == 3` and `theme == "system"`; schema-2 file likewise; schema-3 file with `theme: "light"` round-trips; invalid `theme: "blue"` → damaged/validation error as for an invalid language; schema-3 file *without* `theme` → damaged. Update the existing assertions at `test_settings.py:82-95,112,117,140` from version 2 to 3 where they assert the migrated output.

### B3. Apply the theme in the UI

1. `ui/main_window.py`:
   - Replace lines 227-229 (`stylesheet = … self.setStyleSheet(…)`) by `self._apply_theme(runtime.settings.theme)`.
   - New methods: `_apply_theme(self, name: str) -> None` (narrow to `ThemeName` via `name if name in THEME_NAMES else DEFAULT_THEME`, call `theme.apply_theme`, store `self._theme_name`, then `self._refresh_icons()`), `_refresh_icons(self) -> None` (for now: only `self._sync_image_list_button(self.image_list_dock.isVisible())`; Part C extends it), `_on_system_scheme_changed(self, *_: object) -> None` (if `self._theme_name == "system"` → `_apply_theme("system")`). Connect `QGuiApplication.styleHints().colorSchemeChanged` to it in `__init__` after `_apply_theme`; disconnect in the window's close/cleanup path that already exists (find with `searchFiles "def closeEvent"`; if none exists, connect with the window as context: `colorSchemeChanged.connect(self._on_system_scheme_changed)` is auto-disconnected when `self` is destroyed).
   - `_sync_image_list_button` (~446): colour = `theme.current_colours().text` instead of the palette colour (temporary, until Part C replaces the triangle).
   - In `_show_settings` (~481-547): pass `theme=submission.theme` to `save_settings_and_profile_slots`; after success call `self._apply_theme(submission.theme)` before `_retranslate()`.
2. Slot-colour adaptation at display time (use `ensure_contrast` with `theme.current_colours().panel` unless stated):
   - `main_window.py:771` and `:917` (stripes): `ensure_contrast(color, panel)`.
   - `main_window.py:1213` and `:1251` (status-bar text): `ensure_contrast(color, window)`.
   - `ui/image_list.py:179` (stars): `ensure_contrast(color, option.palette.color(QPalette.ColorRole.Base).name())`.
   - `ui/image_view.py` `set_accent_color` frame colour: `ensure_contrast(color, window)` where the colour is applied.
   - Do **not** change `settings_dialog.py:256/302/331` (the dialog's warning stays defined against the dark panel; the colour swatch shows the stored colour).
   - Other slot-colour uses: `searchFiles` for `.color` in `ui/*.py`; apply the same rule, text/markers vs. the surface they sit on.
   - Re-apply on theme change: after `_apply_theme`, if a view exists call `self._apply_view(self.view)` and rebuild the slot bar (the existing method that builds slot tiles; find it near `main_window.py:917`).
3. `ui/settings_dialog.py` (read `:48-70`, `:472-500`, `:667-700` and the language row builder): add `theme: str` to `SettingsSubmission` (after `sound_enabled`); add `self.theme_combo = QComboBox()` with items (text from i18n `theme_system`, `theme_light`, `theme_dark`; `itemData` = `"system"|"light"|"dark"`) in a form row labelled `theme_label`, directly below the language row; initial value from the current settings (`runtime.settings.theme`); accessible name `theme_label`; collect `self.theme_combo.currentData()` into the submission.
4. i18n (`i18n/de.json`, `en.json`, `fr.json`, same keys everywhere; `test_i18n_catalogs.py` enforces this):

   | key | de | en | fr |
   |---|---|---|---|
   | theme_label | Darstellung | Appearance | Apparence |
   | theme_system | System | System | Système |
   | theme_light | Hell | Light | Clair |
   | theme_dark | Dunkel | Dark | Sombre |

5. `packaging/vuechoixgarde.spec`: replace the data entry for `dark.qss` by `theme.qss` (same pattern as the neighbouring entries).
6. Tests (`tests/ui/test_theme_ui.py`, new, pytest-qt): window with `theme="light"` → `QApplication.palette().color(QPalette.ColorRole.Window).name().upper() == "#ECECEC"`; `theme="dark"` → `#2B2B2B`; `theme="system"` under the offscreen platform → dark; settings dialog contains `theme_combo` with 3 entries and the submission carries the chosen value; saving "light" from the dialog flow changes the palette without restart (use the existing helper in `tests/ui/test_phase6_ui_flows.py` for submitting settings); `image_list_button` icon pixmap differs between light and dark.

### B4. Cleanup

`searchFiles` for `dark.qss` in `src`, `tests`, `packaging`, `tools`, `docs`; fix remaining references (not in change-history rows).

### B5. Verify

Run the four checks. Visual check: write a throwaway script in the scratch folder that creates `MainWindow` with fake runtime (copy the pattern from `tests/ui/test_main_window.py` fixtures), applies LIGHT and DARK, and saves `window.grab().save(...)` to the scratch folder; open both PNGs with `readImage` and describe: readable text, no black-on-dark or white-on-white elements, slot bar legible, menu/tooltips themed. Fix tokens or QSS rules accordingly.

## Progress log

- 2026-12-22 B1: done — added pure colour-contrast helpers, theme definitions, tokenised QSS and theme/contrast tests. Targeted tests: 13 passed; full suite: 573 passed, 1 Windows-specific skip; Ruff check passed. Initial Ruff format/Pyright findings were corrected and both checks passed on rerun. DARK/LIGHT contrast assertions passed; no LIGHT token adjustment was needed.

- 2026-12-22 B2: implemented schema v3, theme persistence, and v1/v2 migration; targeted Settings/Store/Service tests: 76 passed. The full-suite process ended with truncated output and unknown exit status; it was not rerun following the system notice.
- 2026-12-22 B3: implemented QApplication-level themes, system-scheme refresh, display-only slot contrast, the settings selector, de/en/fr labels, and package data. Theme/i18n tests: 19 passed; MainWindow tests: 26 passed; final Ruff check, format check, and Pyright passed. The broader regression process ended with truncated output and unknown exit status; it was not rerun following the system notice.
- 2026-12-22 B4: done — no dark.qss references remain in src/, tests/, or packaging/; CHANGELOG.md was left untouched.
- 2026-12-22 B5: pending — the requested LIGHT/DARK PNG visual inspection was not performed because no accessible conversation scratch path was available.
- 2026-12-22 B5: done — the full pytest log reported 579 passed, 1 skipped in 118.96s. The runner returned unknown exit status (—), and no EXIT marker was present in the log; the command was not repeated. LIGHT and DARK MainWindow captures, context menus, and tooltip-screen captures were visually inspected; offscreen text rendered. The temporary .pytest_cache/b5 directory was removed after inspection.
