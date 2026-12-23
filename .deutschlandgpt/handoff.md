# Handoff – VueChoixGarde

Aktualisierung 2026-12-18: Die Abschnitte 1–17 beschreiben den Stand bis Zielordner-Management. Seitdem sind Move-Slots/Undo, Bilderpanel und Zoom im Code vorhanden (Abschnitt 18); geplant sind Zoom-Fix, Toolbar-Änderungen und die Ordneransicht (Abschnitt 19). Das Git-Working-Tree war zu Beginn der Sitzung sauber (Branch `main`, GitHub `Dalada89/VueChoixGarde`).

Status (älterer Stand): Phase 8 packaging/CI/release documentation remains in progress. The latest Zielordner-Management implementation (FR-100–FR-104) is complete in the working tree; Linux verification: 382 pytest passed, 1 Windows-only skip, Ruff format/check and Pyright pass. The QtNetwork bundle decision, Phase 7 visual/translation review, and cross-platform manual validation remain open. No commit was created.
Zweck: Fortsetzung der Arbeit auf einem anderen Rechner bzw. in einer neuen Sitzung.

## 1. Ziel des Projekts

VueChoixGarde soll gemäß `docs/requirements.md` (aktuell SRS v0.8, geplant v0.9; zuerst v0.6, siehe Abschnitt 18) als **lokal laufende Desktop-App** umgesetzt werden.

## 2. Arbeitsweise / Präferenzen

- Kommunikation auf Deutsch; Projektdokumente (Requirements, Design, ADR) auf Englisch.
- Technische Vorschläge konkret, mit Vor-/Nachteilen und mindestens zwei Varianten.
- Anwendung bleibt vollständig lokal (keine Cloud-Abhängigkeit).
- Technische Konzepte werden in `docs/` dokumentiert.
- Erst Dokumentation, dann Entwicklung. Die Entwicklung läuft in kleinen Phasen; die Umsetzung übernimmt teils ein kostengünstigeres Modell anhand eines Phasen-Prompts, danach folgt ein Review.
- Projektanweisung beachten: keine geheimen Dateien (`.env`, Schlüssel, Tokens, Backups usw.) lesen oder verarbeiten.

## 3. Bisherige Ergebnisse

| Datei | Inhalt | Status |
|---|---|---|
| `docs/requirements.md` | SRS v0.6 (FR-081/Abnahmekriterium 14 angepasst) | committet (`3059d81`) |
| Projektgerüst + Paket `core` + Unit-Tests (Phase 1) | `pyproject.toml`, `uv.lock`, `src/vuechoixgarde/…`, `tests/unit/…` | committet (`b74c738`) |
| Tastatur-Prototyp (Phase 2) | `core/native_keys.py`, `core/keys.py`, `ui/keyboard.py`, `ui/keyboard_probe.py`, `docs/keyboard-test-checklist.md`, Tests | committet (`2b7d022`) |
| `.deutschlandgpt/plans/pre-development-readiness.md` | Readiness-Prüfung vor Entwicklungsbeginn | committet |
| `.deutschlandgpt/anweisungen.md` | Projektanweisung: Handoff aktuell halten | committet (`568ed2f`) |
| `docs/technical-design.md` | Technisches Umsetzungskonzept (Abschnitte 1–15) | committet (`423c161`) |
| `docs/adr/0001-technology-choice.md` | ADR zur Technologiewahl | committet (`423c161`) |
| `.deutschlandgpt/plans/technische-umsetzung-dokumentieren.md` | Plan aus der Planungsphase | nicht committet |
| `.deutschlandgpt/README.md` | – | nicht committet |

## 4. Getroffene Entscheidungen

**Variante A: Python-Desktop-App** (verglichen mit B Electron + Vue, C Tauri, D reine Browser-App).

- Python 3.13 (Minimum 3.12), **PySide6 / Qt Widgets** als UI.
- Bildverarbeitung: **Pillow**; HEIC/HEIF-Dekodierung über **`pi-heif`**
  (nicht `pillow-heif`, da dessen Wheels GPL-lizenzierten x265 enthalten).
- Paketmanager **`uv`** (`pyproject.toml`, `uv.lock`), Linter/Formatter **Ruff**.
- Tests: **pytest**, **pytest-qt**.
- Packaging: **PyInstaller** (One-Folder-Build), CI/Releases über **GitHub Actions / GitHub Releases**.
- Persistenz: **SQLite** für Profile, Kopierregister und Recovery-Protokoll; `settings.json` für Einstellungen.
- Kopieren (FR-046): temporäre Datei → Prüfsummenvergleich → atomare Finalisierung ohne Überschreiben (OS-spezifisch).
- Priorität: HEIC-Kompatibilität ist wichtiger als von Anfang an korrekte Tastenbeschriftung.

### Tastaturkonzept (seit SRS v0.6 konform zu FR-081)

- Tasten werden von Anfang an über ihre **physische Position** erkannt (plattformspezifische Scancode-Tabellen) – die Aktion ist immer korrekt.
- Die **Beschriftung** zeigt zunächst das US-QWERTY-Zeichen und wird beim ersten Tastendruck durch das tatsächlich erzeugte Zeichen ersetzt.
- Neubelegung jederzeit in den Einstellungen per Tastendruck möglich.
- Folge: Auf Nicht-US-Layouts kann die Beschriftung bis zum ersten Drücken falsch sein. FR-081 und Abnahmekriterium 14 wurden in SRS v0.6 entsprechend angepasst; Hilfe und Doku müssen die Einschränkung erklären.
- Typprüfer: **pyright** im Modus „standard“ (technical-design 11.4).

## 5. Bekannte Risiken (Auswahl, Details in `docs/technical-design.md` Abschnitt 14)

- Scancode-Tabellen je Plattform → vor dem UI-Bau per Tastatur-Prototyp validieren.
- HEVC-Patentlage vor einer Veröffentlichung prüfen.
- Race Condition mit Fremdprogrammen zwischen Prüfung und Finalisierung (Finalisierung überschreibt nie; Restrisiko dokumentiert).
- Paketgröße / unsignierte Builds.
- Performance bei 10.000 Bildern und großen JPEGs (NFR-010/011).

## 6. Offene Punkte

Erledigt:

1. ~~SRS anpassen (FR-081, Abnahmekriterium 14)~~ → SRS v0.6.
2. ~~Typprüfer festlegen~~ → pyright, Modus „standard“.

Kann später entschieden werden:

3. **Projektlizenz:** muss mit LGPL-Komponenten (PySide6) vereinbar sein; MIT oder Apache-2.0 sind bei dynamischem Linken/One-Folder-Build möglich. Falls das GitHub-Repo öffentlich ist, früh festlegen.
4. **macOS-Intel-Build** ja/nein – relevant erst für Packaging/CI.
5. `.deutschlandgpt/` wird committet (bis auf die neue `anweisungen.md`).

### Review Phase 1 (Ergebnis)

Phase 1 checks passed: `ruff format --check`, `ruff check`, `pyright` (0 errors), `pytest` (136 tests). Ruff architecture rules are active (verified with `--show-settings` for `core`: PySide6 and network modules are blocked). No blocking findings. Review follow-ups:

- [x] Missing tests: refresh with no following image (fallback to the last image), refresh to an empty list, navigation on an empty list, and `register_available=False` with `modified` (completed in Phase 2).
- [x] `FolderSession.navigate` now exposes `boundary_reached` in its immutable read model for the FR-025 visual cue.
- [x] `validate_slot_profile` now identifies all colliding slot indexes and reports per-slot FR-034 `FolderNameError` values (Phase 3).
- [x] Key-label learning logic (Technical Design 8.1, steps 2 and 4) was added in Phase 2.
- Modules directly in the package root (`__main__.py`, later `bootstrap.py`) have no PySide6 import restriction; this is intentional because bootstrap may use Qt.

## 7. Empfohlene nächsten Schritte

1. ~~Offene Punkte 1 und 2~~ (erledigt).
2. ~~Projektgerüst + `core`~~ (Phase 1, erledigt).
3. ~~Phase 2 – Keyboard prototype~~ (implemented and automatically verified; pending manual platform tests are listed in Section 9).
4. ~~Phase 3 – `ports`, `fsops`, `store`, core follow-ups, and unit/integration tests~~ (completed; details in Section 10).
5. ~~Phase 4 – `app` use cases and orchestration, crash recovery, FR-070 reconciliation, fault-injection tests, and `applog`~~ (implemented and verified; details in Section 11).
6. ~~Phase 5 bis Zielordner-Management~~ (erledigt, Abschnitte 12–17), danach Move-Slots, Bilderpanel und Zoom (Abschnitt 18).
7. **Aktuell:** Der Slot-View-UI-Plan (`plans/slot-view-ui.md`) ist am 2026-12-18 mit Steps 1–12 abgeschlossen; die Sichtprüfung wurde vom Nutzer für die vorgesehenen UI- und Bedienpunkte bestanden gemeldet. Unit-/Integrationstests und gezielte UI-Tests bestanden; Ruff-Check, Formatprüfung und Pyright (0 Fehler) bestanden. Die zusammengefassten pytest-Läufe im letzten Durchgang lieferten keinen Exit-Code und werden nicht als Einzel-Gesamtlauf bestätigt. Offen bleibt die manuelle Cmd-Prüfung auf macOS, da kein Mac verfügbar war.

## 8. Einstieg in der neuen Sitzung

Vorschlag für die erste Nachricht:

> Lies `.deutschlandgpt/handoff.md`, `docs/technical-design.md` und `docs/adr/0001-technology-choice.md` und mach mit den offenen Punkten in Abschnitt 6 weiter.

Hinweis: Diese Datei und `.deutschlandgpt/` müssen committet und gepusht werden, damit sie auf dem anderen Rechner verfügbar sind.

## 9. Phase 2 results

Implemented the manual keyboard prototype and the outstanding Phase 1 test review items. No new dependencies were added, and `docs/requirements.md`, `docs/technical-design.md`, and `docs/adr/` were not changed.

### Decisions and implementation

- Added immutable Windows, Linux, and macOS native-code lookup tables for exactly the allowed W3C slot positions. The Linux table uses Chromium's XKB values (evdev + 8); the Windows values are PC/AT Set 1; the macOS values are `kVK_*` hardware codes.
- Source: Chromium `ui/events/keycodes/dom/dom_code_data.inc` (official mirror: `https://github.com/chromium/chromium/blob/main/ui/events/keycodes/dom/dom_code_data.inc`). Its reference notes identify the platform-specific source data. The macOS ISO Backquote/IntlBackslash swap is documented, not normalized.
- Added pure label learning: single printable characters are upper-cased unless upper-casing expands to multiple characters; invalid/dead-key text, modifiers, and disallowed positions retain prior labels. Labels are in-memory only in the probe.
- Added a Qt event-data adapter and an FR-084 guard that disables main-window shortcuts while a dialog is visible or a text editor has focus. Slot auto-repeat and Shift/Ctrl/Alt/Meta/GroupSwitch are blocked; KeypadModifier is not treated as a modifier.
- Added `uv run python -m vuechoixgarde.ui.keyboard_probe` and the English manual checklist at `docs/keyboard-test-checklist.md`.

### Verification

