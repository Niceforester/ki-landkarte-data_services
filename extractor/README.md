# Extractor

Dem Extractor wird eine JSON-Repräsentation einer [`CrawlResult`](https://gitlab.dit.htwk-leipzig.de/ki-landkarte/doc/-/blob/main/Implementierung/Architektur.adoc?ref_type=heads#user-content-crawlresult)s Datei oder ein ReferenceObject, der (in der Datenbank gespeicherten) Datei übergeben, welche vom Crawler erzeugt wird.

## Datenstrukturen

**Eingabe:**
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

**Ausgabe:**
- `ExtractorResult`:
```json
{
  "cid": "str",
  "tax_no": "str",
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

$ python -m extractor.extractor --file path/to/input.json
#                                  ^^^^^^^^^^^^^^^^^^ relativer Pfad zur Input-Datei
```

`path/to/input.json` muss dabei durch die gewünschte Datei ersetzt werden.

### Mit Containerisierung

```shell
# Docker-Image aus Root des Repositories bauen
$ docker build -f extractor/Dockerfile -t extractor .

# Ausführen mit Eingabe-Datei
$ docker run --rm -v ./path/to/input.json:/app/input.json:rw,z --network=backend_default extractor --file input.json
#                      ^^^^^^^^^^^^^^^^^^ relativer Pfad zur Input-Datei
```

`path/to/input.json` muss dabei durch die gewünschte Datei ersetzt werden.
Eine Beispiel-Datei ist unter [`input.json`](./input.json) abgelegt.


## Ausführung mit Datei als Eingabe und Ausgabe über API

Die vorherigen Schritte aus der [`README` der Data Services](../README.md#einzelne-services) müssen vorher umgesetzt werden.

```shell
# Docker-Image aus Root des Repositories bauen
$ docker build -f extractor/Dockerfile -t extractor .

# Ausführen mit Eingabe-Datei
$ docker run --rm -v ./path/to/input.json:/app/input.json:rw,z --network=backend_default extractor --file input.json --use-api
#                      ^^^^^^^^^^^^^^^^^^ relativer Pfad zur Input-Datei
```

`path/to/input.json` muss dabei durch die gewünschte Datei ersetzt werden.
Eine Beispiel-Datei ist unter [`input.json`](./input.json) abgelegt.
Das Resultat wird auf der `EXTRACTOR_OUTPUT`-Queue veröffentlicht.


## Ausführung Standard: Ohne Eingabedatei, als Listener der RMQ Input-Queue, mit API-Interaktion

Die vorherigen Schritte aus der [`README` der Data Services](../README.md#einzelne-services) müssen vorher umgesetzt werden.

```shell
# Docker-Image aus Root des Repositories bauen
$ docker build -f extractor/Dockerfile -t extractor .

# Ausführen mit RabbitMQ- und Backend-Anbindung
$ docker run --rm --network=backend_default extractor
```

Anschließend kann die Eingabe einer ID eines Crawl Results über das RabbitMQ-Dashboard über die `EXTRACTOR_INPUT`-Queue erfolgen.
Das Resultat wird in der Datenbank gespeichert und die passende ID auf der `EXTRACTOR_OUTPUT`-Queue veröffentlicht.
