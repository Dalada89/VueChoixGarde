# Plan: Ordneransicht (Slot View) – Oberfläche

Empfohlene Ausführung: Skill `plan-execute`, Economy-Stufe, neue Sitzung. **Voraussetzungen:** `slot-view-requirements.md` und `slot-view-core.md` sind abgeschlossen; `zoom-fix-und-toolbar-ui.md` ist abgeschlossen (sonst Konflikte in `main_window.py`/`image_view.py`).

## Goal

Der Nutzer kann per Linksklick auf eine Slot-Kachel, per Rechtsklick-Kontextmenü oder per `Strg + Slot-Taste` die Ordneransicht öffnen/verlassen (`Esc`, Klick auf die aktive Kachel). Die Ansicht ist durch Banner, Rahmen in Slot-Farbe, hervorgehobene aktive Kachel und gedimmte übrige Kacheln klar erkennbar; Bild, Dateiname, „k von n“, Zähler, Fortschrittsbalken und Bilderpanel beziehen sich nur auf die Ordnerbilder; die Slot-Taste des aktiven Slots entfernt das aktuelle Bild aus dem Ordner. Die obere Leiste bleibt unverändert.

## Context and constraints

- SRS: `docs/requirements.md` Abschnitt 5.14 (FR-150–FR-158), FR-082/083/087/131/134, NFR-021/022. SRS hat Vorrang; bei Lücken oder Widersprüchen anhalten und nachfragen.
- Kern-API (aus `slot-view-core.md`, Namen vor Beginn per `searchFiles` im Verzeichnis `src/vuechoixgarde/app` prüfen): `service.enter_slot_view(slot_index)`, `service.leave_slot_view()`, `service.remove_from_move_slot(image_name)`, `SessionSnapshot.view_slot`, `.active_images`, `.image_root`, `.current_path`, Fehlergrund-Enum `SlotViewError`. Weicht ein Name ab: Plan-Name im Progress log korrigieren und mit dem tatsächlichen Namen weiterarbeiten.
- Relevante Dateien (nur diese Bereiche lesen, `main_window.py` hat 1405 Zeilen und wird nie ganz gelesen):
  - `src/vuechoixgarde/ui/main_window.py`: `_build_ui` (Zeile ca. 211–345), `_retranslate` (347), `_apply_view` (677), `_render_slots` (795), Pfadbildung `source_path / current_name` an vier Stellen (per `searchFiles` nach `current_name` mit `contextLines: 3` finden: `_request_neighborhood`, `_decode_finished`, `_on_zoom_changed`, `_full_resolution_decode_finished`), `_slot_pressed` (988), `keyPressEvent` (1279), Datei-Worker-Muster (`_run_file_operation` o. ä. per `searchFiles` nach `def _run` finden).
  - `src/vuechoixgarde/ui/keyboard.py` (Tastenerkennung per physischer Position), `src/vuechoixgarde/ui/image_list.py`, `src/vuechoixgarde/ui/image_view.py`, `src/vuechoixgarde/ui/help_dialog.py` (per `globFiles` `**/help*.py` prüfen), `src/vuechoixgarde/resources/*.qss` (Datei per `globFiles` finden), Kataloge `src/vuechoixgarde/i18n/{de,en,fr}.json`.
  - Tests: `tests/ui/test_main_window.py` (Helfer `_open_two_image_window`, `_slot_key`), `tests/ui/test_keyboard.py`, `tests/ui/test_image_list.py`, `tests/ui/test_accessibility.py`, `tests/unit/test_i18n_catalogs.py`, `tests/unit/test_ui_texts_style.py`.