- `uv sync --locked`: passed; no dependency changes.
- `uv run ruff format --check`: passed (43 files formatted).
- `uv run ruff check`: passed.
- `uv run pyright`: passed (0 errors, warnings, or informations).
- `uv run pytest`: passed (182 tests).
- Probe startup: `uv run python -m vuechoixgarde.ui.keyboard_probe` stayed running with no stdout/stderr until stopped; interactive hardware/layout testing remains pending.

### Open validation and next actions

- Manually test actual Qt native event values with the probe on Linux X11 and Wayland, then Windows and macOS, following `docs/keyboard-test-checklist.md`. The automated Qt tests use synthetic Linux native scan code 25; they do not establish physical-device values on other systems.
- On Linux, test QWERTY, QWERTZ, and AZERTY; check the `IntlBackslash` ISO key, AltGr, dead accents, and held-key repeat. Record each result in the checklist.
- Phase 3 addressed the `validate_slot_profile` collision-index and FR-034 destination-name gaps. The remaining Phase 1 follow-up is an FR-025 boundary-reached signal/cue in `app`.
- Phase 3 is complete; its results and the Phase 4 handoff are in Section 10. Manual keyboard validation remains relevant before the main-window UI work.

### Review Phase 2 (Ergebnis)

Checks re-run in review: `uv sync --locked`, `ruff format --check`, `ruff check`, `pyright` (0 errors), `pytest` (182 tests) – all passed. Native tables spot-checked (Linux evdev+8 incl. Backquote 49, Backslash 51, IntlBackslash 94, punctuation 47/48/59/60/61; macOS `kVK_*` digits/punctuation/ISO_Section 0x0A; Windows Set 1 incl. 0x29/0x2B/0x56) – consistent. No blocking findings. Follow-ups:

- [ ] Dead keys: after `´` + `e`, the composed `é` arrives on the `KeyE` event and is learned as the label of `KeyE` (`É`). Self-corrects on the next plain press; accept and mention in help (FR-086), or revisit with the manual test results.
- [ ] FR-084 guard (`main_window_key_filter_enabled`) only checks visible top-level `QDialog`s and text widgets; when building the main window also respect `QApplication.activeModalWidget()` and `activePopupWidget()` (menus, combo popups).
- [x] Added a Windows raw-key test: scan code `0x11` maps to `KeyW` while `native_virtual_key` is ignored (Phase 3).
- AltGr: Qt xcb maps AltGr to `GroupSwitchModifier` (qtbase `qxcbkeyboard.cpp`), Windows reports Ctrl+Alt by default – both are blocked. Wayland still needs the manual check.
- `ui` imports `core` directly in the probe; acceptable. In the main window, label learning and persistence (FR-060) should go through `app` and the settings store.
- `docs/keyboard-test-checklist.md` results are still empty; Phase 3 does not depend on them, the main-window UI phase does.

## 10. Phase 3 results

Phase 3 (ports, filesystem operations, and persistence) is implemented. No new dependencies were added, no commit was created, and `docs/requirements.md`, `docs/technical-design.md`, and `docs/adr/` were not changed.

### Implementation

- Extended `core.slots.validate_slot_profile` to return immutable `ProfileIssue` values with all conflicting slot indexes and the exact `FolderNameError` for each invalid configured destination name.
- Added UUID4-hex reserved temp-name generation/recognition and the pure `default_language(locale_name)` resolver. Added the Windows raw-key regression test (`scan code 0x11` -> `KeyW`, virtual key ignored).
- Added typed `ports` Protocols, immutable transfer values, and translatable `StrEnum`-reason exceptions for filesystem, lock, settings, and state failures.
- Added `fsops` source validation, exact-spelling/NFC folder identity, one-pass top-level scan, hidden/symlink/junction filtering, containment checks, destination resolution/creation/listing, streamed fingerprints, exclusive verified temp-copy, no-overwrite finalize, verified/confirmed deletion, reserved-temp cleanup, Windows extended paths, a `filelock`-based folder lock, and an aware UTC system clock.
- Added `store` app-data path preparation, strict atomic `settings.json`, SQLite WAL/schema version 1 and 0-to-1 migration, profile/slot/copy/journal repositories, and explicit no-overwrite damaged-file quarantine.
- Integration source guards snapshot file names, file SHA-256, symlink targets/content where local to `tmp_path`, and directory names after setup; only approved destination subfolders are excluded from the source snapshot.

### Decisions and verified platform details

- On case-sensitive filesystems, more than one real immediate subfolder with the same `comparison_key` yields `FAULTY(AMBIGUOUS)`. A matching file/link is reported as its own fault; no destination is selected when entries conflict.
- Journal metadata is split into `operations` and child rows in `operation_files(operation_id, index, temp_name, final_name, expected_size, expected_sha256)`. `operations` stores the operation ID, profile/destination, state (`started`, `done`, `rolled_back`, `recovered`), and UTC timestamps. There is no `modified` column in `copies`.
- The hardlink fallback is attempted only for `EPERM`, `EOPNOTSUPP`/`ENOTSUP`, `EMLINK`, and `EXDEV`. Other hardlink errors do not try a different primitive. A fallback that is unavailable/unsupported raises `FINALIZE_UNSUPPORTED`; no POSIX overwrite-capable rename is used. `FileExistsError` is a conflict and deliberately leaves the temp file intact for the caller to clean up.
- Constants were checked against official sources: Linux UAPI `include/uapi/linux/fcntl.h` (`AT_FDCWD=-100`, no-replace flag value `0x0001`, exposed there as `AT_RENAME_NOREPLACE`) and Linux `rename(2)` man-pages (`RENAME_NOREPLACE` semantics); Apple XNU `bsd/sys/stdio.h` defines `RENAME_EXCL=0x00000004`. References: `https://github.com/torvalds/linux/blob/master/include/uapi/linux/fcntl.h`, `https://man7.org/linux/man-pages/man2/rename.2.html`, and `https://github.com/apple-oss-distributions/xnu/blob/main/bsd/sys/stdio.h`.
- Ruff's nested `ruff.toml` files were confirmed active: `ruff check --show-settings` reports the `PySide6` ban separately for `fsops`, `ports`, and `store`.

### Verification

- `uv sync --locked`: passed; 30 packages resolved, 26 checked; no dependency changes.
- `uv run ruff format --check`: passed (66 files already formatted).
- `uv run ruff check`: passed.
- `uv run pyright`: passed (0 errors, warnings, or informations).
- `uv run pytest`: passed (260 collected; 259 passed, 1 skipped). The skipped test is the Windows-only extended-length-path test, skipped on Linux.
- `ruff check --show-settings` confirmed `PySide6` bans apply in all three adapter packages (`fsops`, `ports`, `store`).

### Open points and next step

- No unresolved Phase 3 design questions remain. Runtime validation of Windows extended paths, Windows/macOS no-replace behavior, macOS hidden flags, and cross-platform keyboard events still requires those platforms; the Windows long-path test was skipped on this Linux run.
- FR-025's `boundary_reached` signal is implemented in the Phase 4 folder-session read model. Phase 2 follow-ups for dead-key label learning and respecting `QApplication.activeModalWidget()`/`activePopupWidget()` remain for help/main-window UI work; manual keyboard checklist results are still pending.
- Next: Phase 5 – imaging, bootstrap, and the PySide6 UI. FR-071 remains deferred; UI/Qt, workers, imaging, i18n, sound, and profile/template administration were outside Phase 4 scope.

## 11. Phase 4 results

Phase 4 (`app` orchestration and `applog`) is implemented and verified. The FR-070 automatic metadata shortcut was unblocked by the approved `FileMetadata`/`FileSystemPort.file_metadata` addition. No new dependencies were added, no commit was created, and `docs/requirements.md`, `docs/technical-design.md`, and `docs/adr/` were not changed.

### Implementation

- Added immutable `FileMetadata(size, mtime_ns)` and a `LocalFileSystem.file_metadata` operation using `lstat`, containment checks, and link/non-regular-file rejection without opening file contents.
- Added synchronous Qt-free `app` use cases: nonblocking operation gate; startup load plus explicit damaged-data accept/decline; folder lock/session lifecycle; navigation boundary signal, sorting, refresh, slot read models, destination naming, and persistent eligible key labels.
- Added fresh toggle preflight and execution with ABSENT/VERIFIED/MODIFIED/FOREIGN classification, full hashes before toggle decisions, no-overwrite finalization, journal-before-copy, atomic register completion, confirmation before deleting modified managed copies, conflict preservation, shared-sidecar retention, and exception-only rollback.
- Added profile-scoped journal recovery before folder-open reconciliation; recovery touches only journal-listed temps/finals and leaves modified or ambiguous files pending. Reconciliation removes stale register rows, skips automatic hashing only for matching size/mtime, always hashes in manual mode, and never changes image files.
- Added clock-injected UTF-8 JSONL logging with bounded rotation, reference-counted close, privacy-safe app events, and failures contained from the application. Added protocol fakes and fault-injection/crash coverage under `tests/fakes/`.

### Verification

- `uv sync --locked`: passed; dependencies unchanged.
- `uv run ruff format --check`: passed (83 files already formatted).
- `uv run ruff check`: passed.
- `uv run pyright`: passed (0 errors, warnings, or informations).
- `uv run pytest`: passed (285 collected; 284 passed, 1 skipped). The skipped case is the Windows-only extended-length-path test on Linux.
- Nested Ruff settings for `app` and `applog` were inspected: TID251 is active and preserves the parent network bans. Temporary forbidden-import probes were rejected for `app -> store` and `applog -> core` as expected, then removed.

### Remaining work

- Runtime validation of Windows/macOS path/finalization behavior and manual cross-platform keyboard events remains platform-dependent.
- Phase 5 starts with imaging/bootstrap/UI; do not fold the excluded Phase 4 UI, worker, imaging, i18n, sound, or profile/template work into the completed app layer.

## 12. Phase 5 results

Phase 5 imaging, worker infrastructure, bootstrap, and a minimal functional main window are implemented. No dependency was added, no commit was created, and `docs/requirements.md`, `docs/technical-design.md`, and `docs/adr/` were not changed.

### Implementation and decisions

- Fixed Phase 4 review items: slot modified-state matching now keys by `(destination_folder, destination_name)`; recovery-pending is preserved in `SessionSnapshot` and shown as checking; `_safe_log` no longer accepts the unused event name; sort state is committed only after settings save succeeds. When the register is unavailable, a folder can still open with an ephemeral read-only profile; persisted damaged SQLite bytes are left untouched. A separate SQLite-only acceptance path is tested.
- Added `ports/imaging.py`, typed decode failures, Pillow decoding for the first frame/page, EXIF transpose, JPEG draft, bounded LANCZOS downscale without upscaling, RGB/RGBA buffers, decompression-bomb handling, and optional `pi-heif` registration. Image decoding is read-only and does not log image data or metadata.
- Added a Qt-free bounded LRU-style decoded buffer cache with entry/byte limits and generation checks. Added one serialized file-operation pool and a two-thread decode pool; session methods are only invoked from the file worker and results are delivered to the UI through queued Qt signals.
- Added `bootstrap.py` composition of the existing stores, filesystem, lock, clock and JSONL logger; damaged-data accept/view-only choice; startup/shutdown events; and `__main__.py` application startup/error handling.
- Added an English keyed UI text source (migration point for Phase 6), a high-contrast dark stylesheet, main image/navigation/status/slot views, keyboard routing through the existing physical-key adapter, asynchronous folder/toggle/reconcile flows, live folder-name validation, modified-copy confirmation defaulting to Cancel, decode/error display, and orderly close. Settings and Help remain disabled placeholders as scoped.
- Test images are generated at test time. No bundled HEIC sample was added because the repository has no approved/licensed redistributable fixture; the HEIC-unavailable error path is covered with a typed test.

