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

# Part A — Requirements and documentation (ground truth)

Goal: change SRS and docs first. Only text; no code. Approval of this plan counts as the user's release for these SRS changes (dgpt.md rule 3).

### A1. `docs/requirements.md`

Edit each place with `editFile` (exact strings below). Language of the SRS is English.

1. **Header** (line 4): `**Version:** 0.9` → `**Version:** 0.10`.
2. **FR-007** (line 111): replace `and a visible control) MUST rebuild` by `and a visible control, an icon button in the top bar with a tooltip naming the command and its key) MUST rebuild`.
3. **FR-009** (line 116): replace `A visible control MUST switch` by `A visible control in the top bar showing the current direction as text (“A-Z ↓” ascending, “Z-A ↑” descending) MUST switch`.
4. **FR-028** (line 129): replace the whole sentence `The application MUST show the position … as text and as a progress bar.` by:
   `The application MUST show the position of the current image and the total number of images of the active image list as text with a percentage (e.g. “12 of 80 (15 %)”) in the information line and as a thin progress strip (about 3 px high) spanning the full window width directly below the image area. The strip contains no text. The percentage is rounded, is at least 1 % once an image is shown, is 100 % only on the last image and 0 % when there is no current image.`
   Keep the following sentence (`The progress bar reflects the position only …`) but replace “progress bar” with “progress strip”.
5. **FR-060** (line 183): in the list of global settings insert `user interface language, theme (FR-089), sound on/off, …`.
6. **FR-070** (line 191): after `MUST be available as a manual command` insert ` (an entry of the drop-down menu of the settings button in the top bar, enabled only while a folder is open and the copy register is available)`.
7. **FR-086** (line 215): replace `F1 and a visible control MUST open` by `F1 and a visible icon button in the top bar MUST open`.
8. **FR-088** (lines 217-220): replace the whole requirement (heading line and three bullets) by:

   ```
   - **FR-088 — Appearance (SHOULD):** The interface SHOULD use a modern, flat design in a dark and a light variant:
     - dark variant: dark grey background around the image (approx. `#2B2B2B`), slightly lighter panels (approx. `#383838`), light grey text; light variant: light grey background (approx. `#ECECEC`), white panels, dark grey text,
     - a single accent color for controls; slot colors are used only for slot-related elements and are, where necessary, lightened or darkened for display so that NFR-022 holds in both variants; the stored slot colors are never changed,
     - the operating system's standard sans-serif font, slightly rounded corners, no decorative effects that distract from the image.
   - **FR-089 — Theme selection (MUST):** The settings MUST offer the choices “System”, “Light” and “Dark”. The default is “System”: the variant of the operating system is used, and, while “System” is selected, follows its changes at runtime; if the operating system does not report a variant, the dark variant is used. A change takes effect immediately after saving the settings, without a restart.
   - **FR-090 — Top bar (MUST):** The top bar MUST be a single compact row. From left to right: the button “Open” (icon and text), the refresh icon button (FR-007), the active profile (FR-040), the sort direction button (FR-009), the settings button with a drop-down menu containing “Settings…” and “Reconcile copy register” (FR-070), the help icon button (FR-086) and, as last element, the image-panel button (FR-131). Icon-only buttons MUST have a tooltip with the command name and, where one exists, its key, and an accessible name. Icons MUST be open-source icons recolored to the active theme; they MUST NOT convey state by color alone (NFR-021).
   ```
9. **FR-131** (line 270): replace `its icon is a triangle pointing left while the panel is collapsed and pointing right while it is expanded.` by `its icon is a side-panel symbol that shows an opening panel while the panel is collapsed and a closing panel while it is expanded.`
10. **NFR-022** (line 330): replace `on the dark slot panel` by `on the slot panel of the active theme (FR-088)`.
11. **Acceptance criteria**: append after item 36 (line 386):
    - `37. The settings offer System/Light/Dark; Light and Dark change all windows and icons immediately; System follows the operating system (FR-088, FR-089).`
    - `38. The top bar is a single row as specified in FR-090; the reconcile command is reachable from the settings drop-down menu only; icon buttons have tooltips with keys.`
    - `39. A thin full-width progress strip sits below the image; the information line shows “12 of 80 (15 %)” (FR-028).`
12. **Test requirements** (line ~393, “Additional tests (version 0.9)”): add a new bullet below it: `- **Additional tests (version 0.10):** contrast of all theme color pairs and of adapted slot colors in both themes, theme setting persistence and migration of settings schema 1 and 2 to 3, theme switching at runtime, icon recoloring, top-bar structure and tooltips, progress percentage rules and strip geometry.`
13. **Change history**: append row after `| 0.9 | …`:
    `| 0.10 | 2026-12-22 | Light theme and theme setting (FR-088, FR-089, FR-060); icon top bar with reconcile in the settings menu (FR-090, FR-007, FR-009, FR-070, FR-086, FR-131); thin full-width progress strip with percentage text (FR-028); NFR-022, acceptance criteria 37–39 and test requirements adjusted. See ADR 0005. |`

### A2. `docs/technical-design.md`

1. Line 380 (Top bar row): replace by `| Top bar | One row of flat icon buttons (Lucide icons, recolored per theme): open folder (icon + text), refresh, active profile (folder name, full path as tooltip), sort direction button (“A-Z ↓” / “Z-A ↑”), settings button with drop-down menu (Settings…, Reconcile copy register), help, image-panel toggle | FR-001, FR-007, FR-009, FR-040, FR-070, FR-086, FR-090, FR-131 |`
2. Line 382 (Info line row): replace `“12 of 80”, progress bar, selection count` by `“12 of 80 (15 %)”, selection count`; add a new table row directly below the “Center” row: `| Progress strip | 3 px strip over the full window width directly below the image, accent color on a neutral track, no text; value = image position | FR-028 |`
3. Line 384 (“Styling with a Qt style sheet …”): replace the bullet by:
   `- Theming: \`ui/theme.py\` holds two token sets (\`DARK\`, \`LIGHT\`: window, panel, text, accent, …). \`resources/theme.qss\` is a \`string.Template\` rendered with the active tokens and set on the \`QApplication\` together with a matching \`QPalette\` and the Fusion style. “System” resolves through \`QStyleHints.colorScheme()\` (unknown → dark) and follows \`colorSchemeChanged\`. Slot colors are adapted for display by \`ensure_contrast()\` (\`ui/style.py\`); stored values never change. All text/background pairs of both themes are tested for ≥ 4.5:1 (NFR-022); focus is shown with a visible outline (NFR-023).`