- Konventionen: Code und Kommentare in British English; vollständige Typannotationen; Texte nur über `text("key")` und alle drei Kataloge mit gleichen Schlüsseln/Platzhaltern; Bedienelemente haben Accessible Names (`tests/ui/test_accessibility.py` zeigt das Muster); Farben nie als einziger Hinweis (NFR-021); Kontrast ≥ 4,5:1 für aktive Texte (NFR-022; gedimmte inaktive Kacheln sind ausgenommen); keine neuen Abhängigkeiten.
- Tests: `QT_QPA_PLATFORM=offscreen uv run pytest <pfad> -q`; Lint: `uv run ruff check src tests`, `uv run ruff format --check`, `uv run pyright`.
- Entscheidungen (verbindlich):
  - Öffnen: Linksklick auf Kachel (schaltet um: nicht aktiv → öffnen/wechseln; aktiv → verlassen), Rechtsklick-Kontextmenü mit genau einem Eintrag („Nur diesen Ordner anzeigen“ bzw. „Ansicht verlassen“), `Strg + Slot-Taste` (nur `Qt.KeyboardModifier.ControlModifier` allein, kein Auto-Repeat; Vorrang haben `Strg+Z`, `Strg+O`, `Strg+0`, `Strg+,`: diese Prüfungen laufen in `keyPressEvent`/den Shortcuts bereits früher und bleiben unverändert davor). `Esc` verlässt die Ansicht (nur wenn kein Dialog offen).
  - Kennzeichnung: Banner (`QFrame`, ObjectName `slotViewBanner`) zwischen oberer Leiste und Bildfläche, nur sichtbar in der Ansicht; Text enthält Slot-Taste, Zielordnername, Anzahl Bilder und Hinweis „Esc: zurück · Taste X: aus Ordner entfernen“; linker Streifen 4 px in Slot-Farbe. Rahmen (3 px) um die Bildfläche in Slot-Farbe. Aktive Kachel: 2 px Rahmen in Slot-Farbe und fetter Text. Übrige Kacheln: gedimmt (reduzierte Deckkraft per Eigenschaft `slotDim` im QSS), aber weiter klickbar. Gesamthintergrund wird nicht getönt.
  - Entfernen: Unmodifizierte Slot-Taste des aktiven Slots → Copy: vorhandener Toggle-off-Pfad; Move: `service.remove_from_move_slot(current)`. Andere Slot-Tasten: Statusmeldung „In der Ordneransicht nur Taste X (entfernen)“, keine Dateiaktion.
  - Leere Ordneransicht: Hinweistext in der Bildfläche („Dieser Ordner ist leer – Esc zum Verlassen“), Ansicht bleibt.
  - Fehler beim Betreten (kein Ordnername, Ordner fehlt, leer): kurze Statusmeldung, Ansicht ändert sich nicht.
  - Deaktiviertes Slot-Panel (`register_available` falsch oder Operation läuft) ignoriert Klicks mit Statusmeldung; bekannte Einschränkung.
- Must not change: Verhalten der Hauptansicht; Inhalt/Anordnung der oberen Leiste (keine neuen Buttons, kein Menü); bestehende Slot-Tasten-Logik der Hauptansicht.
- Bei Unklarheit anhalten und nachfragen.

## Steps

- [ ] **Step 1: Orientierung (nur lesen, kein Code)**
  Files: `main_window.py` (nur die oben genannten Bereiche), `src/vuechoixgarde/ui/keyboard.py` (komplett, klein), `src/vuechoixgarde/app/service.py` (nur die in `slot-view-core.md` neu hinzugekommenen Methoden)
  Change: Keine. Im Progress log ≤ 12 Zeilen: wie die Slot-Kacheln aufgebaut sind (Klasse/Widget), welcher Mechanismus Datei-Operationen asynchron startet, wie `keyPressEvent` Modifikatoren und `Strg+Z` auswertet, wo die vier Pfadbildungen stehen, welche Namen die Kern-API wirklich hat.
  Test: Notiz im Progress log vorhanden.
- [ ] **Step 2: Pfadbildung auf `snapshot.current_path` umstellen**
  Files: `src/vuechoixgarde/ui/main_window.py`, `tests/ui/test_main_window.py`
  Change: Die vier Stellen, die `Path(source_path) / current_name` bilden, verwenden `snapshot.current_path` (bzw. `snapshot.image_root`). Der Dekodier-Cache ist pfadbasiert; keine weitere Änderung. In der Hauptansicht ist das Ergebnis identisch.
  Test: `QT_QPA_PLATFORM=offscreen uv run pytest tests/ui -q` -> unverändert grün.
- [ ] **Step 3: Test für Kachel-Klick und Kontextmenü (zuerst)**
  Files: `tests/ui/test_slot_view_ui.py` (neu; Fixtures nach `_open_two_image_window` in `tests/ui/test_main_window.py`, drei Bilder, Slot `W` mit zwei Kopien erzeugen, indem die Slot-Taste gedrückt wird)
  Change: Tests: (a) `QTest.mouseClick` auf die Kachel von `W` öffnet die Ansicht (`window.service`-Snapshot hat `view_slot == Index von W`; Banner sichtbar; `progress_text` zeigt „1 von 2“), (b) zweiter Klick auf dieselbe Kachel verlässt sie, (c) Rechtsklick öffnet ein `QMenu` mit genau einer Aktion; Auslösen öffnet/verlässt, (d) Klick auf Kachel ohne Zielordner oder ohne Bilder → Ansicht unverändert, Statusmeldung, (e) Klick auf andere Kachel in der Ansicht wechselt direkt. Tests schlagen fehl.
  Test: `QT_QPA_PLATFORM=offscreen uv run pytest tests/ui/test_slot_view_ui.py -q` -> rot aus dem erwarteten Grund.
