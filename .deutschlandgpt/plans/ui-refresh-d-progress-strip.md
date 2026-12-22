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

# Part D — Progress strip and percentage text

Prerequisite: Part C done (same function `_build_ui`).

### D1. Pure percentage rule (tests first)

`src/vuechoixgarde/core/progress.py` (new): `def progress_percent(current: int, total: int) -> int`: `0` if `total <= 0` or `current <= 0`; `100` if `current >= total`; otherwise `min(99, max(1, round(current * 100 / total)))`. Use `int(...)`-safe integer arithmetic (`(current * 200 + total) // (2 * total)` to avoid banker's rounding). Tests `tests/unit/test_progress.py`: (0,0)→0, (0,10)→0, (1,272)→1, (136,272)→50, (271,272)→99, (272,272)→100, (1,1)→100, (5,3)→100, negative inputs → 0, monotone for all `current` in `range(0, 273)` with `total=272`.

### D2. i18n

Replace key `progress` by `progress_with_percent` in all catalogs: de `{current} von {total} ({percent} %)`, en `{current} of {total} ({percent}%)`, fr `{current} sur {total} ({percent} %)`. Keep `progress_accessible`. Update `tests/unit/test_ui_texts_style.py:10-16` to `text("progress_with_percent", current=3, total=8, percent=38) == "3 of 8 (38%)"` (English default there; confirm by reading the test). `searchFiles` for `"progress"` in `src` for other users (help texts etc.).

### D3. Widget and layout

Read `main_window.py:100-102`, `:290-345` (info row, progress, slot panel) and `:795-840` (`_apply_view` progress part).

1. `_build_ui`: restructure the root so that the strip can span the full width:
   - `layout` (root `QVBoxLayout`) gets `setContentsMargins(0, 0, 0, 0)` and `setSpacing(0)`.
   - `upper = QWidget()` with its own `QVBoxLayout` (margins 12, 12, 12, 10; spacing 10) holding the top bar layout, `slot_view_banner` and `image_view` (stretch 1). `layout.addWidget(upper, 1)`.
   - `self.progress` stays a `QProgressBar`: `setObjectName("progressStrip")`, `setTextVisible(False)`, `setFixedHeight(3)`, `setRange(0, 100)`, `setValue(0)`, accessible name `progress_accessible`, size policy Expanding/Fixed; `layout.addWidget(self.progress)` directly after `upper`.
   - `lower = QWidget()` with its own `QVBoxLayout` (margins 12, 8, 12, 12; spacing 10) holding the info row, `slot_panel` and `busy_label`. `layout.addWidget(lower)`.
   - Info row: filename label (stretch 1), separator, star, selected label, `progress_text` (right-aligned: `setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)`). Remove the progress bar from the row. Delete the constants `_INFO_NAME_STRETCH` and `_INFO_PROGRESS_STRETCH` and their comment (`:100-102`) and the `setMinimumWidth(240)` on the bar.
2. `_apply_view` (~795-820): progress text `text("progress_with_percent", current=…, total=…, percent=progress_percent(current, total))` with `current = 0` when there is no current image; bar: `setRange(0, max(1, image_count))`, `setValue(image_index or 0)`; remove the `setRange(0, 0)` (indeterminate) branch. `_retranslate` (~429-438): default text `text("progress_with_percent", current=0, total=0, percent=0)`; every other use of `text("progress", …)` (search) switched likewise; accessible names of `progress_text` follow its text as before.
3. `resources/theme.qss`: replace the existing `QProgressBar` rules and `QProgressBar:focus` entry by
   - `QProgressBar#progressStrip { background-color: $track; border: none; border-radius: 0; }`
   - `QProgressBar#progressStrip::chunk { background-color: $accent; border-radius: 0; }`
   and remove `QProgressBar:focus` from the focus rule list.
4. Tests: replace `tests/ui/test_main_window.py:575-597` (`test_progress_bar_is_wide_and_last_in_the_information_row`) by `test_progress_strip_spans_window_width_below_image`: `progress.height() == 3`; `progress.width() == window.centralWidget().width()` (full width, no margin); `progress.geometry().top() >= image_view.geometry().bottom()` (map both to the central widget); `progress_text` is right of `selected_label`; no `QProgressBar` inside the info row layout. Update every assertion on progress text found by `searchFiles "progress_text"` in `tests/` (`test_main_window.py:264-297, 397-414, 735, 806-877`; `test_slot_view_ui.py:203-214, 294-317`; `test_accessibility.py:79-83`; `test_help_language_sound.py:138-156`) to the new format, e.g. `"1 of 3 (33%)"` (compute the expected percentage with the rule in D1, not by running the code). Slot-view range/value assertions stay valid (`range (0, n)`, `value = index`); adjust only if they assumed the indeterminate `(0, 0)` range for empty lists.
5. Verify: four checks; screenshots (light + dark, image shown, first/middle/last image) as in B5: strip visible at the left/right window edges, 3 px, accent colour on neutral track, text right-aligned with percentage. Report what you saw.

### D4. Wrap-up (after the last part)

Update `docs/manual-test-plan.md` result columns only if the user asks. Update `.deutschlandgpt/handoff.md` with the final state of A–D, the actual LIGHT token values if changed in B1, and open points (system scheme follow-up on Linux desktops not manually verified; macOS/Windows rendering of Lucide icons not verified). Confirm to the user in one sentence what was added to the handoff.

---

## Risks

| Risk | Handling |
|---|---|
| Existing `settings.json` rejected after schema bump | v1/v2 key sets stay accepted, migration + tests (B2) |
| Light-theme contrast of slot colours | `ensure_contrast()` at display time, tested for default slots on both panels |
| QSS/palette interplay (Fusion) looks different from today | Screenshot review in B5/C3/D3 before reporting done |
| QtSvg in PyInstaller bundle | Spec change in C1, `test_bundle_check` run; build not run locally (not verified) |
| `npm pack` needs network | Stop and report; no fallback icons are invented |
| Many UI tests touch progress text/buttons | Explicit test update lists in C3.8 and D3.4 |
| Part C and D edit the same function | Sequential execution only |
