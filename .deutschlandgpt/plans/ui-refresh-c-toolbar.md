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

# Part C — Icons and new top bar

Prerequisite: Part B done.

### C1. Lucide assets

1. In the scratch folder: `npm pack lucide-static@1.95.0` (needs network; if it fails, stop and tell the user), then `tar -xzf lucide-static-1.95.0.tgz` for `package/LICENSE` and `package/icons/{folder-open,refresh-cw,settings,circle-help,panel-right-open,panel-right-close}.svg`. If `circle-help.svg` is missing use `circle-question-mark.svg` and save it under the name `circle-help.svg`. Do not pass whole directories to other tools.
2. Copy the six SVG files to `src/vuechoixgarde/resources/icons/` and `package/LICENSE` to `src/vuechoixgarde/resources/icons/LICENSE-lucide.txt` (unchanged).
3. `tools/generate_third_party_notices.py`: add a curated row (same mechanism as the pi-heif and sound rows): `Lucide icons (lucide-static 1.95.0)`, licence `ISC (some icons MIT)`, `https://lucide.dev`, note that the licence text is `resources/icons/LICENSE-lucide.txt`. Run the generator the way `docs/development.md` describes (search it with `searchFiles "generate_third_party_notices"`), so `THIRD_PARTY_NOTICES.md` is regenerated, not hand-edited.
4. `packaging/vuechoixgarde.spec`: add the `resources/icons` directory to `_datas` (same pattern as the sounds directory entry); remove `"PySide6.QtSvg"` from `_excludes` (keep `PySide6.QtSvgWidgets` excluded); add `"PySide6.QtSvg"` to the hidden imports next to `QtGui`. Run `uv run pytest tests/unit/test_bundle_check.py -q`; if a rule there forbids QtSvg, stop and report instead of editing the rule.

### C2. Icon renderer

`ui/icons.py`: add (keep `triangle_icon` until its last use is removed in C3, then delete it and its tests if they exist; check with `searchFiles "triangle_icon"`):

```python
def lucide_icon(name: str, colour: str, disabled_colour: str, size: int = 20) -> QIcon: ...
```

Behaviour: reads `resources/icons/{name}.svg` (raise `FileNotFoundError` with the name for unknown icons), replaces `currentColor` with the hex colour, renders to a `QPixmap(size * dpr, size * dpr)` (dpr = `QGuiApplication.primaryScreen().devicePixelRatio()` or 1.0 when no screen), `setDevicePixelRatio(dpr)`, transparent background, `QSvgRenderer(QByteArray(...))`; builds a `QIcon` with the normal pixmap and a second pixmap in `disabled_colour` registered with `QIcon.Mode.Disabled`. Cache with `functools.lru_cache` on a private helper returning `QPixmap`, keyed by `(name, colour, size, dpr)`.
Tests `tests/ui/test_icons.py`: each of the six names renders non-null, non-empty pixmap; pixels contain the requested colour and not the other theme's; disabled mode pixmap differs; unknown name raises.

### C3. Top bar

Read `main_window.py:100-102` (constants), `:236-269` (top bar), `:360-370` (`_set_open_state`), `:399-460` (`_retranslate`, `_sync_image_list_button`), and use `searchFiles` for `reconcile_button`, `settings_button`, `help_button`, `refresh_button`, `sort_button` in `src` and `tests` to find all other uses.