- [ ] **Step 4: Klickbare Kachel, Kontextmenü, Betreten/Verlassen**
  Files: `src/vuechoixgarde/ui/slot_tile.py` (neu), `src/vuechoixgarde/ui/main_window.py` (`_render_slots` und neue Methoden `_open_slot_view`, `_leave_slot_view`, `_slot_tile_clicked`, `_slot_tile_menu`), `src/vuechoixgarde/i18n/{de,en,fr}.json`
  Change: Falls die Kacheln noch kein eigenes Widget sind, `SlotTile(QFrame)` in `slot_tile.py` mit Signalen `clicked = Signal(int)` und `context_requested = Signal(int, QPoint)`, `mousePressEvent` (nur Linksklick), `contextMenuEvent`, `setFocusPolicy(NoFocus)`; sonst das vorhandene Widget erweitern, nicht ersetzen. In `main_window`: Linksklick → wenn `snapshot.view_slot == index` verlassen, sonst `service.enter_slot_view(index)` über denselben Datei-Worker-Mechanismus wie `navigate`/Slot-Aktionen; Fehlergrund → Statusmeldung (Kataloge: `slot_view_error_no_folder`, `slot_view_error_missing`, `slot_view_error_empty`, `slot_view_error_busy`). Kontextmenü: `QMenu` mit einer Aktion `slot_view_menu_open` bzw. `slot_view_menu_leave`. Tooltip der Kachel erhält zusätzlich den Hinweis `slot_view_tile_tooltip` („Klick: nur diesen Ordner anzeigen · Strg+{key}“). Zoom wird beim Bildwechsel schon zurückgesetzt.
  Test: `QT_QPA_PLATFORM=offscreen uv run pytest tests/ui/test_slot_view_ui.py tests/unit/test_i18n_catalogs.py tests/unit/test_ui_texts_style.py -q` -> grün.
- [ ] **Step 5: Test für Anzeige in der Ansicht (zuerst)**
  Files: `tests/ui/test_slot_view_ui.py`
  Change: Tests in der Ansicht mit 2 von 3 Bildern in `W`: `progress.maximum() == 2` und `progress.value()` steigt 1→2 pro Navigationsschritt; `progress_text` „1 von 2“; `selected_label` zeigt 2; Bilderpanel enthält genau die zwei Namen (`image_list` aus `ui/image_list.py`) und ein Bild mit Kopie in einem zweiten Copy-Slot hat weiter einen Stern; `filename_label` zeigt den Namen; nach Verlassen wieder 3 Bilder und der vorherige Dateiname. Fehlschlag erwartet.
  Test: `QT_QPA_PLATFORM=offscreen uv run pytest tests/ui/test_slot_view_ui.py -q` -> rot aus dem erwarteten Grund.
- [ ] **Step 6: `_apply_view` auf aktive Liste umstellen**
  Files: `src/vuechoixgarde/ui/main_window.py` (`_apply_view`, Bilderpanel-Aufruf, Zähler), `src/vuechoixgarde/ui/image_list.py` nur falls die Panel-Quelle am Quellordner hängt
  Change: Panel, Zähler, Fortschritt nutzen `snapshot.active_images`, `snapshot.image_index`, `snapshot.image_count`; Cache/Wechsel-Erkennung des Panels berücksichtigt `view_slot` (Panel wird bei Betreten/Verlassen neu aufgebaut, bei reiner Navigation nicht). Zählertext bleibt `text("selected_count")`; Wert = Zähler aus der Statusabfrage der Kern-API.
  Test: `QT_QPA_PLATFORM=offscreen uv run pytest tests/ui -q` -> grün.
- [ ] **Step 7: Test für Kennzeichnung (zuerst)**
  Files: `tests/ui/test_slot_view_ui.py`, `tests/ui/test_accessibility.py` (Muster lesen)
  Change: Tests: `slotViewBanner` ist in der Hauptansicht unsichtbar, in der Ansicht sichtbar und enthält Slot-Taste, Ordnername und Anzahl als Text; aktive Kachel hat Eigenschaft `slotViewActive == True`, übrige `slotDim == True` (Eigenschaften werden nach jedem `_render_slots` gesetzt); die obere Leiste hat dieselbe Widget-Anzahl wie vorher; Banner liegt außerhalb der Bildfläche (`banner.geometry().bottom() <= image_view.geometry().top()`); Banner hat Accessible Name. Fehlschlag erwartet.
  Test: `QT_QPA_PLATFORM=offscreen uv run pytest tests/ui/test_slot_view_ui.py -q` -> rot aus dem erwarteten Grund.
