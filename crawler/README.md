# Crawler

Dem Crawler wird eine JSON-formatierte Liste an URLs übergeben.
Die Struktur der Datei folgt dabei diesem Schema:

```json
{
  "urls": [
    "str"
  ]
}
```

Der Service kann über zwei Varianten verwendet werden:

1. Übergabe einer Datei und Ausgabe des Resultats in der Konsole
2. Start ohne Datei, Eingabe und Ausgabe über RabbitMQ


## Ausführung ohne RabbitMQ

### Ohne Containerisierung

```shell
# Installation der Abhängigkeiten
$ pip install -r requirements.txt

$ python -m crawler.crawler --file path/to/input.json
#                                  ^^^^^^^^^^^^^^^^^^ relativer Pfad zur Input-Datei
```

`path/to/input.json` muss dabei durch die gewünschte Datei ersetzt werden.

### Mit Containerisierung

```shell
# Docker-Image aus Root des Repositories bauen
$ docker build -f crawler/Dockerfile -t crawler .

# Ausführen mit Eingabe-Datei
$ docker run --rm -v ./path/to/input.json:/app/input.json:rw,z crawler --file input.json
#                      ^^^^^^^^^^^^^^^^^^ relativer Pfad zur Input-Datei
```

`path/to/input.json` muss dabei durch die gewünschte Datei ersetzt werden.
Eine Beispiel-Datei ist unter [`input.json`](./input.json) abgelegt.


## Ausführung mit RabbitMQ-Anbindung

Die vorherigen Schritte aus der [`README` der Data Services](../README.md#einzelne-services) müssen vorher umgesetzt werden.

```shell
# Docker-Image aus Root des Repositories bauen
$ docker build -f crawler/Dockerfile -t crawler .

# Ausführen mit RabbitMQ-Anbindung
$ docker run --rm --network=ds crawler
```

Anschließend kann die Eingabe über das RabbitMQ-Dashboard über die `CRAWLER_INPUT`-Queue erfolgen.
Das Resultat wird auf der `CRAWLER_OUTPUT`-Queue veröffentlicht.
