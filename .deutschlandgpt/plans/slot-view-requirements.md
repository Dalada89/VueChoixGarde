# Plan: SRS v0.9 – Ordneransicht (Slot View), Zoom-Detail und Toolbar-Anpassungen

Empfohlene Ausführung: Strong-Stufe (vom Planer selbst), nach ausdrücklicher Freigabe durch den Nutzer. Dieser Plan ändert **nur** `docs/requirements.md` und legt `docs/adr/0004-slot-view-and-move-back.md` an. Kein Code, keine Tests.

## Goal

`docs/requirements.md` wird Version 0.9 und beschreibt als Ground Truth die geplante Ordneransicht (neuer Abschnitt 5.14), die Zurückverschieben-Ausnahme, die Zoom-Detail-Garantie und die UI-Änderungen. Alle betroffenen Anforderungen, das Glossar, die Akzeptanzkriterien und die Testanforderungen bleiben widerspruchsfrei.

## Context and constraints

- Datei: `docs/requirements.md` (390 Zeilen, Englisch; Abschnittsanfänge: 2 Glossar Zeile 23, 3.1 Zeile 56, 3.2 Zeile 72, 5.2 Zeile 115, 5.7 Zeile 195, 5.8 Zeile 208, 5.11 Zeile 252, 5.12 Zeile 263, 5.13 Zeile 271, 6.1 Zeile 283, 6.3 Zeile 310, 7 Zeile 331, 8 Zeile 367, 9 Zeile 375, 10 Zeile 379). Per `searchFiles` nach `^#{1,3} ` mit `glob: requirements.md` und `path: docs` prüfen, falls Zeilen abweichen.
- ADR-Vorbild: `docs/adr/0003-move-mode-as-limited-exception.md` (Format: Status, Context, Options considered, Decision, Consequences, Reversibility).
- Stil: Englisch, jede Anforderung hat eine eindeutige ID und wird nur einmal formuliert; andere Stellen verweisen per ID. Priorität MUST/SHOULD/COULD wie in 1.2.
- Dateien nur gezielt mit `readFile` (`offset`/`limit`) lesen, nie die ganze SRS (63 KB).
- Der Nutzer hat vorab freigegeben: Entscheidungen 1–14 aus `.deutschlandgpt/plans/plan-3744764a.md` (Abschnitt „Entscheidungen“). Abweichungen davon nicht eigenmächtig einführen, sondern nachfragen.
- Run checks with: `uv run pytest tests/unit/test_i18n_catalogs.py -q` ist hier nicht nötig. Prüfung erfolgt manuell per `searchFiles` (siehe Schritt 7).
- Must not change: bestehende FR/NFR-IDs (keine Umnummerierung), Inhalte der Abschnitte 5.1, 5.3–5.6, 5.9, 5.10, 6.2, 6.4, 6.5 außer wo unten genannt. Neue IDs: FR-150 bis FR-158 (frei; bisher höchste ist FR-146), Akzeptanzkriterien 32–36.

## Schritte

- [x] **Step 1: Betroffene Anforderungen gegen den Code prüfen (Abgleich, nur lesen)**
  Files: `docs/requirements.md` (FR-028, FR-029, FR-082–FR-084, FR-087, FR-124, FR-125, FR-130–FR-134, FR-140–FR-146, NFR-001, NFR-021, NFR-022), `src/vuechoixgarde/ui/main_window.py` (`keyPressEvent` ab ca. Zeile 1279, `_apply_view` ab 677), `src/vuechoixgarde/ui/image_view.py`, `src/vuechoixgarde/ui/keyboard.py`, `src/vuechoixgarde/ui/image_list.py`.
  Change: Für jede genannte Anforderung kurz notieren, ob der Code sie erfüllt. Bekannte Abweichung: Das Ersetzen durch das Volllauflösungsbild ändert die Anzeigegröße (Bug, wird in `zoom-fix-und-toolbar-ui.md` behoben; die SRS bekommt in FR-145 die Garantie). Weitere Abweichungen **nicht ändern**, sondern am Ende dem Nutzer melden.
  Test: Ergebnisliste „Abweichungen“ liegt im Progress log.