- [ ] **Step 8: Banner, Rahmen, Kachel-Hervorhebung, Leerzustand**
  Files: `src/vuechoixgarde/ui/main_window.py` (Layout in `_build_ui`: Banner zwischen oberer Leiste und Bildbereich; `_apply_view`), `src/vuechoixgarde/ui/image_view.py` (Methode `set_accent_color(color: str | None)`; Rahmen 3 px; zusätzlich `set_message(text: str | None)` für den Leerzustand falls keiner vorhanden), `src/vuechoixgarde/resources/<qss>`, Kataloge
  Change: Banner-Text aus `slot_view_banner` (`{key}`, `{name}`, `{count}`), `slot_view_banner_hint` („Esc: zurück · Taste {key}: aus Ordner entfernen“), Leerzustand `slot_view_empty`. QSS: `QFrame#slotViewBanner`, `QFrame[slotViewActive="true"]` (2 px Rahmen, fett), `QFrame[slotDim="true"]` (deutlich reduzierte Deckkraft bzw. gedimmte Textfarbe, Text bleibt lesbar). Bei Wechsel der Eigenschaften `style().unpolish/polish` aufrufen. Kontrast des Banners (heller Text auf dunklem Grund) prüfen: `tests/unit/test_contrast.py` zeigt, wie Kontraste berechnet werden; Banner-Textfarbe so wählen, dass ≥ 4,5:1.
  Test: `QT_QPA_PLATFORM=offscreen uv run pytest tests/ui tests/unit/test_contrast.py -q` -> grün.
- [ ] **Step 9: Tests für Tastatur: `Strg+Slot-Taste`, `Esc`, Entfernen (zuerst)**
  Files: `tests/ui/test_slot_view_ui.py`, `tests/ui/test_keyboard.py`
  Change: Tests: (a) `QKeyEvent` mit `ControlModifier`, `Key_W`, native Scancode wie in `_slot_key` (tests/ui/test_main_window.py) öffnet die Ansicht von `W`, zweites Mal verlässt sie; (b) `Esc` verlässt; (c) `Strg+Z` löst weiter Undo aus, auch wenn ein Slot auf `Z` liegt (Vorrang) und öffnet dann keine Ansicht; (d) Auto-Repeat wird ignoriert; (e) in der Ansicht entfernt `W` ohne Modifikator das aktuelle Bild (Copy: Kopie weg, Liste schrumpft, nächstes Bild, Quelle byte-identisch); (f) in der Ansicht eines Move-Slots (`R`) bringt `R` das Bild in den Quellordner zurück, Hauptliste enthält es wieder; (g) andere Slot-Taste ändert keine Datei und zeigt die Statusmeldung; (h) letzter Eintrag entfernt → Leerzustand sichtbar, `Esc` verlässt; (i) `Strg+Z` in der Ansicht nach einem Move aus der Hauptansicht stellt das Bild wieder her und die Liste aktualisiert sich; (i2) `Strg+Z` direkt nach dem Entfernen eines Bildes aus einem Copy-Slot kopiert es erneut (Bild wieder in der Liste und aktuell), ebenso nach dem Zurückverschieben aus einem Move-Slot (Bild wieder im Zielordner, in der Liste und aktuell); das Entfernen einer veränderten Kopie ist nicht undo-bar (Statusmeldung „nichts rückgängig zu machen“ bzw. nächster Eintrag unverändert); (j) `F2` und Navigation funktionieren. Fehlschlag erwartet.
  Test: `QT_QPA_PLATFORM=offscreen uv run pytest tests/ui/test_slot_view_ui.py tests/ui/test_keyboard.py -q` -> rot aus dem erwarteten Grund.
- [ ] **Step 10: Tastatur-Logik umsetzen**
  Files: `src/vuechoixgarde/ui/keyboard.py` (kleine reine Funktion `is_slot_view_shortcut(modifiers, auto_repeat) -> bool` oder in die vorhandene Auswertung integrieren), `src/vuechoixgarde/ui/main_window.py` (`keyPressEvent`, `_slot_pressed`)
  Change: In `keyPressEvent` **nach** den bestehenden Prüfungen für `Strg+Z`, `Strg+0` und anderen festen Tasten: Ist die Ansicht-Kombination (`ControlModifier` allein, kein Auto-Repeat) und die physische Position gehört zu einem Slot → `_slot_tile_clicked`-Pfad (Öffnen/Verlassen/Wechsel); lernen von Tastenbeschriftungen findet dabei nicht statt (Modifier aktiv). `Esc` (nur ohne offenen Dialog und nur in der Ansicht) verlässt. `_slot_pressed`: in der Ansicht → aktiver Slot: Copy → vorhandener Toggle-off-Pfad (Bestätigungsdialog für veränderte Kopien bleibt), Move → `service.remove_from_move_slot`; anderer Slot → Statusmeldung `slot_view_other_slot` ohne Aktion. Nach Erfolg Ergebnis anzeigen (kurzes Feedback in Slot-Farbe wie FR-056, kein Ton im Move-Zurückverschieben-Fall).
  Test: `QT_QPA_PLATFORM=offscreen uv run pytest tests/ui -q` -> grün.
