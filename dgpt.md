# Projektanweisung VueChoixGarde (dgpt.md)

## Handoff und Requirements pflegen (verbindlich für jeden Agenten)

1. **Zu Beginn jeder Arbeit** `.deutschlandgpt/handoff.md` lesen. Bei großen Dateien gezielt lesen: zuerst Kopfzeile, Abschnitt „Empfohlene nächste Schritte“ und den letzten Abschnitt (aktueller Stand); Details nur, soweit die Aufgabe sie braucht.
2. **Nach jeder Änderung an Code, Tests, `docs/requirements.md` oder Plänen** `.deutschlandgpt/handoff.md` im selben Arbeitsgang aktualisieren, bevor die Aufgabe als erledigt gemeldet wird: erreichte Ergebnisse, getroffene Entscheidungen, offene Fragen/Risiken, nächste konkrete Schritte, betroffene Dateien. Vorhandene Informationen bewahren, nichts erfinden, nichts ohne Grund entfernen; nicht verifizierte Aussagen als „nicht verifiziert“ kennzeichnen.
3. **Requirements sind die Ground Truth** (`docs/requirements.md`). Verhalten zuerst dort ändern (nur nach Freigabe des Nutzers), dann im Code. Weicht der Code von der SRS ab, im Handoff vermerken und dem Nutzer melden, nicht stillschweigend anpassen.
4. **Pläne** liegen in `.deutschlandgpt/plans/`. Beim Ausführen eines Plans (Skill `plan-execute`) zusätzlich das Progress log des Plans führen. Der Handoff verweist nur auf Pläne und deren Status (Tabelle in Abschnitt 19), er kopiert sie nicht.
5. Ist die Datei nicht beschreibbar, ausdrücklich sagen und einen fertigen Aktualisierungsvorschlag ausgeben.
6. Am Ende jeder Antwort, die Dateien geändert hat, in einem Satz bestätigen, was im Handoff ergänzt wurde.

## Arbeitsweise

- Kontext sparen: nur lesen, was die Aufgabe braucht; große Dateien (`src/vuechoixgarde/ui/main_window.py`, `src/vuechoixgarde/app/service.py`, `docs/requirements.md`) gezielt per `searchFiles` und `readFile` mit `offset`/`limit` lesen.
- Code und Kommentare in British English; Kommunikation mit dem Nutzer auf Deutsch.
- Tests: `QT_QPA_PLATFORM=offscreen uv run pytest -q`; Lint: `uv run ruff check src tests`, `uv run ruff format --check`, `uv run pyright`.
- Änderungen an Code oder Requirements erst nach ausdrücklicher Freigabe des Nutzers, sofern ein Plan nichts anderes festlegt.