1. Layout in `_build_ui` (replace the `top` block, keep attribute names): `QToolButton` for all buttons, `setIconSize(QSize(20, 20))`, `setMinimumHeight(32)`, `setAutoRaise(False)` (style comes from QSS). Order: `open_button` (icon `folder-open`, text `open_folder_short`, `ToolButtonStyle.ToolButtonTextBesideIcon`), `refresh_button` (icon `refresh-cw`, icon only), vertical separator (`QFrame`, `VLine`, object name `toolSeparator`), `profile_label` (stretch 1, unchanged), `sort_button` (text only), separator, `settings_button` (icon `settings`, `popupMode = InstantPopup`, menu), `help_button` (icon `circle-help`), `image_list_button` (icon `panel-right-open` when collapsed, `panel-right-close` when expanded; keep the property `panelExpanded` and the `_sync_image_list_button` signature). Remove `reconcile_button`.
2. Menu: `self.settings_menu = QMenu(self)`; `self.settings_action = self.settings_menu.addAction(text("settings_menu_item"))` → `triggered` → `self._open_settings`; `self.reconcile_action = self.settings_menu.addAction(text("reconcile_menu_item"))` → `triggered` → `lambda: self._run_file(self.runtime.service.reconcile)`; `reconcile_action.setToolTip(text("reconcile_tooltip"))` and `setStatusTip` same text; `self.settings_button.setMenu(self.settings_menu)`. Enabled state: `_set_open_state` sets `self.reconcile_action.setEnabled(opened and self.runtime.register_available)`; `sort_button`/`refresh_button` as before.
3. Texts: `sort_button.setText(text("sort_descending_short" if descending else "sort_ascending_short"))` wherever `sort_ascending`/`sort_descending` were used for the *text* (`_build_ui`, `_retranslate`, `_apply_view` ~792-794); the old keys stay as accessible names (`setAccessibleName(text("sort_ascending"|"sort_descending"))`, updated together with the text) and the tooltip uses `sort_tooltip_ascending|descending`. Tooltips: `open_button` → `open_folder_tooltip`, `refresh_button` → `refresh_tooltip`, `settings_button` → `settings_menu_tooltip`, `help_button` → `help_tooltip`; accessible names stay `open_folder`, `refresh`, `settings`, `help`, `image_list_toggle_accessible`.
4. `_refresh_icons()` (introduced in B3) now sets the icons of `open_button`, `refresh_button`, `settings_button`, `help_button` and the image-list button via `lucide_icon(name, c.text, c.text_dim)`; `_sync_image_list_button` uses `panel-right-open` (collapsed) / `panel-right-close` (expanded). `_retranslate` updates all texts, tooltips, accessible names and menu action texts.
5. Remove `triangle_icon` usage; delete `triangle_icon` from `icons.py`.
6. i18n keys (all three catalogs; `\t` = tab, shows the shortcut right-aligned in the menu):

   | key | de | en | fr |
   |---|---|---|---|
   | open_folder_short | Öffnen | Open | Ouvrir |
   | open_folder_tooltip | Ordner öffnen… (Strg+O) | Open folder… (Ctrl+O) | Ouvrir un dossier… (Ctrl+O) |
   | refresh_tooltip | Bildliste aktualisieren (F5) | Refresh image list (F5) | Actualiser la liste des images (F5) |
   | help_tooltip | Hilfe (F1) | Help (F1) | Aide (F1) |
   | settings_menu_tooltip | Einstellungen und Werkzeuge | Settings and tools | Paramètres et outils |
   | settings_menu_item | Einstellungen…\tStrg+, | Settings…\tCtrl+, | Paramètres…\tCtrl+, |
   | reconcile_menu_item | Kopierregister abgleichen | Reconcile copy register | Rapprocher le registre des copies |
   | reconcile_tooltip | Prüft, ob die kopierten Dateien in den Zielordnern noch vorhanden sind | Checks whether the copied files still exist in the destination folders | Vérifie que les fichiers copiés existent toujours dans les dossiers de destination |
   | sort_ascending_short | A-Z ↓ | A-Z ↓ | A-Z ↓ |
   | sort_descending_short | Z-A ↑ | Z-A ↑ | Z-A ↑ |
   | sort_tooltip_ascending | Sortierung A-Z. Klicken zum Umkehren | Sorted A-Z. Click to reverse | Tri A-Z. Cliquer pour inverser |
   | sort_tooltip_descending | Sortierung Z-A. Klicken zum Umkehren | Sorted Z-A. Click to reverse | Tri Z-A. Cliquer pour inverser |

   Existing keys `refresh`, `reconcile`, `settings`, `help`, `open_folder`, `sort_ascending`, `sort_descending` remain (accessible names / dialogs). If `reconcile` is used nowhere after the change (`searchFiles`), keep it anyway (the catalog test requires equal key sets, not usage).
7. `resources/theme.qss`: add (tokens only):
   - `QToolButton { background-color: transparent; border: 1px solid transparent; border-radius: 6px; padding: 5px 8px; }`
   - `QToolButton:hover { background-color: $hover; }`, `QToolButton:pressed { background-color: $border_soft; }`, `QToolButton:disabled { color: $text_dim; }`
   - `QToolButton::menu-indicator { subcontrol-origin: padding; subcontrol-position: right bottom; right: 3px; bottom: 3px; }` and `QToolButton[popupMode="2"] { padding-right: 14px; }` (if the property selector does not match, set `padding-right` through an object name `settingsButton` instead).
   - `QFrame#toolSeparator { background-color: $border_soft; max-width: 1px; margin: 4px 2px; }`
   - Add `QToolButton:focus` to the existing focus rule list.
