# Plan: Zoom-Rückweg reparieren, Panel-Button nach rechts, längerer Fortschrittsbalken

Empfohlene Ausführung: Skill `plan-execute`, Economy-Stufe, neue Sitzung. Unabhängig von `slot-view-*`; kann sofort laufen (keine Requirement-Änderung nötig, FR-020/FR-140/FR-145 und FR-131 decken den Bug ab; die SRS-Ergänzungen kommen mit `slot-view-requirements.md`).

## Goal

1. Nach dem Hineinzoomen (auch über die Schwelle, ab der das Bild in voller Auflösung nachgeladen wird) lässt sich mit dem Mausrad und `-` immer exakt bis zur fensterfüllenden Ansicht (Zoom 1,0) zurückzoomen; darunter wird nicht gezoomt.
2. Der Button für das Bilderpanel steht ganz rechts in der oberen Leiste und zeigt ein Dreieck (Spitze links = ausklappen, Spitze rechts = einklappen); der Fortschrittsbalken ist deutlich länger (Ziel 50–60 % der Fensterbreite).

## Context and constraints

- Ursache des Bugs (analysiert, nicht per Lauf bestätigt): `ImageView.set_full_resolution_image` (`src/vuechoixgarde/ui/image_view.py:49`) tauscht `self._image` gegen das große Bild, `_fit_image_size` bleibt die kleine Dekodiergröße. `paintEvent` (Zeile ca. 106) und `_clamp_offset` (Zeile ca. 90) multiplizieren aber `self._image.width()/height()` mit `_fit_scale() * zoom`. Dadurch ist das Bild nach dem Tausch um den Faktor (Volllauflösung / Fit-Dekodierung) zu groß, und bei Zoom 1,0 füllt es das Fenster nicht mehr. Der Tausch wird in `src/vuechoixgarde/ui/main_window.py:_on_zoom_changed` (ca. Zeile 934) ab Zoomfaktor > 1,5 ausgelöst.
- Relevante Dateien: `src/vuechoixgarde/ui/image_view.py`, `src/vuechoixgarde/ui/zoom.py` (`ZoomState`, `MIN_SCALE = 1.0`, `MAX_SCALE = 8.0`; unverändert lassen), `src/vuechoixgarde/ui/main_window.py` (`_build_ui` ab Zeile 211, Info-Zeile ca. 246–268, `_toggle_image_list` Zeile 393, `_retranslate` Zeile 347), `src/vuechoixgarde/i18n/de.json|en.json|fr.json`, Tests `tests/ui/test_keyboard.py` (Zoomtests ab Zeile 251), `tests/ui/test_main_window.py` (Panel-Test um Zeile 469, Wheel-Test um Zeile 81, Zoomtest um Zeile 532), `tests/unit/test_i18n_catalogs.py`, `tests/unit/test_ui_texts_style.py`.
- Konventionen: Code und Kommentare in British English; starke Typisierung; UI-Texte nur über `text("key")` und die drei JSON-Kataloge (gleiche Schlüssel und Platzhalter in de/en/fr); keine neuen Abhängigkeiten.
- Lesen: nur die genannten Bereiche (`readFile` mit `offset`/`limit`); `main_window.py` nie komplett lesen.
- Tests: `QT_QPA_PLATFORM=offscreen uv run pytest <pfad> -q`; Gesamtlauf `QT_QPA_PLATFORM=offscreen uv run pytest -q`; Lint `uv run ruff check src tests`, `uv run ruff format --check`, `uv run pyright`.
- Must not change: Zoom-Grenzen (1,0 bis 8,0), Wheel-Faktoren 1,25/0,8, Schwelle 1,5 in `_on_zoom_changed`, Dekodier-Logik, SRS, andere Buttons der oberen Leiste (Reihenfolge der übrigen bleibt).
- Bei Unklarheit oder wenn eine Annahme dieses Plans nicht stimmt: anhalten und nachfragen, nicht improvisieren.

## Steps

