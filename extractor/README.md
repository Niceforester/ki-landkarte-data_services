# Extractor für Mitteldeutsche KI-Landkarte

## Ausführen

- `python -m extractor.extractor`

Optionale Übergabe einer `json`-Datei:
- `python -m extractor.extractor --file extractor/tests/assets/crawlresult_kupper_imprint.json`

Dem Extractor wird ein [`CrawlResult`](https://gitlab.dit.htwk-leipzig.de/ki-landkarte/doc/-/blob/main/Implementierung/Architektur.adoc?ref_type=heads#user-content-crawlresult) übergeben, welche vom Crawler erzeugt wird.
Dieses wird als JSON-Datei übergeben.


### Docker

Bauen des Images:
- `docker build -f extractor/Dockerfile -t extractor .`
- 
Starten des Containers:
- `docker run --rm --network=ds extractor`

Optionale Übergabe einer `json`-Datei:
- `docker run --rm --network=ds extractor --file extractor/tests/assets/crawlresult_kupper_imprint.json`

### Tips: 

- Eingaben nach `--file` müssen relativ angegeben werden. 
- Beispiel:
  - Wenn `tests/assets/data.json` verwendet werden soll, im Container `extractor/tests/assets/data.json` angeben.
 - sudo wird ggf. benötigt, um den Dockercontainer zu starten
