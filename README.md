# Data Services

Nutzende greifen über das Frontend auf die Plattform zu, während im Hintergrund verschiedene Dienste automatisiert zusammenarbeiten.
Die zugrunde liegenden Daten werden automatisiert über die **Data Services** gesammelt.

Um Daten zu sammeln, werden Start-URLs eingegeben und an den **Crawler** gesendet.
Dieser durchsucht diese rekursiv und leitet die Rohdaten an den **Extractor** weiter.
Dort werden irrelevante Unternehmen herausgefiltert, um Ressourcen zu schonen, und die Fließtexte der Inhalte für die weitere Verarbeitung extrahiert.
Gemeinsam mit bisherigen Daten des Unternehmens, wird das Unternehmensprofil unserer Plattform mittels **Updater** erstellt, welches alle relevanten und aktuellen Informationen enthält.


## Ausführen

### Alle Services

```shell
# alle Services starten
$ docker compose up --build -d

# alle Services stoppen
docker compose down
```

### Einzelne Services

```shell
# Docker-Netzwerk erstellen
$ docker network create ds

# RabbitMQ starten
$ docker run --rm -it -d -p 15672:15672 -p 5672:5672 --network=ds --name rabbitmq rabbitmq:3-management
```

### Hinweise zu einzelnen Services

Hinweise zu den einzelnen Data Services sind in den entsprechenden `README`s einsehbar.

- Crawler: [`crawler/README.md`](crawler/README.md)
- Extractor: [`extractor/README.md`](extractor/README.md)
- Updater: [`updater/README.md`](updater/README.md)

### Hinweise zu RabbitMQ

Wenn die Data Services mittels RabbitMQ verwendet werden, ist das Dashboard unter folgender URL erreichbar:
- [`127.0.0.1:15672`](http://127.0.0.1:15672/)
- Username: `guest`
- Password: `guest`

> [!caution] Known Limitation
> Messages in RabbitMQ sind Zeichen-begrenzt.
> Bei zu großen Ausgaben könnte es dazu führen, dass nicht das vollständige Resultat abgebildet werden kann.


## Entwicklung

- Python 3.12

```shell
# Installation der Requirements
$ pip install -r requirements.txt
```

```sh
# Einrichtung der Git Hooks
$ git config --local core.hooksPath .githooks/
$ chmod +x .githooks/*
```

```shell
# Ausführung des Linters
$ ruff check .

# Ausführung des Formatters
$ ruff format .
```