- [x] **Step 1: Roter Test für den Zoom-Rückweg**
  Files: `tests/ui/test_keyboard.py` (nach `test_high_resolution_image_replacement_preserves_zoom_fit_and_offset`, Zeile ca. 251)
  Change: Neuen Test schreiben, der **nicht** `_fit_scale()`, sondern die tatsächlich gezeichnete Bildfläche prüft. Dafür eine kleine öffentliche Methode `ImageView.displayed_rect() -> QRectF` verwenden, die in Schritt 2 entsteht (der Test schlägt zuerst wegen `AttributeError` fehl; das ist erlaubt). Ablauf: `ImageView()` mit Größe 320×240; `set_image(QImage(640, 480, ...))`; `fit = view.displayed_rect()`; mehrmals `zoom_by(1.25)` bis Skala > 1,5; `set_full_resolution_image(QImage(2560, 1920, ...))`; dann `zoom_by(0.8)` bis Skala 1,0 (Schleife, höchstens 20 Durchläufe); erwartet: `displayed_rect()` entspricht `fit` (Größe und Mittelpunkt, Toleranz 0,5 px) und `zoom_state.scale == 1.0`. Zweiter Test: gleiche Sequenz mit Mausrad (`QWheelEvent` wie in `tests/ui/test_main_window.py` um Zeile 81) und einem Hochformatbild (480×640 → 1920×2560). Dritter Test: `zoom_by(0.8)` bei Skala 1,0 ändert nichts (kein Zoom unter Fit).
  Test: `QT_QPA_PLATFORM=offscreen uv run pytest tests/ui/test_keyboard.py -q -k "zoom"` -> die neuen Tests schlagen aus dem erwarteten Grund fehl (Methode fehlt bzw. falsche Größe), alle anderen laufen.
- [x] **Step 2: Fix in `ImageView`**
  Files: `src/vuechoixgarde/ui/image_view.py`
  Change: Die Zeichen- und Klemmlogik rechnet mit der logischen Anzeigegröße `_fit_image_size` (Breite/Höhe der Fit-Dekodierung) statt mit `self._image.width()/height()`. Neue Methode `displayed_rect() -> QRectF`, die genau das Zielrechteck liefert, das `paintEvent` verwendet (Mittelpunkt `width()/2 + offset.x`, `height()/2 + offset.y`; Größe `fit_w * scale`, `fit_h * scale` mit `scale = _fit_scale() * zoom_state.scale`); `paintEvent` und `_clamp_offset` nutzen sie bzw. dieselbe Größenberechnung (kein doppelter Code). Das `QImage` liefert weiter nur die Pixel (`painter.drawImage(target, image)` skaliert). Ist `_fit_image_size` `None`, gilt wie bisher „kein Bild“. `ZoomState` bleibt unverändert.
  Test: `QT_QPA_PLATFORM=offscreen uv run pytest tests/ui/test_keyboard.py tests/ui/test_main_window.py tests/unit/test_zoom.py -q` -> grün (inklusive der Tests aus Schritt 1).
- [x] **Step 3: Test für Panel-Button-Position und Icon (zuerst)**
  Files: `tests/ui/test_main_window.py` (Test um Zeile 469 anpassen und neuen Test daneben), `tests/unit/test_i18n_catalogs.py` (nur lesen, wie Schlüssel geprüft werden)
  Change: Tests: (a) `window.image_list_button` ist das letzte Widget im Layout der oberen Leiste (nach `help_button`; per `x()`-Vergleich der Geometrien nach `show()`: `image_list_button.x() > help_button.x()`); (b) Eigenschaft `image_list_button.property("panelExpanded")` ist `False` beim Start, `True` nach Klick, wieder `False` nach erneutem Klick und nach `F2`-Taste (Aufruf wie in den bestehenden F2-Tests dieser Datei); (c) das Icon unterscheidet sich zwischen den Zuständen (`icon().pixmap(16, 16).toImage()` ungleich); (d) Tooltip ist nicht mehr nur `"F2"`, sondern `text("image_list_toggle_tooltip")`. Test(s) schlagen fehl.
  Test: `QT_QPA_PLATFORM=offscreen uv run pytest tests/ui/test_main_window.py -q -k "image_list"` -> neue Tests rot aus dem erwarteten Grund.
