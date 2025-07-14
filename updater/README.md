# Updater für Mitteldeutsche KI-Landkarte

## Ausführen

- `python -m updater.updater`

Optionale Übergabe einer `json`-Datei:
- `python -m updater.updater --file updater/input.json`

Dem Updater wird ein [`ExtractorResult`](https://gitlab.dit.htwk-leipzig.de/ki-landkarte/doc/-/blob/main/Implementierung/Architektur.adoc?ref_type=heads#user-content-extractorresult) in Form einer JSON übergeben, welches vom Extractor erstellt wird.


### Docker

Bauen des Images:
- `docker build -t updater -f updater/Dockerfile .`

Starten des Containers:
- `docker run --rm --network=ds updater`

Optionale Übergabe einer `json`-Datei:
- `docker run --rm --network=ds updater --file updater/input.json`
