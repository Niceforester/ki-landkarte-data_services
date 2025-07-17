# Extractor

Dem Extractor wird eine JSON-Repräsentation eines [`CrawlResult`](https://gitlab.dit.htwk-leipzig.de/ki-landkarte/doc/-/blob/main/Implementierung/Architektur.adoc?ref_type=heads#user-content-crawlresult)s Datei übergeben, welche vom Crawler erzeugt wird.

Der Service kann über zwei Varianten verwendet werden:

1. Übergabe einer Datei und Ausgabe des Resultats in der Konsole
2. Start ohne Datei, Eingabe und Ausgabe über RabbitMQ


## Ausführung ohne RabbitMQ

### Ohne Containerisierung

```shell
# Installation der Abhängigkeiten
$ pip install -r requirements.txt

$ python -m extractor.extractor --file path/to/input.json
#                                  ^^^^^^^^^^^^^^^^^^ relativer Pfad zur Input-Datei
```

`path/to/input.json` muss dabei durch die gewünschte Datei ersetzt werden.

### Mit Containerisierung

```shell
# Docker-Image aus Root des Repositories bauen
$ docker build -f extractor/Dockerfile -t extractor .

# Ausführen mit Eingabe-Datei
$ docker run --rm -v ./path/to/input.json:/app/input.json:rw,z extractor --file input.json
#                      ^^^^^^^^^^^^^^^^^^ relativer Pfad zur Input-Datei
```

`path/to/input.json` muss dabei durch die gewünschte Datei ersetzt werden.
Eine Beispiel-Datei ist unter [`input.json`](./input.json) abgelegt.


## Ausführung mit RabbitMQ-Anbindung

Die vorherigen Schritte aus der [`README` der Data Services](../README.md#einzelne-services) müssen vorher umgesetzt werden.

```shell
# Docker-Image aus Root des Repositories bauen
$ docker build -f extractor/Dockerfile -t extractor .

# Ausführen mit RabbitMQ-Anbindung
$ docker run --rm --network=ds extractor
```

Anschließend kann die Eingabe über das RabbitMQ-Dashboard über die `EXTRACTOR_INPUT`-Queue erfolgen.
Das Resultat wird auf der `EXTRACTOR_OUTPUT`-Queue veröffentlicht.