### Verification

- `uv sync --locked`: passed; no dependency changes.
- `uv run ruff format --check`: passed (97 files already formatted).
- `uv run ruff check`: passed.
- `uv run pyright`: passed (0 errors, warnings, or informations).
- `uv run pytest`: passed (303 collected; 302 passed, 1 skipped). The skipped case is the Windows-only extended-length-path test on Linux.
- Imaging Ruff settings show the `PySide6` ban is active. Temporary probes confirmed `imaging -> PySide6` and `app -> ui` are rejected; both probes were removed.
- Offscreen entry-point smoke run completed with exit code 0. The rendered main-window capture showed the image centered and contained, the profile/top controls, filename/progress, and all four default slot tiles; no application exception was reported. Qt's offscreen plugin emitted only `propagateSizeHints()` notices.
- Synthetic Linux performance smoke: a generated 19,691,695-byte 6000×4000 JPEG decoded to 1620×1080 in 0.357 s; scanning 10,001 supported files completed in 0.084 s. These are local smoke measurements, not CI thresholds or cross-platform guarantees.

### Remaining work / Phase 6

- Manual physical-key validation remains open on Linux X11 and Wayland, Windows, and macOS; the automated Qt tests do not replace those hardware/layout checks.
- Validate real HEIC/HEIF images and bundled licensing/wheel support on release platforms. Only the unavailable-plugin path is automated so far.
- Settings and profile editing, DE/EN/FR catalogs, Help/F1, sound, final visual/contrast review, packaging/CI and additional profile workflows remain Phase 6 scope.

## 13. Phase 6 settings and profiles results

- Implemented settings/profile workflows, persisted profile listing/deletion and transactional reassignment, General/Slots/Profiles settings UI, async slot-status warnings, bounded screen-based image decode sizing, localization and dark-theme styling. The settings slot-color sample now uses an explicit inline background style so the stylesheet palette cannot hide the configured color; a rendered-pixel regression test covers this behavior.
- Phase 6 automated verification: `uv run ruff check` passed; `uv run ruff format --check` passed (107 files); `uv run pyright` passed (0 errors, warnings or informations); `uv run pytest -q` passed (324 passed, 1 skipped; Windows-only extended-length path test skipped on Linux).
- Removed `.phase6-smoke` generated previews and test data after verification. The remaining tracked/untracked Phase 6 implementation files are intentionally left in the working tree; no commit was created.
- Slot stripe color is user data and is applied inline in `ui/main_window.py`; the QSS rule is only the default. Runtime/cross-platform manual checks remain as documented above.

## 14. Phase 7 results (in progress)

Implemented so far:

- Fixed the slot-editor color swatch update to use one stylesheet helper; key capture emits a completion signal and Escape cancels capture; target editors are retained in a stack; profile actions now leave Settings open and show completion/failure feedback; deleting the active profile is disabled.
- Added language and sound controls, JSON catalogs loaded through `importlib.resources`, lookup fallback to English, Qt's optional `qtbase_<lang>` translator, and main-window text refresh after saving. Terminology decisions: German uses “Slot” and “Zielordner”; French uses “emplacement” in the new settings/help labels and “destination” for destination folder.
- Added a modal contextual Help dialog reachable from the Help button and F1, Ctrl+O folder opening, a QSoundEffect toggle-on cue, accessibility focus styling, and Accessible Names for the image preview, progress bar and slot state labels.
- Added a 100 ms generated mono WAV cue. It is produced from a sine-wave formula by `tools/generate_added_sound.py`; it contains no third-party material and is dedicated under CC0 1.0 (notice in `resources/sounds/README.txt`). uv_build wheel inspection confirmed the catalogs, QSS and WAV are included.

Verification so far: `uv sync --locked`, Ruff format/check, Pyright, and pytest passed (330 passed, 1 skipped; Windows-only path test skipped on Linux). Catalog key/placeholder parity and literal `text()` references have automated checks. uv_build wheel inspection confirmed catalogs and sound resources are included. The combined settings/profile save has a Qt-free failure test for the explicit partial-save outcome.

Still open before Phase 7 can be considered complete: translation quality review; comprehensive retranslation of existing widgets/dialogs; remaining sound/accessibility test gaps; offscreen visual review in DE/EN/FR; hand-validate keyboard layouts and real HEIC. Phase 8 has the QtNetwork follow-up status recorded in Section 15; package-scan approval and cross-platform release CI remain pending.

## 15. Phase 8 QtNetwork packaging follow-up

The user selected the plan in `.deutschlandgpt/plans/phase-8-qtnetwork-multimedia-dependency.md`: retain sound and allow QtNetwork only as a QtMultimedia dependency. NFR-005 remains unchanged. Added the hidden import, removed the PyInstaller binding exclusion, added the QtNetwork-dependent bundle allow rule, TLS/network/x265 checks, an AST network-import test, and an explicit `SoundPlayer` instantiation in the packaged smoke test. Added ADR 0002 and updated the packaging docs/notices generator.

Linux verification (Python 3.13, PyInstaller 6.22.3, x86_64): `uv sync --locked --group build` passed; PyInstaller build completed with exit 0; packaged `--smoke-test` passed with exit 0. Ruff format check (134 files), Ruff check, Pyright (0 diagnostics), and full pytest passed (353 passed, 1 skipped; Windows extended-path test skipped). The bundle scan now identifies only QtQml/QtQuick native libraries as remaining failures; it no longer mistakes `x265_version`/FFmpeg codec-name text for an x265 encoder. No post-fix build has been repeated; the recorded build is the build completed after the QtNetwork spec change.

Measured sound-enabled bundle: 239M on disk / 248,502,211 bytes across 426 files (about 237 MiB). `libQt6Network.so.6`: 2,153,672 bytes; `libQt6Multimedia.so.6`: 2,048,080 bytes; QtQml native libraries: 8,354,896 bytes; QtQuick: 8,393,168 bytes; FFmpeg multimedia plugin: 855,376 bytes; the five bundled FFmpeg codec libraries total 20.3 MB. No `libssl`, `libcrypto`, or Qt TLS plugin path was found; Qt FFmpeg `ssl`/`crypto` stub libraries are present.

**Decision required:** the Multimedia FFmpeg plugin links to QtQml, QtQuick and QtNetwork. A probe copy with QtQml/QtQuick and the FFmpeg `ssl`/`crypto` stubs removed reported no QtMultimedia backend, so filtering those native files would leave the application without its bundled sound backend. The binding modules for QML/Quick remain excluded, but their native libraries are in the current bundle. Confirm whether these additional runtime dependencies (about 16 MiB for QML/Quick, plus small FFmpeg stubs) may be allowed alongside QtNetwork, or whether the sound implementation should change. Until resolved, the bundle checker intentionally fails and Phase 8 packaging is not accepted.

Windows/macOS builds and CI release workflows remain unrun locally; real hardware keyboard/HEIC checks and the outstanding Phase 7 UI review items remain open. No commit, tag or push was created.

## 16. Pfeiltasten-Navigation bei fokussierten Bedienelementen

- Ursache: Links/Rechts wurden nur im `MainWindow.keyPressEvent()` für direkt dort eintreffende Tastendrücke behandelt. Mit Fokus auf einem Button verarbeitet Qt die Tasten vorher für die Fokusnavigation. Der bisherige Hauptfenster-Test sendete seine Tasten direkt an das Fenster und hatte diesen Fall nicht abgedeckt.
- Fix: `MainWindow` installiert einen Anwendungs-Eventfilter, der unveränderte Links/Rechts-Tastendrücke nur für Widgets des eigenen Fensters vor Qt abfängt und über die bestehende asynchrone Bildnavigation leitet. Die vorhandene Schutzlogik für Dialoge, Popups und Texteingaben bleibt aktiv.
- Regressionstests prüfen Navigation und erhaltenen Button-Fokus sowie keine Hauptfenster-Navigation bei Pfeiltasten in einem Dialog-Textfeld.
- Verifikation: gezielte UI-Regressionstests 2/2 bestanden; Ruff format check (135 Dateien) und Ruff check bestanden; Pyright ohne Diagnosen; `pytest` 354 bestanden, 1 übersprungen (Windows-spezifischer Extended-Path-Test auf Linux). `git diff --check` bestanden.
- Manuelle Prüfung mit realer Tastatur und plattformübergreifende Tastaturvalidierung bleiben wie zuvor offen. Kein Commit erstellt.

## 17. Zielordner umbenennen und löschen (FR-100–FR-104)

Implementierung gemäß `.deutschlandgpt/plans/zielordner-umbenennen-loeschen.md` abgeschlossen. `docs/requirements.md` blieb unverändert. Die Profil-Speicherung erfasst Rename-Werte im UI-Thread, führt Zielordner-Renames mit SQLite-Journal und Recovery aus und aktualisiert Slots/Register atomar. Zielordner-Löschen klassifiziert verwaltete gegenüber fremden Einträgen, schützt fremde/geänderte/versteckte Dateien und verwendet einen bestätigten Check-Token gegen Änderungen zwischen Prüfung und Ausführung. Dazu kamen Delete-/Rename-Events, DE/EN/FR-Texte, UI-Bestätigungen, Dokumentation und Regressionstests.

### Verifikation

- `uv sync --locked`: bestanden.
- `uv run ruff format --check`: bestanden (141 Dateien formatiert); `uv run ruff check`: bestanden.
- `uv run pyright`: bestanden (0 Fehler/Warnungen/Informationen).
- `QT_QPA_PLATFORM=offscreen uv run pytest -q`: bestanden (382 passed, 1 skipped). Der Skip ist der Windows-spezifische Extended-Path-Test unter Linux.
- `git diff --check`: bestanden.
- AK 21: `test_saved_slot_rename_moves_folder_and_copy_register`; AK 22: `test_interrupted_physical_rename_is_recovered_before_session_use` und `test_journaled_rename_without_physical_move_is_rolled_back_on_open`; AK 23: `test_folder_delete_confirmation_defaults_to_cancel_and_shows_foreign_names` (inkl. Escape) sowie Submission-Test in `test_settings_dialog.py`; AK 24: `test_foreign_entries_are_preserved_when_destination_is_detached`.
- Manuelle Plattformprüfungen bleiben offen: Windows-Rename bei im Explorer geöffnetem Ordner sowie macOS/APFS-Rename nur mit geänderter Groß-/Kleinschreibung. Sie sind in `docs/manual-test-plan.md` notiert. Kein Commit erstellt.

## 18. Stand seit Abschnitt 17 (im Code und in der SRS v0.8 vorhanden; per Code- und SRS-Lesen verifiziert, Tests nicht neu ausgeführt)

