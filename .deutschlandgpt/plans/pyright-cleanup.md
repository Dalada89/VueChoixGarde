# Plan: Pyright-Altfehler beheben (11 Diagnosen)

Empfohlene Ausführung: Skill `plan-execute`, Economy-Stufe, neue Sitzung. Unabhängig vom Kern-Plan `slot-view-core.md` (andere Dateien), kann parallel zu ihm laufen, muss aber **vor** `slot-view-ui.md` abgeschlossen sein.

## Goal

`uv run pyright` meldet für das ganze Projekt 0 Fehler, ohne Verhaltensänderung der Anwendung und ohne Abschwächung der Pyright-Konfiguration.

## Context and constraints

- Ausgangslage (vom Planer per `uv run pyright` am 2026-12-18 gemessen, 11 errors):
  - `src/vuechoixgarde/ui/image_list.py`: Zeile 34 `rowCount`, 39 `data`, 100 `self.index(row, 0)` (`row` ist `int | None`), 115 `paint`, 177 `sizeHint`. Ursache: Basisklassen-Signaturen verlangen `QModelIndex | QPersistentModelIndex`.
  - `src/vuechoixgarde/ui/main_window.py`: Zeile 980, `return decode_full_resolution(path)` liefert `object` (Ergebnis von `getattr(...)`).
  - `tests/ui/test_keyboard.py`: Zeile 403 (`window.view = SimpleNamespace(...)`) und 410 (`window._slot_pressed = lambda ...`).
  - `tests/ui/test_main_window.py`: Zeile 608 und 609 (`window.view.snapshot` nach `waitUntil`, `view` ist `SessionView | None`).
  - `tests/unit/test_slots.py`: Zeile 39 (`mode="archive"` ist absichtlich ungültig, Typ `SlotMode`).
- Vorab-Check in Schritt 1: Weicht die Fehlerliste ab (andere Zeilen oder Dateien, mehr oder weniger als 11), anhalten und dem Nutzer melden.
- Konventionen: Code und Kommentare in British English; keine neuen Abhängigkeiten; keine Änderung von `pyproject.toml` (Pyright-Konfiguration bleibt); kein `# type: ignore` und kein `# pyright: ignore`, außer der Schritt erlaubt es ausdrücklich; keine Verhaltensänderung.
- Tests: `QT_QPA_PLATFORM=offscreen uv run pytest <pfad> -q`; Gesamtlauf `QT_QPA_PLATFORM=offscreen uv run pytest -q`; Lint: `uv run ruff check src tests`, `uv run ruff format --check`; Typen: `uv run pyright`.
- Lesen: nur die genannten Bereiche (`readFile` mit `offset`/`limit`); `main_window.py` hat über 1400 Zeilen und wird nicht ganz gelesen.
- Must not change: Funktionalität, Signal-/Slot-Namen, öffentliche Namen, andere Dateien als die genannten. Der parallel laufende Plan `slot-view-core.md` ändert u. a. `app/session.py`, `app/results.py`, `app/service.py`, `ports/`, `fsops/`, `core/slot_view.py`; diese Dateien nicht anfassen.
- Bei Unklarheit anhalten und nachfragen.

## Steps

- [x] **Step 1: Ausgangslage bestätigen**
  Files: keine
  Change: `uv run pyright` ausführen und die Fehlerliste mit „Context and constraints“ vergleichen. Ergebnis im Progress log festhalten (Anzahl, Dateien). Abweichung = Stopp und Meldung an den Nutzer. Zusätzlich `QT_QPA_PLATFORM=offscreen uv run pytest tests/ui tests/unit/test_slots.py -q` ausführen und das Ergebnis als Referenz notieren.
  Test: `uv run pyright` -> genau die 11 beschriebenen Fehler.
- [x] **Step 2: `ui/image_list.py` typisieren**
  Files: `src/vuechoixgarde/ui/image_list.py` (Zeilen 1–45, 95–110, 112–130, 175–181; Imports prüfen)
  Change:
  - Import `QPersistentModelIndex` aus `PySide6.QtCore` ergänzen (zu den bestehenden Imports, Reihenfolge nach Ruff).
  - `rowCount`: Parametertyp `QModelIndex | QPersistentModelIndex | None = None` (Rumpf bleibt, `isValid()` gibt es bei beiden).
  - `data`, `ImageListDelegate.paint` und `ImageListDelegate.sizeHint`: Parametertyp `index` jeweils `QModelIndex | QPersistentModelIndex`. Rümpfe unverändert.
  - Zeile ca. 99–106 (`for row in {previous, index} - {None}`): durch eine Schleife ersetzen, die `None` ausdrücklich überspringt (`for row in {previous, index}: if row is None: continue`), damit `row` den Typ `int` hat; Reihenfolge der Signale ist irrelevant (Menge).
  Test: `uv run pyright src/vuechoixgarde/ui/image_list.py` -> 0 errors; `QT_QPA_PLATFORM=offscreen uv run pytest tests/ui/test_image_list.py -q` -> grün; `uv run ruff check src/vuechoixgarde/ui/image_list.py` und `uv run ruff format --check src/vuechoixgarde/ui/image_list.py` -> grün.