- [x] **Step 4: Dreieck-Icon und Button ganz rechts**
  Files: `src/vuechoixgarde/ui/icons.py` (neu), `src/vuechoixgarde/ui/main_window.py`, `src/vuechoixgarde/i18n/de.json`, `en.json`, `fr.json`
  Change:
  - `ui/icons.py`: Funktion `triangle_icon(points_left: bool, color: QColor, size: int = 16) -> QIcon`, zeichnet mit `QPainter` auf einem transparenten `QPixmap` ein gefülltes gleichschenkliges Dreieck (Spitze links oder rechts, 2 px Rand). Keine Dateien, keine Ressourcen.
  - `main_window._build_ui`: `image_list_button` aus der Position nach `open_button` entfernen und nach `help_button` einfügen (letztes Element von `top`). Neue Methode `_sync_image_list_button(expanded: bool)`: setzt Icon (`triangle_icon(points_left=not expanded, color=palette-Textfarbe des Buttons)`), Eigenschaft `panelExpanded`, Tooltip `text("image_list_toggle_tooltip")` und Accessible Name (`text("image_list_toggle_accessible")`). Aufruf einmal beim Aufbau mit `False` und aus `self.image_list_dock.visibilityChanged` (Signal `visibilityChanged(bool)`), damit auch `F2` das Icon aktualisiert. `_retranslate` aktualisiert Tooltip/Accessible Name. Der Schlüssel `F2` im Tooltip bleibt als Teil des Textes (z. B. „Bilderliste ein-/ausblenden (F2)“).
  - Kataloge: `image_list_toggle_tooltip` und `image_list_toggle_accessible` in allen drei Sprachen (de „Bilderliste ein-/ausblenden (F2)“, en „Show or hide image list (F2)“, fr „Afficher ou masquer la liste des images (F2)“; Accessible Name gleicher Text ohne „(F2)“).
  Falls das Zeichnen des Icons unerwartet kompliziert wird (z. B. Plattformprobleme in Tests): anhalten, den bisherigen `SP_FileDialogListView`-Icon-Pfad zurückstellen und beim Nutzer nachfragen; nicht stundenlang weitertüfteln.
  Test: `QT_QPA_PLATFORM=offscreen uv run pytest tests/ui/test_main_window.py tests/unit/test_i18n_catalogs.py tests/unit/test_ui_texts_style.py -q` -> grün.
- [x] **Step 5: Test für die Breite der Fortschrittsanzeige (zuerst)**
  Files: `tests/ui/test_main_window.py`
  Change: Test mit dem vorhandenen Helfer `_open_two_image_window` (Zeile ca. 61): Fenster `resize(1100, 760)`, `show()`, `QApplication.processEvents()`; erwartet: `progress.width() >= 0.45 * window.width()` und `<= 0.65 * window.width()`; `filename_label.geometry().right() + 12 <= selected_label.geometry().left()` (ohne den Stern, der ausgeblendet sein kann) bzw. gegenüber dem ersten sichtbaren Label rechts davon; `progress_text` liegt links vom Balken und der Balken ist das letzte Element der Zeile.
  Test: `QT_QPA_PLATFORM=offscreen uv run pytest tests/ui/test_main_window.py -q -k "progress"` -> neuer Test rot (Breite 180).