- **Move-Modus und Undo** (SRS Abschnitt 5.11, FR-120–FR-127, ADR 0003 `docs/adr/0003-move-mode-as-limited-exception.md`, Plan `.deutschlandgpt/plans/verschieben-trash.md`): Slots haben den Modus Copy oder Move; fünfter Standard-Slot `R` / `trash` (Move, hellrot). Verschobene Dateien stehen **nicht** im Kopierregister und werden von der App nie gelöscht (FR-125); der Undo-Stapel (`Strg+Z`) lebt nur im Speicher der Sitzung (`SessionService._undo_stack`) und unterstützt `MOVE`, `COPY_REMOVED` und `MOVE_RETURNED`; normale Moves werden über `FileSystemPort.undo_move_file_group(source_root, destination_folder, move_names, copy_names, fingerprints)` wiederhergestellt. Verschobene Dateien gelten beim Löschen eines Zielordners als fremde Einträge.
- **Bilderpanel** (Abschnitt 5.12, FR-130–FR-134, `ui/image_list.py`, Plan `navigation-liste-zoom.md`): Dock rechts mit allen Dateinamen, Sprung per Klick, `F2` zum Ein-/Ausblenden, Sterne für Auswahl in Copy-Slots (mehr als drei: drei Sterne plus Punkte).
- **Zoom** (Abschnitt 5.13, FR-140–FR-146, `ui/zoom.py`, `ui/image_view.py`): Mausrad und `+`/`-`, Faktor 1,25/0,8, Bereich 1,0 (Fit) bis 8,0, Ankerpunkt unter dem Mauszeiger; ab Faktor > 1,5 wird das Bild in voller Auflösung nachgeladen (`main_window._on_zoom_changed`, `ImageView.set_full_resolution_image`). Schnelle Navigation dekodiert übersprungene Bilder nicht (FR-026, NFR-015). Pläne `navigation-liste-zoom.md`, `pfeiltasten-navigation-fokus.md`.
- RAW-Sidecars (`.nef` u. a.) werden mit dem Bild kopiert/verschoben (FR-043, NFR-031).
- SRS-Hinweis: Die Änderungshistorie führt 0.8 vor 0.7 (wird in SRS v0.9 geradegezogen).
- Review: `.deutschlandgpt/reviews/2026-10-21-final-review.md` (nicht neu gelesen).
- Dateien: `src/vuechoixgarde/ui/main_window.py` (ca. 1405 Zeilen) und `app/service.py` (ca. 1211 Zeilen) sind groß; immer gezielt per `searchFiles`/`readFile` mit `offset`/`limit` lesen.

## 19. Besprochene Änderungen und Pläne (2026-12-18)

Arbeitsprogramm: `.deutschlandgpt/plans/plan-3744764a.md`. Pläne im Format des Skills `plan-handoff`; Ausführung mit `plan-execute` (Economy), Requirements-Plan durch die Strong-Stufe.

| Plan | Inhalt | Reihenfolge |
|---|---|---|
| `plans/zoom-fix-und-toolbar-ui.md` | Zoom-Bug, Panel-Button rechts mit Dreieck-Icon, längerer Fortschrittsbalken | unabhängig, sofort |
| `plans/slot-view-requirements.md` | SRS v0.9 (Abschnitt 5.14, FR-150–FR-158) und ADR 0004 | **ausgeführt 2026-12-18** (`docs/requirements.md` v0.9, `docs/adr/0004-slot-view-and-move-back.md`); Core/UI können starten |
| `plans/slot-view-core.md` | Ordneransicht: Port, Dateisystem, Session, Service | Steps 1–10 und alle Done-when-Kriterien am 2026-12-18 abgeschlossen; Full-Run grün (526 passed, 1 Windows-spezifischer Skip, Ruff/Format/Pyright 0) |
| `plans/pyright-cleanup.md` | 11 Pyright-Altfehler in `ui/image_list.py`, `ui/main_window.py`, `tests/ui/test_keyboard.py`, `tests/ui/test_main_window.py`, `tests/unit/test_slots.py` (Ausgangslage 2026-12-18) | **abgeschlossen 2026-12-18**; Pyright 0 Fehler, Ruff und vollständige Testsuite grün; vor `slot-view-ui.md` erledigt |
| `plans/slot-view-ui.md` | Ordneransicht: Kachel-Klick, Kontextmenü, `Strg+Slot-Taste`, Banner, Hervorhebung | Steps 1–12 am 2026-12-18 abgeschlossen; Sichtprüfung bestanden, manuelle macOS-Prüfung offen |

**Freigaben:** Bis zur ausdrücklichen Freigabe des Nutzers keine Änderung an Code und `docs/requirements.md`.

### Bug: Zoom kommt nicht zur Fit-Ansicht zurück
- Symptom: Nach Hineinzoomen über die Schwelle der vollen Auflösung lässt sich nicht mehr bis zur fensterfüllenden Ansicht herauszoomen. Die Prozentwerte des Nutzers waren nur Beispiele.
- Ursache (Codeanalyse, nicht per Lauf bestätigt): `ImageView.paintEvent`/`_clamp_offset` rechnen mit der Pixelgröße des aktuellen `QImage`, aber `_fit_scale()` stammt aus der kleinen Fit-Dekodierung (`_fit_image_size`). Nach dem Tausch auf das Volllauflösungsbild ist das Bild um deren Verhältnis zu groß. Der vorhandene Test (`tests/ui/test_keyboard.py` um Zeile 251) prüft nur `_fit_scale()`.
- Fix: logische Anzeigegröße statt Pixelgröße; Mindestzoom bleibt 1,0; Test zuerst.

### UI-Änderungen
- Panel-Button ganz rechts in der oberen Leiste, Dreieck-Icon (Spitze links = ausklappen, rechts = einklappen); bei Komplikationen festes Icon belassen und nachfragen.
- Fortschrittsbalken einzeilig deutlich länger (Ziel 50–60 %), Dateiname und „Ausgewählte Bilder“ klar getrennt; Alternative (zwei Zeilen, „k von n“ im Balken) nur auf Wunsch.

### Feature: Ordneransicht (Slot View)
- Zweck: nach dem Sortieren nur die Bilder eines Slots/Zielordners ansehen, Bilder daraus wieder entfernen.
- Öffnen/Verlassen: Linksklick auf Slot-Kachel, Rechtsklick-Kontextmenü (später erweiterbar), `Strg + Slot-Taste` (Alt/Shift verworfen: Menü-Mnemonics/AltGr bzw. Zoom-/Großschreibung; feste Kürzel `Strg+Z/O/0/,` haben Vorrang), `Esc`. Keine Erweiterung der oberen Leiste, kein Mini-Ordner-Icon.
- Kennzeichnung: Banner mit Text zwischen oberer Leiste und Bild, Rahmen in Slot-Farbe, aktive Kachel hervorgehoben, übrige Kacheln gedimmt; **kein** farbiger Gesamthintergrund.
- Inhalt: Copy-Slot = Bilder mit verifizierter verwalteter Kopie; Move-Slot = alle unterstützten Bilder im Zielordner (aus dem Dateisystem, auch nach Neustart).
- Zähler, „k von n“, Fortschrittsbalken (1/n pro Schritt) und Bilderpanel beziehen sich nur auf die Ordnerbilder; Sterne bleiben global über alle Copy-Slots.
- Entfernen: unmodifizierte Slot-Taste des aktiven Slots (kein `Entf`). Copy: Toggle-off wie bisher (FR-048/049). Move: Bild samt Sidecars zurück in den Quellordner (nur bei freiem Originalnamen, ohne Überschreiben; geteilte Sidecars bleiben; identische Sidecars im Quellordner werden im Zielordner entfernt). Danach nächstes Bild wie FR-123; leere Ansicht bleibt mit Hinweis stehen; leere Ansicht kann nicht betreten werden.
- Start/Ende: Startbild = aktuelles Hauptbild, falls enthalten, sonst erstes; Rückkehr zum vorherigen Hauptbild. Ansicht wird nicht gespeichert.
- Undo (vom Nutzer bestätigt, 2026-12-18): `Strg+Z` stellt in der Ordneransicht entfernte Bilder wieder her. Copy-Slot: erneut kopieren (nur bei verifizierter Kopie; eine veränderte Kopie ist nicht undo-bar). Move-Slot: Bild samt verschobenen Sidecars zurück in den Zielordner. Einträge liegen auf demselben Sitzungs-Undo-Stapel wie normale Moves (LIFO).
- Sidecars beim Zurückverschieben (bewusst einfacher erster Stand, vom Nutzer akzeptiert): geteilte Sidecars bleiben im Zielordner, byte-identische im Quellordner werden im Zielordner entfernt, Namenskonflikt bricht ab.
- Weitere Aktionen (Kopieren/Verschieben in andere Ordner aus der Ansicht) sind bewusst späterer Ausbau.
- Voraussetzung im Requirements-Plan: NFR-001-Ausnahme (Zurückverschieben aus der Ordneransicht), ADR 0004.

### Folgethemen / Risiken nach der Ordneransicht (bewusst nicht Teil der aktuellen Pläne)

1. **Journal für Move-Operationen der Ordneransicht** (Zurückverschieben und dessen Undo, evtl. auch bestehendes Move/Undo): Bisher nur Rollback innerhalb der Operation, kein Journal wie bei Zielordner-Umbenennen (FR-101). Bei Absturz mitten in einer Operation kann eine Dateigruppe halb verschoben bleiben. Empfehlung: direkt nach der Ordneransicht als eigenen Plan angehen (Journal-Tabelle, Recovery beim Öffnen des Ordners, Tests mit Fault-Injection).
2. **Sidecar-Versionslogik:** Bei abweichenden Sidecars soll künftig die neuere Version gewinnen (Dateizeit/Inhalt), statt bei Konflikt abzubrechen; eigenes Thema, vom Nutzer derzeit kaum genutzt.
3. Weitere Aktionen in der Ordneransicht (Kopieren/Verschieben in andere Ordner) über das erweiterbare Kontextmenü.

### Arbeitsweise-Hinweise (neu)
- `dgpt.md` im Projektwurzelordner (neu, 2026-12-18) verpflichtet jeden Agenten, diesen Handoff zu Beginn zu lesen und nach jeder Änderung an Code, Requirements oder Plänen zu aktualisieren. Die Datei `.deutschlandgpt/anweisungen.md` enthält dieselbe Grundregel in Kurzform.
- Pläne so schreiben, dass ein günstigeres Modell sie ohne eigene Entscheidungen ausführt; nur lesen, was nötig ist (große Dateien gezielt per Zeilenbereich), um das Nutzungskontingent zu schonen.
- Requirements (`docs/requirements.md`) sind die Ground Truth und sollen den Code-Stand widerspiegeln; Änderungen am Verhalten zuerst in der SRS, dann im Code.
- Offen/nicht neu verifiziert: aktuelle Testzahl nach Move/Panel/Zoom (letzter dokumentierter Lauf in Abschnitt 17: 382 passed, 1 skipped), manuelle Plattformprüfungen.

## 20. Ordneransicht-Kern – vollständig abgeschlossen (2026-12-18)