- [x] **Step 2: Kopfzeile, Glossar, Scope**
  Files: `docs/requirements.md`
  Change:
  - Kopf: `**Version:** 0.9`.
  - Glossar (alphabetisch einsortieren): **Active image list** – die Liste, auf die sich Anzeige, Navigation, Fortschritt, Zähler und Bilderpanel gerade beziehen: im Hauptmodus die Image list, in der Ordneransicht die Liste der Ordneransicht. **Slot view** – Anzeigemodus, in dem nur die Bilder des Zielordners eines Slots gezeigt werden (Abschnitt 5.14). **Image list**: Satz ergänzen „The image list is the list of the main view; the slot view has its own list (FR-150).“ **Image panel**: „lists the active image list“. **Selection count** nicht als neuer Begriff.
  - 3.1 In scope: Zeile ergänzen „Slot view showing only the images of one slot's destination folder, with removal from that folder (Section 5.14).“
  - 3.2 Out of scope: bei „Renaming, modifying or deleting files in the source folder“ ergänzen, dass Move-Slots und das Zurückverschieben aus der Ordneransicht (FR-156) die einzigen Ausnahmen sind; Zeile ergänzen „Copying or moving images between destination folders from within the slot view.“
  Test: `searchFiles` nach `Slot view` in `docs/requirements.md` liefert Glossar, 3.1, 3.2.
- [x] **Step 3: Bestehende Anforderungen anpassen (5.2, 5.7, 5.8, 5.11, 5.12, 5.13)**
  Files: `docs/requirements.md`
  Change (jeweils nur die genannte Anforderung, Wortlaut sinngemäß, Englisch):
  - FR-028 Progress: „position and total of the **active** image list; the bar advances by one step per image of the active list.“
  - FR-029 Selection count: „SHOULD show how many images of the image list are selected in at least one destination. In the slot view it shows the number of images of the slot view (FR-152).“ (kein neuer Zähler).
  - FR-082: Satz ergänzen „`Ctrl` plus a slot key is not a slot action but opens the slot view (FR-151).“ Der Satz „Key presses with … Ctrl … MUST NOT trigger a slot“ bleibt gültig, weil damit keine Slot-Aktion gemeint ist; deshalb Wortlaut präzisieren: „MUST NOT trigger a slot action“.
  - FR-083 Fixed keys: ergänzen „`Esc` also leaves the slot view (FR-151)“ und „`Ctrl+<slot key>` opens or leaves the slot view; the fixed combinations `Ctrl+Z`, `Ctrl+O`, `Ctrl+0` and `Ctrl+,` take precedence over a slot with that key.“
  - FR-084: unverändert gültig, nur Verweis „(also for `Ctrl+<slot key>`)“.
  - FR-086 Help: ergänzen, dass die Hilfe die Ordneransicht erklärt (Öffnen per Klick, Kontextmenü und `Ctrl+<slot key>`, Verlassen mit `Esc`, Entfernen mit der Slot-Taste, Zurückverschieben bei Move-Slots).
  - FR-087 Slot bar: ergänzen „Each slot tile can be clicked with the left mouse button to open or leave its slot view and offers a context menu on the right mouse button (FR-151). The tiles of inactive slots are dimmed in the slot view (FR-153).“
  - FR-124 Undo: Satz ergänzen „`Ctrl+Z` also works in the slot view; afterwards the active image list is updated. Removals made in the slot view (FR-155, FR-156) are recorded on the same session undo stack, in order with moves, and are undone by `Ctrl+Z`: a returned image is moved back into the Move slot's destination folder, a removed verified managed copy is copied again; the restored image becomes the current image of the slot view. The removal of a modified managed copy is not undoable.“
  - FR-125: ergänzen „Returning a moved file to the source folder through the slot view (FR-156) is a move, not a deletion.“
  - FR-130 Image panel: „lists the filenames of the active image list“.
  - FR-131 Show and hide: „visible control“ präzisieren: „The control is the last (rightmost) element of the top bar; its icon is a triangle pointing left while the panel is collapsed and pointing right while it is expanded.“
  - FR-134: ergänzen „The stars always refer to all Copy slots, also in the slot view.“
  - FR-144 Reset: Liste ergänzen „opening or leaving the slot view“.
  - FR-145 Detail: Satz ergänzen „Replacing the displayed image by a version with more detail MUST NOT change the displayed size, the zoom level or the pan position; zooming out MUST always return exactly to the fit view (100 %).“
  Test: `searchFiles` nach `slot view` (case-insensitive) zeigt FR-029, FR-082, FR-083, FR-086, FR-087, FR-124, FR-125, FR-144 und die neuen FR; FR-145 enthält „MUST NOT change the displayed size“.
