# Extractor für Mitteldeutsche KI-Landkarte

## Ausführen

Dem Extractor wird ein [`CrawlResult`](https://gitlab.dit.htwk-leipzig.de/ki-landkarte/doc/-/blob/main/Implementierung/Architektur.adoc?ref_type=heads#user-content-crawlresult) übergeben, welche vom Crawler erzeugt wird.
Dieses wird als JSON-Datei übergeben.

Aufruf des Extractors mit Testdaten als Eingabe:
- `python -m extractor.extractor --file extractor/tests/assets/crawlresult_kupper_imprint.json`

### Docker

Das Docker-Image wird aus dem Projektverzeichnis erstellt:
- `docker build -f extractor/Dockerfile -t extractor .`

Ausführen mit Eingabe
- `docker run --rm --network=ds extractor --file extractor/tests/assets/crawlresult_kupper_imprint.json`

### Tips: 

- Eingaben nach `--file` müssen relativ angegeben werden. 
- Beispiel:
  - Wenn `tests/assets/data.json` verwendet werden soll, im Container `extractor/tests/assets/data.json` angeben.
 - sudo wird ggf. benötigt, um den Dockercontainer zu starten