- Plan `.deutschlandgpt/plans/slot-view-core.md`: Voraussetzungen laut Nutzer erfüllt. Steps 1–10 und alle Done-when-Kriterien sind ohne inhaltliche Planänderung abgehakt. Der separate Pyright-Cleanup ist abgeschlossen; der abschließende Gesamtlauf ist grün.
- Step 2: sechs Tests zuerst rot (Modul fehlte), nach Implementierung grün (`uv run pytest tests/unit/test_slot_view.py -q`: 6 passed). Neue Dateien: `src/vuechoixgarde/core/slot_view.py`, `tests/unit/test_slot_view.py`.
- Step 3: `FileSystemPort.list_destination_images` und `LocalFileSystem.list_destination_images` ergänzt; direkte unterstützte, sichtbare Bilddateien werden unter den Quellscan-Filtern aufgelistet, unsichere/externe Links, versteckte Einträge, reservierte Temp-Namen, Nicht-Bilder und Unterordner ausgeschlossen. Fehlender Zielordner liefert `DESTINATION_FILE`. Tests zuerst angelegt. Geänderte Dateien bestehen gezielte Ruff-Check-/Format-Prüfung und `git diff --check`.
- Verifikation Step 3: `QT_QPA_PLATFORM=offscreen uv run pytest tests/integration/test_fsops.py tests/unit -q` bestanden (309 passed, 1 Windows-spezifischer Skip); gezielte Ruff-/Format-Prüfung und `uv run pyright src/vuechoixgarde/ports/filesystem.py src/vuechoixgarde/fsops/filesystem.py tests/integration/test_fsops.py` bestanden. Der vollständige Pyright-Lauf meldet 11 Altfehler in `ui/image_list.py`, `ui/main_window.py`, `tests/ui/test_keyboard.py`, `tests/ui/test_main_window.py` und `tests/unit/test_slots.py`; sie werden separat behoben und müssen vor `slot-view-ui.md` erledigt sein. Step 3 wurde wie freigegeben nur gegen geänderte Dateien typgeprüft.
- Betroffene Dateien Steps 1–3: `src/vuechoixgarde/core/slot_view.py`, `tests/unit/test_slot_view.py`, `src/vuechoixgarde/ports/filesystem.py`, `src/vuechoixgarde/fsops/filesystem.py`, `tests/integration/test_fsops.py`. Steps 4–9: `src/vuechoixgarde/app/session.py`, `src/vuechoixgarde/app/results.py`, `src/vuechoixgarde/app/service.py`, `tests/integration/test_slot_view_service.py`; Step 10: `docs/technical-design.md`, `CHANGELOG.md`; außerdem beide geänderte Pläne und dieser Handoff.
- Verifikation Step 4: Originalzeile `QT_QPA_PLATFORM=offscreen uv run pytest tests -q -k "not ui"` bestanden (401 passed, 1 skipped, 99 deselected); Pyright auf den geänderten Step-4-Dateien: 0 Fehler; Ruff-Check und Formatprüfung bestanden. Ruff-I001 wurde ausschließlich mit dem freigegebenen `uv run ruff check --fix src/vuechoixgarde/app/results.py` behoben. Die Integrationstestdatei wurde per normalem mv umbenannt; kein `--import-mode=importlib` verwendet.
- Step 5: `enter_slot_view`/`leave_slot_view` ergänzt; Copy-Ansicht zeigt nur verifizierte, vorhandene Bilder des Slots, Move-Ansicht liest die Zielbilder ohne Registereinträge. Gate-/Fehlerfälle, Wechsel A→B, Rückkehr zur Hauptnavigation, Auswahlregel und neue Sitzung nach Neustart getestet. Ergebnis: 7 passed; gezieltes Pyright 0 Fehler; Ruff und Formatprüfung bestanden. Progress log in `slot-view-core.md` aktualisiert.
- Step 6: Slot-Zustand, Zähler und Sternchen verwenden die aktive Liste; der aktive Move-Slot wird als `SELECTED` ausgegeben. Integrationstests: 146 passed, 1 Windows-spezifischer Skip; Ruff/Format und Pyright auf geänderten Dateien bestanden.
- Step 7: Erfolgreiches Toggle-off im aktiven Copy-Slot aktualisiert `view_navigation` über den aktuellen Ordnerinhalt (nächstes Bild, vorheriges am Listenende, leer: `current=None`). Andere Slots werden ohne Dateizugriff mit `CONFLICT`/`slot_view_other_slot` abgewiesen; geänderte Kopien benötigen weiter Bestätigung. 48 Tests bestanden; Ruff/Format und scoped Pyright bestanden.
- Step 8: `remove_from_move_slot` gibt Move-Dateien mit `plan_move_back` zurück, prüft Quell-/Zielkonflikte und Fingerprints, aktualisiert Quell- und Move-Ansicht und protokolliert mit vorhandenem `LogEvent.COPY`/`operation_kind=MOVE_RETURNED`. `MOVE_RETURNED`-Undo stellt Bild und Sidecars wieder her; normaler Move-Undo bleibt darunter erreichbar. 63 passed, 1 Windows-spezifischer Skip; Ruff/Format und scoped Pyright bestanden.
- Step 9: Undo-Stapel auf `MOVE`, `COPY_REMOVED` und `MOVE_RETURNED` verallgemeinert. Copy-Undo wird nur für unveränderte, anhand der Kopierregister-Fingerprints reproduzierbare Dateien angelegt; bestätigtes Löschen modifizierter Kopien bleibt ohne Undo-Eintrag. `refresh()` aktualisiert die aktive Slot-Liste; Ordnerwechsel verwirft Ansicht und Undo-Stapel. Verifikation: 426 passed, 1 Windows-spezifischer Skip, 100 deselected; Ruff/Format und scoped Pyright bestanden.
- Step 10 (Erstlauf): `docs/technical-design.md` und `CHANGELOG.md` dokumentiert. `QT_QPA_PLATFORM=offscreen uv run pytest -q`: 526 passed, 1 Windows-spezifischer Skip; Ruff-Check und Formatprüfung bestanden. Das damals unveränderte Pyright meldete 11 bekannte Altfehler; die separate Bereinigung wurde anschließend ausgeführt.
- Pyright-Cleanup (2026-12-18): `.deutschlandgpt/plans/pyright-cleanup.md` vollständig ausgeführt. Geändert wurden nur `src/vuechoixgarde/ui/image_list.py`, `src/vuechoixgarde/ui/main_window.py`, `tests/ui/test_keyboard.py`, `tests/ui/test_main_window.py` und `tests/unit/test_slots.py`; weder Pyright-Konfiguration noch Ignore-Kommentare wurden ergänzt oder abgeschwächt. Vollständige Verifikation: `uv run pyright` — 0 Fehler; `uv run ruff check src tests` und `uv run ruff format --check` — grün; `QT_QPA_PLATFORM=offscreen uv run pytest -q` — 526 passed, 1 Windows-spezifischer Skip.
- Abschlussverifikation nach Pyright-Cleanup: `QT_QPA_PLATFORM=offscreen uv run pytest -q` — 526 passed, 1 Windows-spezifischer Skip; `uv run ruff check src tests`, `uv run ruff format --check` und `uv run pyright` — bestanden (0 Pyright-Fehler); `git diff --check` — bestanden. Es waren keine Änderungen am Planumfang oder an den Testkommandos erforderlich.
- Status/Risiko: Core-Plan vollständig abgeschlossen. Der UI-Plan referenziert `tests/ui/test_slot_view_ui.py`; die Datei existiert noch nicht.
- Nächster Schritt: den UI-Plan aus Abschnitt 19 aufnehmen, sobald dessen Voraussetzungen erfüllt sind.


## 21. Zoom-Fix und Toolbar (2026-12-18)

- `.deutschlandgpt/plans/zoom-fix-und-toolbar-ui.md`: Schritte 1–7 sind abgehakt. Goal, Steps und Done-when wurden nicht verändert; alle vier Done-when-Kriterien sind erfüllt.
- Finalverifikation nach Pyright-Cleanup: `QT_QPA_PLATFORM=offscreen uv run pytest -q` — 526 passed, 1 Windows-spezifischer Skip; `uv run ruff check src tests` und `uv run ruff format --check` bestanden; `uv run pyright` — 0 errors, 0 warnings, 0 informations.
- Geändert: `src/vuechoixgarde/ui/image_view.py`, neue `src/vuechoixgarde/ui/icons.py`, `src/vuechoixgarde/ui/main_window.py`, die drei Sprachkataloge, UI-Tests, `CHANGELOG.md`, `docs/user-guide.md`, `docs/manual-test-plan.md` und der Zoom/Toolbar-Plan.
- Nächster Schritt: die geplante Folgearbeit gemäß Abschnitt 19 fortsetzen; manuelle Plattformprüfungen bleiben projektweit offen.

## 22. Slot-View-UI-Plan – Ausführung begonnen (2026-12-18)

