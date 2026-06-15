# Claude Code — Projektregeln: claude-chatbot

## Sprache & Kommentare
- Schreibe alle Kommentare im Code auf Deutsch
- Kommentiere JEDE nicht-triviale Zeile — erkläre das Warum, nicht nur das Was
- Bei Funktionen: erkläre den Zweck, die Parameter und was zurückgegeben wird
- Stil: # Kurze Erklärung was diese Zeile tut und warum

## Code-Qualität
- Nutze immer Type Hints für Parameter und Rückgabewerte (->)
- Nutze async/await konsequent — kein sync Code für I/O-Operationen
- Pydantic für Datenvalidierung bevorzugen gegenüber rohen Dicts
- Fehlerbehandlung immer mit spezifischen Exceptions, nie nur except Exception

## Testing
- Für jeden neuen Feature-Code direkt einen pytest Test schreiben
- API-Calls immer mocken — keine echten Calls in Tests
- Testdatei: tests/test_<modulname>.py

## Projektstruktur
- Kein Code direkt in main() der nicht zur Steuerung gehört — in Funktionen auslagern
- .env Datei niemals in Git — nur .env.example

## Python Version
- Python 3.11+, moderne Syntax bevorzugen (match/case, walrus :=, list[dict])