- [x] **Step 6: Fortschrittszeile umbauen (einzeilig)**
  Files: `src/vuechoixgarde/ui/main_window.py` (Info-Zeile in `_build_ui`, ca. Zeilen 246–268)
  Change: `progress.setMaximumWidth(180)` entfernen; `progress.setMinimumWidth(240)`. In `info` Layout-Stretches über zwei Modulkonstanten festlegen (`_INFO_NAME_STRETCH = 2`, `_INFO_PROGRESS_STRETCH = 5`, mit Kommentar auf Englisch: „progress bar takes roughly 55 % of the row“); `info.addWidget(self.filename_label, _INFO_NAME_STRETCH)`, `info.addWidget(self.progress, _INFO_PROGRESS_STRETCH)`; Stern, `selected_label` und `progress_text` bleiben ohne Stretch. `info.setSpacing(16)`; zwischen `filename_label` und dem Rest ein vertikaler Trennstrich (`QFrame` mit `Shape.VLine`, `Shadow.Plain`, ObjectName `infoSeparator`). Die Konstanten sind der Stellknopf, falls der Nutzer die Breite anpassen will. Falls der Test aus Schritt 5 bei 1100 px nicht in 45–65 % landet: Konstanten anpassen (nur diese), nicht die Testgrenzen.
  Test: `QT_QPA_PLATFORM=offscreen uv run pytest tests/ui/test_main_window.py -q` -> grün.
- [x] **Step 7: Dokumentation und Gesamtlauf**
  Files: `CHANGELOG.md`, `docs/user-guide.md` (nur der Abschnitt zum Bilderpanel/Zoom, per `searchFiles` nach `F2` und `zoom` finden), `docs/manual-test-plan.md` (je ein Prüfpunkt: Zoom über 100 % hinein und wieder bis zur Fit-Ansicht heraus; Panel-Button rechts mit Dreieck; Fortschrittsbalken Breite)
  Change: Je ein kurzer Eintrag. Danach Gesamtlauf.
  Test: `QT_QPA_PLATFORM=offscreen uv run pytest -q`, `uv run ruff check src tests`, `uv run ruff format --check`, `uv run pyright` -> alle grün (erwartet: bisherige 382+ Tests bestehen, 1 Windows-Skip).

## Risks and open questions

- Die Fehlerursache wurde durch Code-Analyse gefunden; Schritt 1 belegt sie. Zeigt der rote Test aus Schritt 1 *kein* Fehlverhalten (nach Schritt 2 dennoch rot oder vorher schon grün), anhalten und nachfragen, nicht raten.
- Wenn das Volllauflösungsbild ein anderes Seitenverhältnis als das Fit-Bild hat (Rundung), wird es leicht gestreckt; Toleranz ≤ 1 px, nicht beheben.
- `QStyle`-Farben im dunklen Theme: das Dreieck nutzt die Textfarbe des Buttons; falls es auf dem Button schwer sichtbar ist (Kontrast < 4,5:1, NFR-022), Farbe `#E0E0E0` verwenden und melden.
- Die SRS-Ergänzungen (FR-131 Position/Icon, FR-145 Größengarantie) entstehen in `slot-view-requirements.md`; bis dahin weichen Code und SRS in diesen zwei Details ab (Code ist dann Vorreiter).
- None BLOCKING.

## Done when

- [x] Hinein- und wieder Herauszoomen (Rad und `+`/`-`) landet immer exakt in der fensterfüllenden Ansicht, auch nach dem Nachladen der vollen Auflösung; Tests aus Schritt 1 grün.
- [x] Panel-Button ist das letzte Element der oberen Leiste, Dreieck-Icon wechselt mit dem Zustand (auch bei `F2`).
- [x] Fortschrittsbalken liegt bei 1100 px Fensterbreite zwischen 45 % und 65 % der Breite; Dateiname und Zähler sind durch Abstand und Trennstrich getrennt.
- [x] Alle Tests, Ruff und Pyright laufen fehlerfrei (`QT_QPA_PLATFORM=offscreen uv run pytest -q`).

## Progress log
- 2026-12-18 Step 1: done
- 2026-12-18 Step 2: done
- 2026-12-18 Step 3: done
- 2026-12-18 Step 4: done
- 2026-12-18 Step 5: done
- 2026-12-18 Step 6: done
- 2026-12-18 Step 7: done — pytest: 526 passed, 1 Windows-spezifischer Skip; Ruff-Check/Format und Pyright (0 Fehler) grün.