8. Tests: update `tests/ui/test_accessibility.py:25-36` to iterate `QPushButton` **and** `QToolButton`; update the open-button text assertions (`test_accessibility.py:79-83`, `test_help_language_sound.py:138-156`) to `open_folder_short`; add `tests/ui/test_top_bar.py`: order of x positions open < refresh < profile < sort < settings < help < image_list; no attribute `reconcile_button`; `reconcile_action` disabled without folder and enabled with folder (use the existing open-folder helper from `test_main_window.py`); triggering `reconcile_action` calls `service.reconcile` (spy like the existing tests do for refresh); sort button text changes between `A-Z ↓` and `Z-A ↑` after `_toggle_sort`; tooltips are non-empty for all icon buttons and contain `F5`/`F1`/`F2` where specified; `settings_button.menu().actions()` has exactly two actions; theme switch changes the icon pixmap of `refresh_button`; retranslation to `en`/`fr` updates texts. Keep the existing image-list tests (`test_main_window.py:605-673`); they should pass unchanged because the property `panelExpanded` and the pixmap difference remain.
9. Verify: four checks, then the screenshot procedure from B5 for light and dark with an opened folder; look at the top bar (single row, ≤ 48 px high, icons crisp, menu indicator not overlapping the gear, separators visible, sort text readable). Report what you saw.

## Progress log
- 2026-12-22 Step C1: done — Lucide assets and packaging integrated; the user-reported baseline suite was 579 passed, 1 skipped, clean exit, 1:54 min; bundle check 7 passed.
- 2026-12-22 Step C2: done — cached DPR-aware Lucide renderer; `tests/ui/test_icons.py` passed (8 tests); Ruff, format check and Pyright passed.
- 2026-12-22 Step C3 deviation approved by Robin — add only `sort_ascending_short` and `sort_descending_short` to `_UNTRANSLATED_ALLOWLIST` in `tests/unit/test_i18n_catalogs.py`, because C3.6 requires identical labels across locales and C3.8 omitted the catalog test.
- 2026-12-22 Step C3 deviation approved by Robin — replace the import from `tests.ui.test_main_window` with a minimal local copy of `_open_two_image_window` in `tests/ui/test_top_bar.py`, because `tests` is not a package; do not add `tests/ui/__init__.py` or change pytest setup.
- 2026-12-22 Step C3 stopped — `timeout 300 uv run pytest tests/ui/test_slot_view_ui.py -q` emitted `...........F.........` and the runner reported unknown exit status. Robin supplied the failure: `test_slot_view_does_not_add_top_toolbar_widgets` expected 8 top-toolbar items, but the new layout has 9; this test is not named in C3.8. No test edit made; approval is pending to update only the two expected counts to 9. Per the system notice, do not rerun this command. `test_theme_ui.py` and screenshot verification remain pending.
- 2026-12-22 Step C3 deviation approved by Robin — update only the two expected counts in `tests/ui/test_slot_view_ui.py::test_slot_view_does_not_add_top_toolbar_widgets` from 8 to 9, because the planned toolbar has seven widgets plus two separators and this test verifies only that slot-view switching leaves the count unchanged.
- 2026-12-22 Step C3 reference search — `itemAt(0)` and `top_toolbar` occur only in that slot-view test; `.count() ==` also matches `test_accessibility.py`'s unrelated `slot_layout` count. No other tests reference the old toolbar count.
- 2026-12-22 Step C3 done — UI tests passed individually with `timeout 300`: accessibility (5), async status (3), help/language/sound (9), icons (8), image list (7), keyboard (36), main window (26), navigation speed (2), phase 6 UI flows (3), settings dialog (9), top bar (7), theme UI (2); the corrected slot-view test node passed (1). The complete `test_slot_view_ui.py` file was not rerun per the system notice. `test_i18n_catalogs.py` passed (5). Ruff check passed, 174 files already formatted, Pyright 0 diagnostics. Visual review: toolbar geometry 35 px; light/dark open-folder captures show crisp icons, both separators and readable sort text; gear chevron is separate from the gear; the actual settings menu was captured separately and its two actions/shortcut are legible. User runs the final full suite; it was not run by the agent.
- 2026-12-22 Post-C3 regression — Robin's full-suite run reported 593 passed, 1 skipped and one `test_ui_text_source_uses_named_placeholders` failure (`3 von 8` instead of English). Reproduced by running `test_top_bar.py` before `test_ui_texts_style.py`; the topbar retranslation test left global `_LANGUAGE` set to German. Added a `monkeypatch` restoration in that test only. The ordered UI/text regression run now passes (23 passed); Ruff, format check (174 files), and Pyright (0 diagnostics) pass. Robin's final full-suite run after the fix: 594 passed, 1 skipped in 171.66 s; the plan is complete.