4. After the bullet list of §9.1 add a short subsection `### 9.2 Icons`: `Icons are the Lucide SVG files in \`resources/icons/\` (ISC licence, pinned lucide-static 1.95.0; licence text shipped as \`resources/icons/LICENSE-lucide.txt\`). \`ui/icons.py: lucide_icon(name, color, size)\` replaces \`currentColor\` in the SVG text with the theme color and renders it with \`QSvgRenderer\` (\`QtSvg\`, no plugins) at the device pixel ratio.` (If a §9.2 already exists, use the next free number.)
5. §6.2 `settings.json`: in the field table (after line 244 `schema_version`) add the row `| \`theme\` | \`"system"\` \| \`"light"\` \| \`"dark"\`, default \`"system"\` |`; below line 252 (“Settings schema version 2 …”) add: `Settings schema version 3 adds \`theme\`. Version 1 and 2 files remain readable (without \`theme\`); on load they are migrated (\`theme = "system"\`, the version-1 slot rules are applied as before) and saved as version 3.`
6. Line ~469 (QtMultimedia/QtNetwork paragraph): append the sentence `QtSvg is bundled for the SVG icons; QtSvgWidgets stays excluded.`

### A3. Other docs

- `docs/user-guide.md` line 21: replace `Use the rightmost triangle button in the top bar (left-pointing to expand, right-pointing to collapse) or press \`F2\`` by `Use the rightmost side-panel button in the top bar or press \`F2\``. Add a short section “Appearance” (3 sentences: Settings → Appearance → System/Light/Dark; System follows the OS) and a section “Top bar” with a 6-row table (button / what it does / key): Open (Ctrl+O), Refresh (F5: rebuilds the image list, e.g. after files were added or removed in the folder, keeps the current image), Sort (switch A-Z / Z-A), ⚙ menu → Settings (Ctrl+,) and Reconcile copy register (checks whether copied files still exist in the destination folders; runs automatically when a folder is opened; never changes image files), Help (F1), Image panel (F2).
- `docs/manual-test-plan.md`: line 52 → `| 36 | The image-panel button is rightmost; its icon shows an opening panel when collapsed and a closing panel when expanded; button state and icon stay in sync when using \`F2\` | | | | |`; line 53 → `| 37 | A 3 px progress strip spans the full window width directly below the image; the information line reads “n of N (p %)”; no percentage box exists | | | | |`. Append rows (continue numbering): theme System/Light/Dark switches immediately (also dialogs, help, slot bar, icons readable); with “System” a change of the OS colour scheme is followed while running; reconcile is reachable via the ⚙ menu and disabled without an open folder; all icon buttons show tooltips with keys.
- `docs/keyboard-test-checklist.md`: add one line to the checklist: Tab order of the top bar (Open → Refresh → Sort → ⚙ → Help → Image panel); Enter/Space on ⚙ opens the menu, arrow keys select, Enter triggers.
- `docs/known-limitations.md`: add `System theme: on platforms or Qt builds that do not report the colour scheme the dark variant is used; choose Light explicitly if needed.`
- `CHANGELOG.md`: append bullets under 0.1.0: `- Added Light/Dark/System theme, a compact icon top bar (Lucide icons) with reconcile in the settings menu, and a thin full-width progress strip with percentage text.`
- `THIRD_PARTY_NOTICES.md` is generated: handled in Part C (do not edit by hand).
- **New** `docs/adr/0005-theme-and-icon-set.md` (follow the layout of `docs/adr/0004-slot-view-and-move-back.md`; read it first for the headings). Content: Context (light theme, outdated top bar, wrong icon colour); Decision (token-based theme in `ui/theme.py` + QSS template + `QPalette` + Fusion; `system` default, unknown → dark; slot colours adapted at display time, not stored; Lucide SVGs rendered via `QtSvg`; settings schema 3 with migration); Alternatives rejected (two static QSS files → duplication; system palette only → no control; hand-drawn icons → inconsistent; `QIcon` SVG plugin loading → extra bundle plugins; recolouring stored slot colours → data change); Consequences (QtSvg bundled, icon licence notice, tests for both themes).

### A4. Handoff and checks

- Update `.deutschlandgpt/handoff.md` (new row for this plan in section 19, “SRS 0.10 changed; implementation parts B–D pending”).
- Check: `searchFiles` in `docs/` for leftover `progress bar`, `triangle`, `dark design` (should only remain in historic change-history rows). No test run needed (docs only).

## Progress log

- 2026-12-22 Part A: done (A1–A4). Deviation: `theme` table row placed after `sound_enabled`; section 9.5 instead of 9.2 for icons (9.2 exists); “progress bar” also replaced in acceptance criteria 3 and 33.