- [x] **Step 3: `main_window.py` Zeile 980**
  Files: `src/vuechoixgarde/ui/main_window.py` (nur Funktion `decode` um Zeile 975–982 und die Imports ganz oben)
  Change: Den Rückgabewert von `decode_full_resolution(path)` mit `typing.cast(DecodedImage, ...)` typisieren (`cast` aus `typing` importieren, falls nicht vorhanden). Keine weitere Änderung; die Laufzeitlogik (`getattr`-Prüfung, Rückfall auf `decoder.decode`) bleibt.
  Test: `uv run pyright src/vuechoixgarde/ui/main_window.py` -> 0 errors; `QT_QPA_PLATFORM=offscreen uv run pytest tests/ui/test_main_window.py -q` -> grün; `uv run ruff check src/vuechoixgarde/ui/main_window.py` -> grün.
- [x] **Step 4: Tests typkonform machen**
  Files: `tests/ui/test_keyboard.py` (Test `test_slot_binding_on_zoom_sign_takes_precedence`, Zeilen ca. 391–425), `tests/ui/test_main_window.py` (Zeilen ca. 598–612), `tests/unit/test_slots.py` (Zeilen 37–42)
  Change:
  - `test_keyboard.py`: Dem Test den Parameter `monkeypatch: pytest.MonkeyPatch` hinzufügen (Import `pytest`, falls nicht vorhanden) und beide Zuweisungen durch `monkeypatch.setattr(window, "view", SimpleNamespace(...))` und `monkeypatch.setattr(window, "_slot_pressed", lambda index, name: pressed.append((index, name)))` ersetzen. Inhalt der SimpleNamespace und Lambda unverändert.
  - `test_main_window.py`: Nach dem `waitUntil` `view = window.view`, `assert view is not None` einfügen und die beiden `window.view.snapshot...`-Zeilen auf `view.snapshot...` umstellen.
  - `test_slots.py`: Typ `SlotMode` (per `searchFiles` nach `class SlotMode` bzw. `SlotMode =` in `src/vuechoixgarde/core` ermitteln und aus demselben Modul wie `Slot` importieren) und `typing.cast` verwenden: `mode=cast(SlotMode, "archive")`. Das Verhalten (Test prüft ungültigen Modus) bleibt.
  Test: `uv run pyright tests/ui/test_keyboard.py tests/ui/test_main_window.py tests/unit/test_slots.py` -> 0 errors; `QT_QPA_PLATFORM=offscreen uv run pytest tests/ui/test_keyboard.py tests/ui/test_main_window.py tests/unit/test_slots.py -q` -> grün; `uv run ruff check tests` und `uv run ruff format --check` -> grün.
- [x] **Step 5: Gesamtlauf und Handoff**
  Files: `.deutschlandgpt/handoff.md` (Abschnitt 19: offenen Pyright-Punkt als erledigt vermerken; Zeile in der Plan-Tabelle)
  Change: Gesamtlauf; Handoff aktualisieren (Ergebnis, Befunde, Datum).
  Test: `uv run pyright` -> 0 errors, `uv run ruff check src tests` und `uv run ruff format --check` -> grün, `QT_QPA_PLATFORM=offscreen uv run pytest -q` -> alle grün (Referenz aus Schritt 1; neue Tests des parallelen Plans zählen mit).

## Risks and open questions

- Läuft `slot-view-core.md` parallel, kann der Gesamtlauf in Schritt 5 durch dessen halbfertigen Stand (Pyright/Ruff/Tests in dessen Dateien) rot sein. Dann nur die Dateien dieses Plans bewerten (`uv run pyright <die fünf Dateien>`) und melden, welche Fehler aus dem anderen Plan stammen; nicht beheben.
- Die Fehler `image_list.py` entstehen vermutlich durch neuere PySide6-Stubs oder eine neuere Pyright-Version (nicht verifiziert). Falls Schritt 1 zeigt, dass `git stash` auf dem letzten Commit dieselben Fehler liefert, ist das kein Problem dieses Plans; nicht stashen, nur melden.
- Ist `QPersistentModelIndex` in der installierten PySide6-Version nicht importierbar, anhalten und nachfragen.
- None BLOCKING.

## Done when

- [x] `uv run pyright` meldet 0 errors.
- [x] `QT_QPA_PLATFORM=offscreen uv run pytest -q`, `uv run ruff check src tests` und `uv run ruff format --check` sind grün.
- [x] Außer den fünf genannten Dateien (und Plan/Handoff) wurde nichts geändert; es gibt kein neues `ignore`-Kommentar und keine Änderung an `pyproject.toml`.

## Progress log

- 2026-12-18 Step 1: done — Pyright meldet exakt die 11 Diagnosen in den fünf beschriebenen Dateien; Referenztests: 103 passed.
- 2026-12-18 Step 2: done — gezielte Typen und None-Behandlung ergänzt; Pyright 0 errors, UI-Test 7 passed, Ruff-Check/Format grün.
- 2026-12-18 Step 3: done — Decoder-Rückgabewert mit vorhandenem `cast` typisiert; Pyright 0 errors, UI-Tests 22 passed, Ruff-Check grün.
- 2026-12-18 Step 4: done — Test-Doubles und optionale View typkonform gemacht; gezieltes Pyright 0 errors, Regressionstests 65 passed, Ruff-Check/Format grün.
- 2026-12-18 Step 5: done — vollständiges Pyright 0 errors; Ruff-Check und Format grün; Offscreen-Suite 526 passed, 1 Windows-only skip. Handoff aktualisiert.