- [x] **Step 4: Neuer Abschnitt 5.14 „Slot View“ (nach 5.13, vor Abschnitt 6)**
  Files: `docs/requirements.md`
  Change: Abschnitt `### 5.14 Slot View` mit folgenden Anforderungen einfügen (Wortlaut Englisch, sinngemäß):
  - **FR-150 — Slot view (MUST):** The slot view shows only the images of one slot's destination folder. For a Copy slot these are the images of the image list that have a verified managed copy in the destination folder. For a Move slot these are all supported images (FR-004, FR-005 apply, subfolders are not scanned) directly in the destination folder, determined from the file system, also after a restart. A slot without destination name, with a missing or faulty destination folder (FR-038) or without images cannot be opened; a brief message states the reason. The slot view is never stored; the application starts in the main view, and opening another source folder leaves the slot view.
  - **FR-151 — Open and leave (MUST):** Users MUST be able to open the slot view of a slot with a left click on its tile in the slot bar, with `Ctrl` plus its slot key (physical position, FR-081) and with the entry “Show only this folder” of the tile's context menu (right mouse button). The same three ways, the key `Esc` and a click on the active tile leave it (context menu entry “Leave folder view”). Opening another slot while a slot view is active switches directly to that slot view. No control is added to the top bar. If the current image of the main view is in the new list it stays current, otherwise the first image becomes current; on leaving, the image that was current in the main view becomes current again (FR-007 applies if it no longer exists). The zoom is reset (FR-144). `Ctrl+Z`, `Ctrl+O`, `Ctrl+0`, `Ctrl+,` keep their meaning (FR-083); a slot on one of these keys is reachable by click or context menu.
  - **FR-152 — Display in the slot view (MUST):** Current image, filename, progress text and bar (FR-028), selection count (FR-029) and image panel (FR-130) refer to the list of the slot view. The count shows the number of images in the slot view. Navigation, boundaries (FR-025), sort direction (FR-009), refresh (FR-007), zoom and fast navigation (FR-026, NFR-015) work as in the main view. The stars of the image panel (FR-134) still show the selections in all Copy slots.
  - **FR-153 — Recognisability (MUST):** In the slot view a banner between the top bar and the image area MUST show, as text, the slot key, the destination name, the number of images and the hint for leaving and removing. The banner and the frame around the image area use the slot color; the active slot tile is emphasised and all other tiles are dimmed. The window background is not tinted. The banner and the frame MUST NOT cover the image area (FR-072) and MUST NOT rely on color alone (NFR-021). Dimmed tiles are inactive elements and are exempt from NFR-022.
  - **FR-154 — Allowed actions (MUST):** In the slot view only the unmodified key of the active slot acts on the current image (FR-155, FR-156). The keys of other slots do not act and give brief feedback. Copying or moving to other destination folders is not available in the slot view. Navigation, zoom, `F1`, `F2`, `F5`, sorting, `Ctrl+Z` and the settings keep working. FR-051 and FR-052 apply.
  - **FR-155 — Remove from a Copy slot (MUST):** The slot key of the active Copy slot removes the verified managed copy of the current image and of its sidecar files from the destination folder with the toggle-off behavior of FR-048 to FR-050 (including the confirmation for modified managed copies with “Cancel” preselected, FR-049). The source files stay unchanged. The removal of a verified managed copy is recorded for undo (FR-124); the removal of a modified managed copy is not.
  - **FR-156 — Remove from a Move slot (MUST):** The slot key of the active Move slot moves the current image and its sidecar files back to the source folder under their original filenames, as a unit and without overwriting (procedure as undo, FR-124). Sidecar files that also belong to another image remaining in the destination folder stay there; a sidecar file whose name already exists byte-identically in the source folder is removed from the destination folder instead of moved. If an original name in the source folder is occupied by a different file, a moved file no longer exists or changed during the operation, nothing is changed and an error is shown (FR-090). The restored image is inserted into the image list at its sorted position (FR-124), no confirmation is asked and no sound plays. The operation is logged (FR-091) and, because it is derived from the file system, also works for images moved in an earlier session. The return is recorded for undo (FR-124): `Ctrl+Z` moves the image and the moved sidecar files back into the destination folder, never overwriting.
  - **FR-157 — After removal (MUST):** After a successful removal the next image of the slot view becomes current (at the end of the list: the previous one) with brief feedback in the slot color (FR-056). If no image remains, the slot view stays open with an empty-state message and the hint to leave with `Esc` (FR-006 applies to navigation and slot actions). A failed removal leaves the current image unchanged (FR-058).
  - **FR-158 — Concurrency (MUST):** Opening, switching, leaving and removal are subject to FR-051 (one file operation at a time). While an operation is running the slot bar ignores clicks with brief feedback.
  Test: `searchFiles` nach `FR-15[0-8]` zeigt jede ID genau einmal als Definition (`**FR-15x —`).
