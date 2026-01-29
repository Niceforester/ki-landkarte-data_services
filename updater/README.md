# Updater

Dem Updater wird eine JSON-Repräsentation eines [`ExtractorResult`](https://gitlab.dit.htwk-leipzig.de/ki-landkarte/doc/-/blob/main/Implementierung/Architektur.adoc?ref_type=heads#user-content-extractorresult)s oder ein ReferenceObject, der (in der Datenbank gespeicherten) Datei übergeben, welches vom Extractor erstellt wird.

## Datenstrukturen

**Eingabe:**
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

**Ausgabe:**
- `UpdaterResult`:
```json
{
  "cid": "str",
  "tax_no": "str",
  "urls": {
    "main": "str",
    "career": "str",
    "news": "str"
  },
  "logo": "str",
  "name": "str",
  "tags": [
    "str"
  ],
  "description_long": "str",
  "description_short": "str",
  "use_cases": [
    {
      "title": "str",
      "description": "str",
      "references": [
        {
          "url": "str",
          "company_name": "str"
        }
      ]
    }
  ],
  "references": [
    {
      "url": "str",
      "company_name": "str"
    }
  ],
  "contact": {
    "contact_partner": "str",
    "street": "str",
    "no": "str",
    "zip": "str",
    "city": "str",
    "phone": "str",
    "email": "str"
  },
  "last_update": "YYYY-MM-DDThh:mm:ss",
  "key_facts": [
    "str"
  ]
}
```

Der Service kann über zwei Varianten verwendet werden:

1. Übergabe einer Datei und Ausgabe des Resultats in der Konsole
2. Übergabe einer Datei und Ausgabe des Resultats über API an Backend (Ausgabe ReferenceObject in der Konsole)
3. Start mit API, Eingabe über RabbitMQ oder Backend und Ausgabe über API an Backend (ReferenceObject über RMQ)


## Ausführung mit Datei als Eingabe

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


## Ausführung mit Datei als Eingabe und Ausgabe über API

Die vorherigen Schritte aus der [`README` der Data Services](../README.md#einzelne-services) müssen vorher umgesetzt werden.

```shell
# Docker-Image aus Root des Repositories bauen
$ docker build -f updater/Dockerfile -t updater .

# Ausführen mit Eingabe-Datei
$ docker run --rm -v ./path/to/input.json:/app/input.json:rw,z --network=backend_default updater --file input.json --use-api
#                      ^^^^^^^^^^^^^^^^^^ relativer Pfad zur Input-Datei
```

`path/to/input.json` muss dabei durch die gewünschte Datei ersetzt werden.
Eine Beispiel-Datei ist unter [`input.json`](./input.json) abgelegt.
Das Resultat wird auf der `UPDATER_OUTPUT`-Queue veröffentlicht.


## Ausführung Standard: Ohne Eingabedatei, als Listener der RMQ Input-Queue, mit API-Interaktion

Die vorherigen Schritte aus der [`README` der Data Services](../README.md#einzelne-services) müssen vorher umgesetzt werden.

```shell
# Docker-Image aus Root des Repositories bauen
$ docker build -f updater/Dockerfile -t updater .

# Ausführen mit RabbitMQ-und Backend-Anbindung
$ docker run --rm --network=backend_default updater
```

Anschließend kann die Eingabe eines ReferenceObjects eines Extractor Results über das RabbitMQ-Dashboard über die `UPDATER_INPUT`-Queue erfolgen.
Das Resultat wird in der Datenbank gespeichert und die passende ID auf der `UPDATER_OUTPUT`-Queue veröffentlicht.

## LLM-Hinweise
Der Updater verwendet eine `Mistral-Nemo-Instruct-2407`-Instanz. Der API-Key muss wie in der [Haupt-README](../README.md) beschrieben in einer `.env`-Datei hinterlegt werden.

### Gemini Response-Codes
Sollte Gemini keine Daten zurückgeben, wird einer der folgenden Statuscodes ausgegeben.

| HTTP Code | Status             | Description                                             |
|-----------|--------------------|---------------------------------------------------------|
| 404       | NOT_FOUND          | The requested resource wasn't found.                   |
| 429       | RESOURCE_EXHAUSTED | You've exceeded the rate limit.                        |
| 500       | INTERNAL           | An unexpected error occurred on Google's side.         |
| 503       | UNAVAILABLE        | The service may be temporarily overloaded or down.     |