- Vorab-Check: `zoom-fix-und-toolbar-ui.md`, `slot-view-core.md` und `pyright-cleanup.md` haben alle Schritte und Done-when-Kriterien abgehakt; auch `slot-view-requirements.md` ist vollständig abgeschlossen. Erneute Gesamtprüfung: pytest 526 passed/1 Windows-spezifischer Skip, Ruff check/format bestanden, Pyright 0 Diagnosen.
- `.deutschlandgpt/plans/slot-view-ui.md`: Schritt 1 abgeschlossen. Slot-Kacheln sind derzeit generische `QFrame`s; asynchrone Dateioperationen laufen über `_run_file`/`workers.file_operations.submit`; `Ctrl+Z` hat Vorrang vor Slotaktionen; die vier aktiven Bildpfade sind in `main_window.py` an den ermittelten Stellen; die erwarteten Service-API-Namen stimmen.
- Beim Vorbereiten von Schritt 2 wurde eine Abweichung festgestellt: `_request_neighborhood` ordnet Bilder noch über `snapshot.scan.images`; Move-Slot-Bilder können dort fehlen und werden vor der Pfadbildung als fehlend behandelt. Das ist durch die reine Pfadänderung in Schritt 2 nicht abgedeckt.
- Nutzer hat die Erweiterung freigegeben; Schritt 2 im Plan und dessen Progress log vermerken die Abweichung. Umfang: `_request_neighborhood` nutzt `snapshot.active_images`; Nachbar- und aktuelle Pfade nutzen `snapshot.image_root`; Volllauflösung nutzt `snapshot.current_path`. `source_images` in `_apply_view` bleibt für Schritt 6 unverändert.
- Tests zuerst: drei Slot-View-Regressionstests schlugen wie erwartet fehl (Move-Bild nicht geladen, Copy-Kopie nicht aus Zielordner, Full-Resolution-Pfad zeigte auf Quelle); der Hauptansicht-Quellpfadtest bestand. Ein anfänglicher Test-Cleanup-Fehler wurde behoben; der erneute rote Lauf hatte keine Teardown-Fehler.
- Produktcode-Step 2 wurde anschließend innerhalb des freigegebenen Umfangs geändert: Nachbarschaftssuche verwendet `active_images`; Nachbar-/Aktivbildpfade verwenden `image_root`; Decode-Completion und Volllauflösung verwenden `current_path`. `_apply_view`/`source_images` blieb unangetastet.
- Schritt 2 abgeschlossen: `QT_QPA_PLATFORM=offscreen uv run pytest tests/ui -q` — 97 passed; gezieltes Ruff check/format, Pyright und `git diff --check` bestanden.
- Nutzer hat die Verschiebung der Banner-Sichtbarkeitsassertion aus Schritt 3(a) nach Schritt 7 freigegeben; beide Planttexte und das Progress log wurden angepasst. Weitere Assertions: `progress_text` „1 von 2“ bleibt in Schritt 3, weil `SessionSnapshot.image_index`/`image_count` bereits aus `active_navigation` stammen und `_apply_view` diese Werte nutzt. `selected_label` und Bilderpanel werden in Schritt 3 nicht geprüft; dafür ist Schritt 5/6 vorgesehen. Keine weitere Sequenzabweichung festgestellt.
- Schritt 3 abgeschlossen: `tests/ui/test_slot_view_ui.py` enthält Tests für Slot-Klick/Verlassen, Ein-Aktions-Kontextmenü, Fehler bei fehlendem/leeren Ziel und direkten Wechsel. Ein vollständiger roter Lauf ergab 6 erwartete Fehlschläge (fehlende UI-Interaktionen/Fehlerrückmeldung), ohne Setup- oder Teardown-Fehler; Cleanup und Statusassertion sind bereinigt. Ruff check/format und Pyright bestehen. Ein Folgelauf nach Wiederherstellung des `text`-Imports endete mit `FFFFF` und ohne Exit-Code/Abschlussausgabe; nicht wiederholt gemäß Systemhinweis. Produktionscode in Schritt 3 unverändert.
- Schritt 4 Implementierung: `SlotTile`, MainWindow-Handler über den Datei-Worker, Fehlerabbildung, Tooltips und 7 neue Schlüssel in de/en/fr. Lint, Format, Pyright und `git diff --check` sind grün.
- Der Plan-Test `QT_QPA_PLATFORM=offscreen uv run pytest tests/ui/test_slot_view_ui.py tests/unit/test_i18n_catalogs.py tests/unit/test_ui_texts_style.py -q` ergab 12 passed, 1 failed: der Kontextmenütest. Ein Qt-Offscreen-Probe bestätigt, dass `QTest.mouseClick(..., RightButton)` kein `QContextMenuEvent` auslöst.
- Nutzer hat die Testharness-Abweichung freigegeben: `tests/ui/test_slot_view_ui.py` wurde in Step 4 `Files` aufgenommen; Step-4-Text und Progress log nennen explizites `QContextMenuEvent`, monkeypatch von `QMenu.exec`, genau eine Aktion, Katalogtext und Open/Leave-Effekt. Produktcode/`SlotTile` wurden dafür nicht geändert.
- Testhelper sendet `QContextMenuEvent(QContextMenuEvent.Reason.Mouse, pos, tile.mapToGlobal(pos))` per `QApplication.sendEvent`. Die `QMenu`-Unterklassenvariante ließ den echten modalen Aufruf passieren und der Prozess endete ohne Ergebnis; sie wurde im Test durch eine nicht-modale Fake-Klasse mit `addAction`/`exec` und echten `QAction`s ersetzt. Das Test-double erfasst die Aktion, triggert sie und gibt sie zurück; der deutsche Öffnen-Text wird wörtlich geprüft. Produktcode bleibt unverändert. Der isolierte Kontextmenütest besteht (1 passed). Ruff check/format und Pyright sind grün.
- Schritt 4 abgeschlossen: Äquivalente geteilte Verifikation — `pytest tests/ui/test_slot_view_ui.py -q`: 6 passed; i18n/catalog/style tests: 7 passed. Der kombinierte Hintergrundlauf endete ohne Exit-Code; nach dessen Systemhinweis nicht wiederholt.
- Schritt 5 abgeschlossen (Tests zuerst; Produktcode unverändert): `tests/ui/test_slot_view_ui.py` prüft Fortschrittsmaximum/-wert und Navigation, `selected_label`, aktive Panelnamen plus `SlotColorsRole` für die Zweitkopie sowie die Rückkehr zur Hauptliste/Vorher-Datei. `QT_QPA_PLATFORM=offscreen uv run pytest tests/ui/test_slot_view_ui.py -q` -> 7 passed, 2 erwartete Fehlschläge und 1 Qt-Eventloop-Teardownfehler. `selected_label` bleibt beim Slotwechsel bei 0; das Panel enthält noch drei statt zwei Bilder. Zusätzlich schlug der Statuscallback fehl, weil er Slot-Metadaten für zwei aktive Bilder an das noch drei Quellbilder enthaltende Panel übergab (`slot info must contain one entry per image`). Das ist im Scope von Step 6; Ruff check, Format und gezieltes Pyright sind grün. Testlauf gemäß Systemmeldung nicht wiederholt.
- Step 6 abgeschlossen: `main_window.py::_apply_view` verwendet und sortiert `snapshot.active_images`; die Cache-Identität des Bilderpanels berücksichtigt zusätzlich `view_slot`, sodass Betreten/Verlassen neu aufbaut und reine Navigation nicht. Der Statuscallback aktualisiert Zähler/Sterne passend zur aktiven Liste; die Step-5-Qt-Teardownexception ist damit im UI-Lauf nicht mehr aufgetreten. `QT_QPA_PLATFORM=offscreen uv run pytest tests/ui -q` — 106 passed; gezielter Ruff-Check/Format und Pyright (0 Diagnosen) bestanden.
- Step 7 abgeschlossen (tests-first; Nutzerfreigabe lag vor): Vier Tests in `tests/ui/test_slot_view_ui.py` prüfen Banner-Sichtbarkeit bei Ein-/Austritt, Bannertext/Accessible Name/Geometrie, aktive/gedimmte Tile-Properties nach Status-Neurender und unveränderte Anzahl von 8 oberen Widgets. Gezielter Node-ID-Lauf (nicht der zuvor systemseitig untersagte volle Dateibefehl): 3 erwartete Fehlschläge (Banner noch nicht vorhanden; `slotViewActive` fehlt), 1 bestanden (Toolbar-Anzahl); keine Qt-Setup-/Teardownfehler. Ruff check/format und Pyright bestanden. Kein Produktionscode in Step 7 geändert.
- Step 8 abgeschlossen: `main_window.py` zeigt zwischen Top-Leiste und Bildbereich das lokalisierte Banner (Taste, Zielname, Anzahl, Esc-/Entfernungshinweis) mit Accessible Name und Slotfarbstreifen; `_render_slots` setzt `slotViewActive`/`slotDim` bei jedem Render und repolished den Stil. `ImageView` zeichnet einen abgerundeten 3-px-Rahmen in Slotfarbe und unterstützt optionalen Leerzustandstext; `dark.qss` enthält Banner-/Tile-Stile mit lesbaren Textfarben; de/en/fr-Kataloge enthalten Banner, Hinweis und Leerzustand. `QT_QPA_PLATFORM=offscreen uv run pytest tests/ui tests/unit/test_contrast.py -q` -> 113 passed; `test_i18n_catalogs.py` und `test_ui_texts_style.py` -> 7 passed; Ruff check/format und Pyright bestanden.
- Step 9 abgeschlossen (tests-first; Nutzerfreigabe inkl. Klarstellung zu generischen Slot-Tasten): Shortcut-Tests decken W/A/S als physische Beispielpositionen ab; `Strg+S` wird geprüft, wenn S eine gültige Slot-Belegung hat. R in W-Ansicht ist eine andere Slot-Taste und bleibt ohne Dateiaktion; aktives R in Move-Ansicht soll zurückverschieben. `test_keyboard.py`: 36 passed. Gezielte UI-Tests zeigen die erwarteten noch fehlenden Step-10-Verhalten (Strg+Slot-Taste, Esc und aktives Move-Rückverschieben); letzte Copy-Entfernung/Leerzustand, Rückverschieben-Undo, Copy-Undo, andere Taste, modifizierte Kopie, F2/Navigation sowie weitere vorhandene Funktionen getestet. Kombinierte UI-Läufe endeten mit Exit-Code `—` und unvollständiger Ausgabe; aufgrund der Systemmeldungen nicht wiederholt. Ruff check/format und Pyright grün; kein Produktionscode in Step 9 geändert.
- Step 10 abgeschlossen: `keyboard.py::is_slot_view_shortcut` erlaubt exakt Control allein und ignoriert Auto-Repeat. `MainWindow.keyPressEvent` priorisiert Ctrl+Z, schaltet per physischer Slotposition um und Esc verlässt die Ansicht. `_slot_pressed` entfernt bei der aktiven Copy-Taste über den bestehenden Toggle-Pfad, verschiebt bei der aktiven Move-Taste zurück zur Quelle (farbiges Kurzfeedback, kein Ton) und lässt andere Tasten unangetastet; dafür gibt es `slot_view_other_slot` nun lokalisiert in de/en/fr. Die genehmigte Scope-Erweiterung steht im Plan-Progress log. UI-Suite `--tb=line`: 128 passed; Katalog-/Stiltests: 7 passed; Ruff check/format und Pyright grün.
- Step-11-Klärung: Nutzer bestätigt Qt-Standardvertauschung auf macOS: physisches Cmd kommt als `Qt.ControlModifier` an; physisches Ctrl als `Qt.MetaModifier`. Daher ist Step-10-Control-only korrekt, Meta wird nicht ergänzt. Der parametrische UI-Test bestätigt, dass Meta allein und Control+Meta keine Slot-Ansicht öffnen (FR-082). Cmd-Verhalten ist auf macOS in dieser Umgebung nicht verifiziert und wird in Checkliste/Manuelltestplan ausdrücklich als manuell offen gekennzeichnet.
- Step 11 abgeschlossen: Hilfetext, de/en/fr-Kataloge, Benutzerhandbuch, Tastatur-Checkliste, manueller Testplan, bekannte Einschränkungen und CHANGELOG aktualisiert; doppelte Definition des parametrischen Meta-Tests entfernt. Produktcode und Step 10 blieben unverändert. Betroffene Dateien: `src/vuechoixgarde/ui/help_dialog.py`, `src/vuechoixgarde/i18n/{de,en,fr}.json`, `tests/ui/test_slot_view_ui.py`, `docs/{user-guide,keyboard-test-checklist,manual-test-plan,known-limitations}.md`, `CHANGELOG.md`.
- Verifikation: `tests/unit` 267 passed; `tests/integration` 166 passed, 1 Windows-spezifischer Skip; geänderte UI-/Hilfe-/Katalog-/Stiltests 18 passed; früherer Step-10-UI-Gesamtlauf 128 passed. Ruff check, Format, Pyright (0 Diagnosen) und `git diff --check` bestanden. Die aktuellen Aggregatlaufe `pytest -q` und `pytest tests/ui -q` endeten mit unvollständiger Ausgabe ohne Exit-Code; diese Befehle wurden gemäß Systemhinweis nicht wiederholt. Der Mac-Shortcut bleibt nicht verifiziert.
- Step 12 abgeschlossen: Nutzer meldet bestanden für Kachel, Kontextmenü, Ansicht öffnen/verlassen per Ctrl+Slot-Taste, Esc, Banner, Rahmen, gedimmte Kacheln, Fortschrittsbalken/Zähler, Copy-Entfernen/Undo, Move-Entfernen/Undo, Leerzustand und andere Slot-Tasten. Die manuelle Sichtprüfung ist damit bestanden; macOS war nicht verfügbar, daher bleibt Cmd dort unverifiziert.
- Die Aggregatläufe `pytest -q` und `pytest tests/ui -q` endeten zuletzt mit Teilausgaben ohne Exit-Code; nicht wiederholt gemäß Systemhinweis. Getrennte Unit- und Integrationsläufe sowie die betroffenen UI-/Hilfe-/Katalogtests bestanden; ein früherer vollständiger UI-Lauf hatte 128 passed. Ruff, Format, Pyright und `git diff --check` waren grün.

## 21. UI-Refresh: Light-Theme, Icon-Leiste, Fortschrittsstreifen – Pläne geschrieben (2026-12-22)

