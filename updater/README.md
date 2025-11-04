# Updater

Dem Updater wird eine JSON-Repräsentation eines [`ExtractorResult`](https://gitlab.dit.htwk-leipzig.de/ki-landkarte/doc/-/blob/main/Implementierung/Architektur.adoc?ref_type=heads#user-content-extractorresult)s übergeben, welches vom Extractor erstellt wird.

Der Service kann über zwei Varianten verwendet werden:

1. Übergabe einer Datei und Ausgabe des Resultats in der Konsole
2. Start ohne Datei, Eingabe und Ausgabe über RabbitMQ


## Ausführung ohne RabbitMQ

### Ohne Containerisierung

```shell
# Installation der Abhängigkeiten
$ pip install -r requirements.txt

$ python -m updater.updater --file path/to/input.json
#                                  ^^^^^^^^^^^^^^^^^^ relativer Pfad zur Input-Datei
```

`path/to/input.json` muss dabei durch die gewünschte Datei ersetzt werden.

### Mit Containerisierung
```shell
# Docker-Image aus Root des Repositories bauen
$ docker build -f updater/Dockerfile -t updater .

# Ausführen mit Eingabe-Datei
$ docker run --rm -v ./path/to/input.json:/app/input.json:rw,z updater --file input.json
#                      ^^^^^^^^^^^^^^^^^^ relativer Pfad zur Input-Datei
```

`path/to/input.json` muss dabei durch die gewünschte Datei ersetzt werden.
Eine Beispiel-Datei ist unter [`input.json`](./input.json) abgelegt.


## Ausführung mit RabbitMQ-Anbindung

Die vorherigen Schritte aus der [`README` der Data Services](../README.md#einzelne-services) müssen vorher umgesetzt werden.

```shell
# Docker-Image aus Root des Repositories bauen
$ docker build -f updater/Dockerfile -t updater .

# Ausführen mit RabbitMQ-Anbindung
$ docker run --rm --network=ds updater
```

Anschließend kann die Eingabe über das RabbitMQ-Dashboard über die `UPDATER_INPUT`-Queue erfolgen.
Das Resultat wird auf der `UPDATER_OUTPUT`-Queue veröffentlicht.

## LLM-Hinweise
Der Updater verwendet das Gemini 2.5 Flash-Modell. Der API-Key muss wie in der [Haupt-README](../README.md) beschrieben in einer `.env`-Datei hinterlegt werden.

### Gemini Response-Codes
Sollte Gemini keine Daten zurückgeben, wird einer der folgenden Statuscodes ausgegeben.

| HTTP Code | Status             | Description                                             |
|-----------|--------------------|---------------------------------------------------------|
| 404       | NOT_FOUND          | The requested resource wasn't found.                   |
| 429       | RESOURCE_EXHAUSTED | You've exceeded the rate limit.                        |
| 500       | INTERNAL           | An unexpected error occurred on Google's side.         |
| 503       | UNAVAILABLE        | The service may be temporarily overloaded or down.     |
