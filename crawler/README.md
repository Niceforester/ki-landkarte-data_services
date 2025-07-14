# Crawler für Mitteldeutsche KI-Landkarte

## Ausführen

- `python -m crawler.crawler`

Aufruf des Crawlers mit Testdaten als Eingabe:
- `python -m crawler.crawler --file crawler/input.json`

Aufruf mit Logging.info (Anzahl der URLs die verarbeitet werden):
- `python -m crawler.crawler --file crawler/input.json --log`

Dem Crawler wird eine Liste an Url's in Form einer JSON übergeben. Die Struktur der Datei folgt dabei diesem Schema:
```json
{
  "urls": [
    "str"
  ]
}
```

### Docker

Bauen des Images:
- `docker build -f crawler/Dockerfile -t crawler .`

Starten des Containers:
- `docker run --rm --network=ds crawler`

Optionale Übergabe einer `json`-Datei:
- `docker run --rm --network=ds crawler --file crawler/input.json`