- [x] **Step 5: Nicht-funktionale Anforderungen**
  Files: `docs/requirements.md` (6.1, 6.3)
  Change:
  - NFR-001 Tabelle, Zeile „Source folder“: ergänzen „restore an image and its sidecar files from a Move slot's destination folder through the slot view (FR-156)“; Zeile „Destination folder“: ergänzen „move files back to the source folder through the slot view (FR-156)“; der anschließende Fließtext: „moved only by a Move slot (FR-121), its undo (FR-124) or its removal in the slot view (FR-156)“.
  - NFR-003: ergänzen „Moved files are never deleted by the application (FR-125); returning them is a move (FR-156).“
  - NFR-021: ergänzen „This includes the banner and the active slot tile of the slot view (FR-153).“
  - NFR-022: ergänzen „Inactive, dimmed elements (FR-153) and disabled controls are exempt.“
  Test: `searchFiles` nach `FR-156` zeigt Treffer in 5.14, NFR-001, NFR-003, FR-124, FR-125.
- [x] **Step 6: Akzeptanzkriterien, Testanforderungen, Open Decisions, Change History**
  Files: `docs/requirements.md` (Abschnitte 7–10)
  Change:
  - Abschnitt 7: Kriterium 29 ergänzen („shows the active image list“) und Kriterium 30 um „zooming out returns exactly to 100 % after a higher-resolution replacement (FR-145)“. Neue Kriterien: **32** Left click on a slot tile, `Ctrl`+slot key and the context menu open the slot view; `Esc`, a click on the active tile and the context menu leave it; the main image is current again afterwards (FR-151). **33** In the slot view progress, counter, image panel and image names refer only to the slot's images, the progress bar advances by 1/n per image, the stars still show all Copy slots (FR-152). **34** The slot view is recognisable by banner, frame and dimmed tiles without a tinted window background; no control was added to the top bar (FR-153). **35** The slot key of the active Copy slot removes the verified copy (confirmation for modified copies), the slot key of the active Move slot moves the image and its sidecar files back, nothing changes on a conflict, keys of other slots do nothing (FR-154–FR-157). **36** `Ctrl+Z` works in the slot view and the list is updated; a removal from a Copy or Move slot made in the slot view is undone by `Ctrl+Z` and the restored image is current again; the removal of a modified copy is not undoable (FR-124, FR-155, FR-156).
  - Abschnitt 8: Absatz „**Additional tests (version 0.9):**“ ergänzen: slot-view lists for Copy and Move slots (also after restart), empty and faulty destinations, switching between slot views, restoring the main image, navigation/progress/counter/stars in the slot view, removal from Copy slots incl. modified copy confirmation, return from Move slots incl. occupied name, missing file, changed file, shared sidecars, sidecar already in source, undo of removals from Copy and Move slots (order with ordinary move undo entries, conflicts, modified copy not undoable), `Ctrl+<slot key>` precedence of `Ctrl+Z/O/0/,`, undo within the slot view, zoom return to 100 % after full-resolution replacement, rightmost image-panel control with direction icons, wide progress bar. Manuelle Tests: `Ctrl+<slot key>` auf allen Plattformen (macOS: Cmd).
  - Abschnitt 9: unverändert „no open decisions“ (falls Schritt 1 offene Abweichungen ergibt, hier eintragen und den Nutzer fragen).
  - Abschnitt 10: Tabellenzeilen so sortieren, dass 0.7 vor 0.8 steht, dann neue Zeile `| 0.9 | <Datum des Ausführungstags> | Slot view (Section 5.14, FR-150–FR-158): view of one slot's destination folder, removal from Copy and Move slots, return of moved images; Ctrl+slot key, tile click and context menu; active image list for progress, count and image panel (FR-028, FR-029, FR-130); FR-082–FR-087, FR-124, FR-125, FR-131, FR-134, FR-144, FR-145, NFR-001, NFR-003, NFR-021, NFR-022, scope, glossary, acceptance criteria 29, 30, 32–36 and test requirements adjusted. See ADR 0004. |`.
  Test: `searchFiles` nach `^\| 0\.[0-9] ` zeigt 0.1 bis 0.9 in aufsteigender Reihenfolge.