Status: **Teil A ausgeführt (2026-12-22)**, B–D offen. `docs/requirements.md` ist jetzt v0.10; Code ist unverändert und weicht damit bewusst von der SRS ab, bis B–D umgesetzt sind (Dark-only, alte Top-Bar, Fortschrittsbalken mit Text).

| Plan | Inhalt | Reihenfolge |
|---|---|---|
| `plans/ui-refresh-a-requirements.md` | SRS 0.10 (FR-088 hell/dunkel, neu FR-089 Theme, FR-090 Top bar, FR-007/009/028/060/070/086/131, NFR-022, Abnahme 37–39), technical-design, user-guide, Testplan, ADR 0005, Changelog | zuerst |
| `plans/ui-refresh-b-theme.md` | Setting `theme` (system/light/dark, Standard system), Settings-Schema 3 mit Migration 1/2→3, `ui/theme.py` (Tokens, Palette, QSS-Vorlage `theme.qss`, ersetzt `dark.qss`), `ensure_contrast()` für Slot-Farben, Theme-Auswahl im Einstellungsdialog | nach A |
| `plans/ui-refresh-c-toolbar.md` | Lucide-Icons (ISC, `lucide-static@1.95.0`, QtSvg-Rendering), Icon-Leiste, Zahnrad-Dropdown (Einstellungen, Kopierregister abgleichen), Sortierbutton „A-Z ↓“/„Z-A ↑“; `QtSvg` aus den Spec-Excludes | nach B |
| `plans/ui-refresh-d-progress-strip.md` | 3-px-Fortschrittsstreifen über volle Breite unter dem Bild, Text „n von N (p %)“, `core/progress.py` | nach C (gleiche Funktion `_build_ui`, nicht parallel) |

**Entscheidungen des Nutzers:** Theme-Standard „System“ (unbekannt → dunkel); Reconcile nur im Zahnrad-Dropdown (ein Klick öffnet das Menü, Strg+, bleibt); Lucide als Icon-Quelle; nur Open-Source-Icons; Streifen unter dem Bild; Sortierbutton nur Text.

**Befunde (Codeanalyse, nicht per Lauf bestätigt):** Dreieck war schwarz, weil `_sync_image_list_button` die Palette-Farbe nutzt, die Optik aber nur aus `dark.qss` kommt. `store/settings.py` vergleicht Schlüssel exakt mit `_SETTINGS_FIELDS`; ohne v3-Migration würden bestehende Einstellungsdateien als beschädigt gelten. `QtSvg` steht aktuell in den PyInstaller-Excludes.

**Offene Risiken:** Kontrast der LIGHT-Tokens und der angepassten Slot-Farben (Tests in Teil B); QtSvg im Bundle nur per Spec/Test, kein lokaler Build; `npm pack` braucht Netzwerk; Systemtheme-Wechsel zur Laufzeit und Plattform-Optik (Windows/macOS) manuell zu prüfen. Der Plan-Fortschritt wird je Plan-Datei geführt (Progress log, sobald Ausführung beginnt).

**Nächster Schritt:** Teil A mit Skill `plan-execute` ausführen (nur Doku), danach B, C, D nacheinander.

**Teil A – Ergebnis (2026-12-22):** geändert: `docs/requirements.md` (v0.10: FR-007/009/028/060/070/086/088/131, neu FR-089 Theme und FR-090 Top bar, NFR-022, Abnahme 37–39, Testanforderungen, Änderungshistorie; außerdem „progress bar“ → „progress strip“ in Abnahmekriterium 3 und 33, was im Plan nicht ausdrücklich stand), `docs/technical-design.md` (Top bar, Progress strip, Theming, Settings v3, neuer Abschnitt 9.5 Icons – 9.2 war schon „Dialogs“; Packaging-Absatz: QtSvg gebundelt, QtSvgWidgets bleibt ausgeschlossen), `docs/user-guide.md`, `docs/manual-test-plan.md` (Zeilen 36/37 geändert, 44–47 neu), `docs/keyboard-test-checklist.md`, `docs/known-limitations.md`, `CHANGELOG.md`, neu `docs/adr/0005-theme-and-icon-set.md`. Nicht gelaufen: Tests (nur Doku). Abweichungen vom Plan: ADR-Titel/Aufbau nach ADR 0004; Zeile `theme` in der Settings-Tabelle nach `sound_enabled` statt nach `schema_version`. Plan-Dateien tragen keine `plan-execute`-Überschriften (Goal/Steps/…), Ausführung erfolgte trotzdem nach dem Plan.

**Nächster Schritt:** Teil B (`plans/ui-refresh-b-theme.md`).

**Teil B – Zwischenstand (2026-12-22, B1 abgeschlossen):** B1 ergänzt `relative_luminance()`/`ensure_contrast()`, Theme-Farbmodelle und Auflösung, QApplication-Palette-/Stylesheet-Grundlage sowie `resources/theme.qss` mit tokenisierten Farben und Menü-/Tooltip-Regeln; `dark.qss` ist entfernt. Tests in `tests/unit/test_contrast.py` und neu `tests/unit/test_theme.py` decken die Kontrast- und Theme-Grundlagen ab. Geänderte Dateien: `src/vuechoixgarde/ui/style.py`, `src/vuechoixgarde/ui/theme.py`, `src/vuechoixgarde/resources/theme.qss`, entfernte `src/vuechoixgarde/resources/dark.qss`, `tests/unit/test_contrast.py`, `tests/unit/test_theme.py`. Gezielte B1-Tests: 13 passed; vollständige Suite: 573 passed, 1 Windows-spezifischer Skip; `ruff check` bestanden. Ruff-Format und Pyright hatten zunächst B1-bedingte Befunde, die korrigiert wurden; beide Wiederholungen bestanden. Die LIGHT/DARK-Kontrasttests bestehen unverändert; keine LIGHT-Tokens wurden angepasst. Der vollständige Pytest-Lauf erfolgte vor den anschließenden reinen Format-/Typkorrekturen und wurde gemäß Laufhinweis nicht erneut ausgeführt; die gezielten Tests wurden danach erneut ausgeführt. B2–B5 sind noch offen; der Code entspricht daher in diesen noch nicht umgesetzten Bereichen weiterhin nicht vollständig SRS v0.10. Nächster konkreter Schritt: B2 Settings-Modell, Migration und Service-Signaturen nach dem Plan.

**Teil B – Gesamtstatus (2026-12-22):** B1–B4 sind implementiert; B5-Sichtprüfung steht noch aus. Entscheidungen: Setting `theme` verwendet `system` als Standard, Schema 3 liest Version 1/2 weiter und migriert sie beim Laden, ein unbekanntes Systemfarbschema fällt auf DARK zurück, Theme-Stylesheet und Palette werden auf der QApplication angewandt, Slot-Farben werden nur für die Anzeige mit `ensure_contrast()` angepasst. Keine LIGHT-Tokenwerte wurden geändert. Teil C und D wurden nicht begonnen.

