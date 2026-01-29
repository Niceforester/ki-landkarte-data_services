# Crawler

Dem Crawler wird eine JSON-formatierte Liste an URLs übergeben.
Die Struktur der Datei folgt dabei diesem Schema:

## Datenstrukturen

**Eingabe:**
- `CrawlRequest`:
```json
{
  "urls": [
    "str"
  ]
}
```

**Ausgabe:**
- `CrawlResult`:
```json
{
  "tld": "str",
  "pages": [
    {
      "url": "str",
      "date": "YYYY-MM-DDThh:mm:ss",
      "content": "str"
    }
  ]
}
```

Der Service kann über die folgenden Varianten verwendet werden:

1. Übergabe einer Datei und Ausgabe des Resultats in der Konsole
2. Übergabe einer Datei und Ausgabe des Resultats über API an Backend (Ausgabe ReferenceObject in der Konsole)
3. Start mit API, Eingabe über RabbitMQ oder Backend und Ausgabe über API an Backend (ReferenceObject über RMQ)


## Ausführung mit Datei als Eingabe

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


## Ausführung mit Datei als Eingabe und Ausgabe über API

Die vorherigen Schritte aus der [`README` der Data Services](../README.md#einzelne-services) müssen vorher umgesetzt werden.

```shell
# Docker-Image aus Root des Repositories bauen
$ docker build -f crawler/Dockerfile -t crawler .

# Ausführen mit Eingabe-Datei
$ docker run --rm -v ./path/to/input.json:/app/input.json:rw,z --network=backend_default crawler --file input.json --use-api
#                      ^^^^^^^^^^^^^^^^^^ relativer Pfad zur Input-Datei
```

`path/to/input.json` muss dabei durch die gewünschte Datei ersetzt werden.
Eine Beispiel-Datei ist unter [`input.json`](./input.json) abgelegt.
Das Resultat wird auf der `CRAWLER_OUTPUT`-Queue veröffentlicht.


## Ausführung Standard: Ohne Eingabedatei, als Listener der RMQ Input-Queue, mit API-Interaktion

Die vorherigen Schritte aus der [`README` der Data Services](../README.md#einzelne-services) müssen vorher umgesetzt werden.

```shell
# Docker-Image aus Root des Repositories bauen
$ docker build -f crawler/Dockerfile -t crawler .

# Ausführen mit RabbitMQ- und Backend-Anbindung
$ docker run --rm --network=backend_default crawler
```

Anschließend kann die Eingabe über das RabbitMQ-Dashboard über die `CRAWLER_INPUT`-Queue erfolgen.
Das Resultat wird in der Datenbank gespeichert und die passende ID auf der `CRAWLER_OUTPUT`-Queue veröffentlicht.