- [x] **Step 7: ADR 0004**
  Files: `docs/adr/0004-slot-view-and-move-back.md` (neu), Vorbild `docs/adr/0003-move-mode-as-limited-exception.md`
  Change: ADR schreiben. Context: Nutzer will nach dem Sortieren die Auswahl je Ordner ansehen und Bilder wieder herausnehmen. Options: (1) nur Ansicht, Entfernen von Hand im Dateimanager; (2) Ansicht mit Entfernen, bei Move-Slots durch Zurückverschieben (gewählt); (3) Ansicht mit Entfernen plus Kopieren/Verschieben in andere Ordner (später). Decision: Option 2 (FR-150–FR-158), Ausnahme in NFR-001. Consequences: Entfernen aus der Ansicht ist per Undo (Sitzung) umkehrbar; das Zurückverschieben ist nicht journalisiert (Rollback nur innerhalb der Operation, wie Undo; Journal/Crash-Recovery ist ein Folgethema), Sidecar-Regeln sind bewusst einfach gehalten (Folgethema: neuere Version gewinnt bei abweichenden Sidecars), Daten werden aus dem Dateisystem abgeleitet; manueller Tastaturtest auf macOS. Reversibility: FR-156 und NFR-001-Zeile entfernen, Ansicht bleibt nur lesend. Status: Accepted with requirements version 0.9 (product owner confirmed).
  Test: Datei existiert; `searchFiles` nach `ADR 0004` in `docs/requirements.md` zeigt Verweise (Change History).