**Ergebnisse und Dateien:** `src/vuechoixgarde/ui/style.py`, `ui/theme.py`, `resources/theme.qss` (neu), `resources/dark.qss` (entfernt), `ui/main_window.py`, `ui/settings_dialog.py`, `ui/image_list.py`, `ui/image_view.py`; `ports/models.py`, `store/settings.py`, `app/service.py`, `app/session.py`, `app/keys.py`; `i18n/de.json`, `en.json`, `fr.json`; `packaging/vuechoixgarde.spec`; Tests `tests/unit/test_contrast.py`, `test_theme.py` (neu), `test_settings.py`, `tests/unit/test_app_phase4.py`, `tests/integration/test_store.py`, die betroffenen Integration-/UI-Aufrufer sowie `tests/ui/test_theme_ui.py` (neu). Außerdem wurde der Progress log in `plans/ui-refresh-b-theme.md` ergänzt. Vorbestehende Änderungen an CHANGELOG.md und docs/* wurden nicht von diesem Durchlauf verändert.

**Verifikation:** B1 vollständige Suite: 573 passed, 1 Windows-spezifischer Skip; gezielte B2 Tests: 76 passed; B3 Theme/i18n: 19 passed; MainWindow: 26 passed. Finale `ruff check`, `ruff format --check` und `pyright` bestanden. Zwei spätere Hintergrundläufe für breite Pytest-Regressionsmengen endeten mit gekürzter Ausgabe und unbekanntem Exit-Status; sie wurden nach Systemhinweis nicht wiederholt. `git diff --check` meldet nach wie vor trailing whitespace in der vorbestehenden Änderung `docs/requirements.md` (Zeile 4); diese Datei wurde nicht angepasst.

**Offen/Risiko:** B5 benötigt das Wegwerf-Skript und PNGs im Gesprächs-Scratch-Ordner. Dessen Pfad war in der verfügbaren Umgebung nicht vorhanden; deshalb liegen keine Sichtprüfung und keine Aussagen zu den Bildern vor. Nächster konkreter Schritt ist B5 nach Bereitstellung eines zugänglichen Scratch-Pfads; danach ist Teil C der nächste Planabschnitt.


**B5 – Ergebnis (2026-12-22; supersedes the earlier pending note):** Der vollständige Lauf `QT_QPA_PLATFORM=offscreen uv run pytest -q -p no:cacheprovider` meldete **579 passed, 1 skipped in 118.96s** (Windows-spezifischer Skip). Der Runner lieferte Exit-Status `—`; im Log fehlte die erwartete `EXIT=`-Zeile, daher ist der exakte Prozess-Exitstatus nicht verfügbar. Der Lauf wurde nicht wiederholt.

**Sichtprüfung:** Im LIGHT-Bild sind das helle Panel, die geöffnete Bildliste und alle fünf Default-Slots sichtbar; die abgedunkelten Slot-Farben bleiben auf den hellen Slot-Flächen unterscheidbar. Im DARK-Bild sind helle Texte und Farbakzente auf dem dunklen Panel lesbar; der Fokusrahmen ist im LIGHT-Modus dunkel und im DARK-Modus hell sichtbar, ohne auffälliges Schwarz-auf-Dunkel oder Weiß-auf-Weiß. Das Kontextmenü und der F2-Tooltip wurden separat mitgelesen: beide rendern in den passenden hellen/dunklen Farben und der Tooltip-Text ist lesbar; die Offscreen-Schrift wurde gerendert.

**Abschluss:** Keine LIGHT-Tokens geändert; Teil C und D nicht begonnen. Der temporäre Ordner `.pytest_cache/b5/` (Skript, Log, Screenshots und synthetische Testdaten) wurde nach der Sichtprüfung entfernt. Teil C war zu diesem Zeitpunkt der nächste Planabschnitt und noch nicht freigegeben.

**Teil C – Zwischenstand (2026-12-22, C1 implementiert):** `lucide-static@1.95.0` abgerufen; die sechs im Plan genannten SVGs und `LICENSE-lucide.txt` liegen in `src/vuechoixgarde/resources/icons/`, die Lizenzkopie ist byte-identisch. Der Notice-Generator und `packaging/vuechoixgarde.spec` wurden angepasst; `THIRD_PARTY_NOTICES.md` wurde generiert, `QtSvg` ist Hidden Import und nicht mehr ausgeschlossen, `QtSvgWidgets` bleibt ausgeschlossen. `uv run pytest tests/unit/test_bundle_check.py -q` — 7 passed; `uv run ruff check src tests`, `uv run ruff format --check` (172 Dateien) und `uv run pyright` (0 Diagnosen) bestanden. Der vom Agenten gestartete vollständige Pytest-Hintergrundlauf endete mit unbekanntem Exit-Code; das Log zeigt nur Fortschritt bis 37 %, ohne `N passed` oder `EXIT=`, und wurde gemäß Systemmeldung nicht erneut gestartet. **C1-Baseline – verifiziert laut Nutzerbericht:** Robin führte die Vollsuite im Terminal aus: `QT_QPA_PLATFORM=offscreen uv run pytest -q -p no:cacheprovider` — **579 passed, 1 skipped** (Windows-spezifisch), sauberer Exit, 1:54 min. Von mir nicht unabhängig reproduziert. `docs/development.md` enthält keinen dokumentierten Aufruf des Notice-Generators; ausgeführt wurde `uv run python tools/generate_third_party_notices.py`.

**C2 abgeschlossen:** `src/vuechoixgarde/ui/icons.py` enthält den gecachten Lucide-SVG-Renderer mit DPR; `tests/ui/test_icons.py` deckt alle sechs Symbole, Theme-Farbe, Disabled-Modus und unbekannte Namen ab (8 passed). Ruff, Formatprüfung und Pyright sind grün.

**C3 abgeschlossen (2026-12-22):** Geändert wurden `src/vuechoixgarde/ui/main_window.py`, `src/vuechoixgarde/resources/theme.qss`, `src/vuechoixgarde/ui/icons.py` (triangle_icon nach Suche ohne weitere Nutzungen entfernt), `src/vuechoixgarde/i18n/{de,en,fr}.json`, `tests/ui/test_accessibility.py`, `tests/ui/test_help_language_sound.py`, `tests/ui/test_top_bar.py`, `tests/ui/test_slot_view_ui.py` (nur die beiden freigegebenen Zählwerte 8→9) und `tests/unit/test_i18n_catalogs.py` (nur die zwei freigegebenen Allowlist-Schlüssel). Die lokale Topbar-Hilfsfunktion ist minimal aus `test_main_window.py` kopiert; keine `tests/ui/__init__.py` und keine Änderung am pytest-Setup. Die drei genehmigten Planabweichungen samt Begründungen stehen im Progress log.

**Prüfungen:** `test_i18n_catalogs.py` 5 passed. UI-Dateien einzeln mit `timeout 300`: `test_accessibility.py` 5, `test_async_status.py` 3, `test_help_language_sound.py` 9, `test_icons.py` 8, `test_image_list.py` 7, `test_keyboard.py` 36, `test_main_window.py` 26, `test_navigation_speed.py` 2, `test_phase6_ui_flows.py` 3, `test_settings_dialog.py` 9, `test_top_bar.py` 7 und `test_theme_ui.py` 2 passed. Der korrigierte `test_slot_view_does_not_add_top_toolbar_widgets`-Knoten bestand mit 1 passed. Die ganze Datei `test_slot_view_ui.py` wurde nach der genehmigten Sollwertänderung nicht erneut ausgeführt, da die Systemmeldung das Wiederholen des ursprünglichen Dateibefehls untersagte. `uv run ruff check src tests` bestanden; `uv run ruff format --check`: 174 Dateien bereits formatiert; `uv run pyright`: 0 Diagnosen. Die volle Suite nach C3 führt Robin selbst aus und sie wurde von mir nicht gestartet.

**Sichtprüfung (C3.9):** Die Light-/Dark-Aufnahmen mit geöffnetem Ordner zeigen eine einzeilige Toolbar mit 35 px Layout-Höhe; Icons sind scharf und lesbar, beide Trenner sichtbar und `A-Z ↓` lesbar. Der Menüindikator sitzt neben dem Zahnrad, ohne es zu überlagern. Das tatsächliche Zahnradmenü wurde separat als Menüaufnahme erfasst; beide Aktionen und der Shortcut sind lesbar. Der Offscreen-Qt-Backend meldete nicht unterstütztes `raise()`/Keyboard-Grabbing, die gespeicherten Bilder und Menütexte waren dennoch sichtbar. Alle Dateien unter `.pytest_cache/c/` wurden nach der Sichtprüfung gelöscht.

**Nächster Schritt:** Robin führt die finale Volltest-Suite aus; anschließend bei Bedarf Fehler aus dieser Nutzer-Ausführung aufnehmen.

**Locale-Regression nach C3 (2026-12-22):** Robin meldete nach `uv run pytest` 593 passed, 1 Windows-spezifisch skipped und einen Fehler in `tests/unit/test_ui_texts_style.py::test_ui_text_source_uses_named_placeholders`: `3 von 8` statt `3 of 8`. Ursache bestätigt: `tests/ui/test_top_bar.py::test_retranslation_updates_menu_and_button_texts` setzte die globale Sprache über `set_language("de")` und stellte den vorherigen Wert nicht wieder her; `text()` liest `_LANGUAGE` aus `src/vuechoixgarde/ui/texts.py`. Der Test setzt `_LANGUAGE` nun temporär per `monkeypatch` auf Englisch und die Fixture stellt den vorherigen Zustand nach dem Test wieder her. Vorherige fokussierte Reproduktion: `test_top_bar.py` plus `test_ui_texts_style.py` ergab 1 failed; isolierter Texttest 2 passed. Nach dem Fix bestand die relevante Reihenfolge aus `test_accessibility.py`, `test_help_language_sound.py`, `test_top_bar.py` und `test_ui_texts_style.py` mit 23 passed. Ruff, Formatprüfung (174 Dateien) und Pyright (0 Diagnosen) sind grün. Geändert wurde nur `tests/ui/test_top_bar.py`. **Abschluss:** Robin meldete den abschließenden Lauf nach dem Fix mit 594 passed, 1 skipped in 171.66 s; damit ist die vollständige Suite einschließlich des zuvor korrigierten Slot-View-Tests grün und Teil C abgeschlossen. Der Lauf wurde vom Nutzer ausgeführt, nicht unabhängig vom Agenten reproduziert.

**Teil D – Zwischenstand (2026-12-22, D1 abgeschlossen; D2 in Klärung):** D1 test-first umgesetzt: `tests/unit/test_progress.py` schlug zunächst erwartungsgemäß fehl, weil `core/progress.py` fehlte; danach implementiert `progress_percent()` die Rundung kaufmännisch mit ganzzahliger Arithmetik, Randwerten und Begrenzung 1–99. D1-Verifikation: 24 gezielte Tests bestanden; Ruff-Check, Formatprüfung und Pyright bestanden. D2 änderte `progress` in `progress_with_percent` in den drei Katalogen (de/en/fr) und erweiterte den Stiltest um den Prozent-Platzhalter. Der vorgeschriebene gezielte Lauf ergab 23 passed, 1 failed: `tests/unit/test_i18n_catalogs.py::test_literal_text_calls_resolve_in_english_catalog`, weil `ui/main_window.py` noch `text("progress", ...)` aufruft. Dieser Aufruf ist ausdrücklich für D3.2 vorgesehen; es wurde kein Produktcode vor D3 verändert. Offen ist die Schrittfolge/Prüf-Gate-Frage: Der volle D2-Prüfbefehl kann erst nach D3.2 wieder grün sein, solange D2 den Katalogschlüssel bereits entfernt. Nächster Schritt nach Klärung: ausschließlich gemäß der bestätigten Reihenfolge fortfahren. Geänderte Dateien bislang: `src/vuechoixgarde/core/progress.py`, `tests/unit/test_progress.py`, `src/vuechoixgarde/i18n/{de,en,fr}.json`, `tests/unit/test_ui_texts_style.py`, dieser Handoff.

**Teil D – Abschluss (2026-12-22; UI-Refresh A–D abgeschlossen):** D1 ergänzt `core/progress.py` mit kaufmännischer Rundung per Ganzzahlarithmetik, den Grenzfällen und Begrenzung 1–99. D2 ersetzt `progress` in den Katalogen de/en/fr durch `progress_with_percent`; die zwischenzeitliche Katalogtest-Abweichung wurde nach Robins Freigabe durch die in D3.2 geplante Verbraucherumstellung behoben. D3 setzt die Root-/`upper`-/Progress-strip-/`lower`-Reihenfolge um, zeigt den stets determinierten `QProgressBar` als 3-px-Strip und aktualisiert Text, QSS-Tokens und betroffene UI-Tests. Die Prozentwerte in Assertions wurden anhand der D1-Regel von Hand bestimmt. In `test_top_bar.py` gab es keine Layoutindex-/Progress-Positionsannahmen; im Slot-View-Test wurde der Toolbar-Zugriff wie vorgegeben über `upper.layout().itemAt(0).layout()` angepasst. D3.5: Sechs synthetische Light-/Dark-Aufnahmen (erstes, mittleres, letztes Bild) wurden betrachtet; der Streifen ist 3 px hoch und über die volle Inhaltsbreite sichtbar, Akzentfarbe liegt auf neutraler Spur, Prozenttext steht rechts und die Infozeile bleibt lesbar. `.pytest_cache/d/` wurde danach entfernt. Light-Tokens wurden in D nicht geändert.

**Geänderte Dateien in D:** `src/vuechoixgarde/core/progress.py`, `src/vuechoixgarde/ui/main_window.py`, `src/vuechoixgarde/resources/theme.qss`, `src/vuechoixgarde/i18n/de.json`, `en.json`, `fr.json`, `tests/unit/test_progress.py`, `tests/unit/test_ui_texts_style.py`, `tests/ui/test_main_window.py`, `tests/ui/test_slot_view_ui.py`, `tests/ui/test_help_language_sound.py`, `.deutschlandgpt/plans/ui-refresh-d-progress-strip.md` (Progress log) und dieser Handoff.

**Abschlussprüfungen:** Gezielte Unit-Tests: 24 passed. UI-Dateien: `test_main_window.py` 26, `test_accessibility.py` 5, `test_help_language_sound.py` 9 und `test_top_bar.py` 7 passed; die drei geänderten Slot-View-Knoten bestanden separat (3 passed). Der vollständige Lauf `test_slot_view_ui.py` sowie ein gefilterter Lauf der übrigen Knoten endeten jeweils mit Fortschrittspunkten, aber ohne verwertbaren Exit-Code; sie werden nicht als bestanden gewertet und gemäß Systemhinweis nicht wiederholt. `uv run ruff check src tests`, `uv run ruff format --check` (176 Dateien), `uv run pyright` (0 Diagnosen) und `git diff --check` bestanden. Die vollständige Suite wurde nicht gestartet; Robin führt sie selbst im Terminal aus. Keine Commits oder Pushes.

**Offene Risiken / nächste Schritte:** Folgen des Systemthemes auf Linux-Desktops sind nicht manuell verifiziert; Windows-/macOS-Optik und Lucide-Icons dort sind nicht verifiziert; QtSvg im echten PyInstaller-Bundle ist nicht verifiziert. Robin führt die Vollsuite aus und meldet deren Ergebnis; danach verbleibende Fehler gegebenenfalls gezielt aufnehmen.


**Nachtrag D4 (2026-12-23):** Robin meldete den vollständigen Terminal-Lauf mit **606 passed, 1 skipped in 202.83 s**. Damit ist auch die zuvor offene Vollsuite-Verifikation abgeschlossen; Teil D und das Done-when-Kriterium sind erfüllt. Das Ergebnis stammt aus Robins Ausführung und wurde vom Agenten nicht unabhängig reproduziert. Die offenen Plattform-/Bundle-Risiken bleiben unverändert.
