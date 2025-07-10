# Updater für Mitteldeutsche KI-Landkarte

## Ausführen

Dem Updater wird ein [`ExtractorResult`](https://gitlab.dit.htwk-leipzig.de/ki-landkarte/doc/-/blob/main/Implementierung/Architektur.adoc?ref_type=heads#user-content-extractorresult) in Form einer JSON übergeben, welches vom Extractor erstellt wird.

Aufruf des Updaters mit Testdaten als Eingabe:
- `python -m updater.updater --file updater/input.json`

### Docker

Bauen des Containers:
- `docker build -t updater -f updater/Dockerfile .`

Starten des Containers:
- `docker run --rm --network=ds updater --file updater/input.json`