- [x] **Step 8: Konsistenzprüfung und Rückmeldung**
  Files: `docs/requirements.md`
  Change: Per `searchFiles` prüfen: (a) jede neue ID kommt als Definition genau einmal vor; (b) alle Querverweise `FR-15x` zeigen auf existierende IDs; (c) keine zweite Definition von „Slot view“ im Glossar; (d) Kopfzeile Version 0.9. Dem Nutzer melden: Liste aus Schritt 1 (Abweichungen Code gegen SRS), offene Fragen, und dass Pläne `slot-view-core.md` und `slot-view-ui.md` jetzt ausführbar sind.
  Test: Ergebnis der vier Prüfungen im Progress log.

## Risks and open questions

- BLOCKING: Ausführung erst nach ausdrücklicher Freigabe des Nutzers (Projektanweisung des Nutzers: erst Freigabe, dann Änderung).
- Bestätigt vom Nutzer (2026-12-18): `Strg+Z` stellt in der Ordneransicht entfernte Bilder wieder her (Copy: erneut kopieren; Move: zurück in den Zielordner). Sidecar-Regeln von FR-156 gelten als einfacher erster Stand; ein Folgethema ist „die neuere Version gewinnt“ bei abweichenden Sidecars (nicht Teil dieses Plans).
- Folgethema (nicht in diesem Plan): Journal/Crash-Recovery für das Zurückverschieben und dessen Undo; in ADR 0004 als Konsequenz vermerken.
- Ein vollständiger Abgleich der ganzen SRS mit dem Code ist **nicht** Teil dieses Plans (Kontextkosten); Abweichungen außerhalb der genannten FR werden höchstens gemeldet.
- Bekannte Textlücke in der SRS: Die Änderungshistorie hat 0.8 vor 0.7; wird in Schritt 6 korrigiert.

## Done when

- [x] `docs/requirements.md` hat Version 0.9, Abschnitt 5.14 (FR-150–FR-158), Akzeptanzkriterien 32–36 und die Änderungen aus Schritt 2–6.
- [x] `docs/adr/0004-slot-view-and-move-back.md` existiert.
- [x] Die vier Prüfungen aus Schritt 8 sind grün; die Abweichungsliste aus Schritt 1 ist dem Nutzer gemeldet.
- [x] Es wurde kein Code geändert (nur `docs/requirements.md`, neue ADR, dieser Plan).

## Progress log

- 2026-12-18 Step 1: done. Abweichungen: (a) FR-145 war im Code verletzt; der Fix aus `zoom-fix-und-toolbar-ui.md` (`ImageView.displayed_rect`) liegt bereits im Arbeitsbaum. (b) FR-131 (Button rechts mit Dreieck-Icon) ist im Code noch nicht umgesetzt (`image_list_button` steht noch hinter `open_button`, Tooltip nur „F2“); kommt mit demselben Plan. (c) `Esc` wird nur von Dialogen behandelt, `main_window.keyPressEvent` kennt es nicht; kommt mit `slot-view-ui.md`. Keine weiteren Abweichungen im geprüften Umfang.
- 2026-12-18 Step 2–6: done. Deviation: FR-124 und FR-155/156/NFR-001/NFR-003, Akzeptanzkriterium 36 und ADR gemäß der vom Nutzer bestätigten Undo-Entscheidung (Entfernen aus der Ansicht ist per `Strg+Z` umkehrbar) formuliert, wie im Plan nach der Planänderung vom 2026-12-18 vorgesehen. FR-124-Satz „Undo does not apply to Copy slots“ präzisiert (nur Toggle in der Hauptansicht). Zusätzlich Scope 3.2 (Undo-Satz) angepasst.
- 2026-12-18 Step 7: done.
- 2026-12-18 Step 8: done. Prüfungen: FR-150–FR-158 je einmal definiert; Querverweise verweisen auf vorhandene IDs; „Slot view“ einmal im Glossar; Kopfzeile 0.9; Change History 0.1–0.9 aufsteigend.