- [ ] **Step 11: Hilfe, Katalogtests, Dokumentation, manueller Testplan**
  Files: `src/vuechoixgarde/ui/help_dialog.py` (oder die Datei, die die Hilfe-Texte baut, per `globFiles` ermitteln), Kataloge, `docs/user-guide.md`, `docs/keyboard-test-checklist.md`, `docs/manual-test-plan.md`, `docs/known-limitations.md`, `CHANGELOG.md`
  Change: Hilfe: Abschnitt „Ordneransicht“ (Öffnen per Klick/Kontextmenü/`Strg+Taste`, Verlassen mit `Esc`, Entfernen mit der Slot-Taste, Zurückverschieben bei Move-Slots, `Strg+Taste`-Vorrang). Benutzerhandbuch, Tastatur-Checkliste (macOS: Cmd), manueller Testplan (Slot-Farben, Banner-Kontrast, Rahmen), bekannte Einschränkungen (deaktiviertes Slot-Panel, Kombination `Strg`+Z/O/0/, mit Slot-Taste, kein Journal beim Zurückverschieben), CHANGELOG.
  Test: `QT_QPA_PLATFORM=offscreen uv run pytest -q`, `uv run ruff check src tests`, `uv run ruff format --check`, `uv run pyright` -> alle grün.
- [ ] **Step 12: Sichtprüfung durch den Nutzer**
  Files: keine
  Change: App starten (`uv run python -m vuechoixgarde`) ist **Nutzeraufgabe**; Executor bereitet nur eine Liste der Prüfpunkte vor: Kachelklick, Kontextmenü, `Strg+Taste`, Banner/Rahmen/Dimmung im dunklen Theme, Fortschritt 1/n, Entfernen Copy und Move, Leerzustand, `Strg+Z`. Ergebnis im Progress log vermerken, nicht selbst beurteilen.
  Test: Prüfliste im Progress log.

## Risks and open questions

- BLOCKING: Vorgängerpläne (`slot-view-requirements.md`, `slot-view-core.md`, `zoom-fix-und-toolbar-ui.md`) müssen abgeschlossen sein.
- Ist die Slot-Leiste kein einzelnes Widget je Kachel (Schritt 1 klärt das), anhalten und dem Nutzer den Umbau (Kosten) schildern, bevor `slot_tile.py` entsteht.
- `Strg+<Taste>` kann je nach Betriebssystem/Layout vom System abgefangen werden (z. B. `Strg+W` schließt in manchen Umgebungen das Fenster; in dieser Anwendung wird es nicht gebunden). Plattformtest manuell, besonders macOS (Cmd).
- `Esc` verlässt nur, wenn kein modaler Dialog offen ist und kein Textfeld Fokus hat (FR-084).
- Kontrast der gedimmten Kacheln ist bewusst unter 4,5:1 (SRS FR-153/NFR-022); aktive Elemente nicht.
- Weitere Aktionen (Kopieren/Verschieben in andere Ordner) sind ausdrücklich nicht Teil dieses Plans; das Kontextmenü ist dafür erweiterbar vorgesehen.

## Done when

- [ ] Ansicht öffnen/verlassen/wechseln funktioniert per Klick, Kontextmenü, `Strg+Slot-Taste` und `Esc`; Tests aus Schritt 3, 5, 7, 9 grün.
- [ ] In der Ansicht beziehen sich Bild, Name, „k von n“, Zähler, Fortschrittsbalken und Bilderpanel nur auf die Ordnerbilder; Sterne bleiben global.
- [ ] Banner, Rahmen, aktive Kachel und gedimmte übrige Kacheln machen die Ansicht klar erkennbar; die obere Leiste ist unverändert.
- [ ] Entfernen aus Copy- und Move-Slots funktioniert, Fehlerfälle ändern keine Dateien.
- [ ] `QT_QPA_PLATFORM=offscreen uv run pytest -q`, `uv run ruff check src tests`, `uv run ruff format --check`, `uv run pyright` fehlerfrei.

## Progress log

