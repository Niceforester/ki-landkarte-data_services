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

Für die Nutzung der Services mit RabbitMQ und API müssen Backend und Data Services mit dem selbem Docker-Netzwerk verbunden sein. Für die einzelnen Services bedeutet dies, dass sie sich mit dem des Backends verbinden. Dafür ist es nötig das Backend ebenfalls als Container zu starten (siehe README im Backend).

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
> Messages in RabbitMQ erwarten ein Acknowledgement innerhalb von 30 Minuten.
> Zu lange Arbeitszeiten der Data Services können dazu führen, dass das Acknowledgment nicht rechtzeitig gesendet werden kann.
> Betroffen davon ist hauptsächlich der Crawler; die durchschnittliche Arbeitszeit pro URL sind 10 Minuten.
> Sobald das Timeout erreicht ist, trennt RabbitMQ die Verbindung zum Service.


## Entwicklung

- Python 3.12

```shell
# Installation der Requirements
$ pip install -r requirements.txt
```
Sicherheitslücke *CVE-2025-62727* für `starlette` (0.47.3) ist bekannt.
Aktuell ist `fastapi` (0.116.1) auf diese Version angewiesen, sollte aber in Erinnerung behalten werden.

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

## `.env`-Datei

Die Data Services benötigen bestimmte Secrets, welche dem Programm in einer `.env`-Datei übergeben werden. Diese muss im Root des Repositories liegen und `.env` heißen.

```
.
├── .env           # <---
├── crawler
├── extractor
├── updater
├── LICENSE
├── README.md
└── ...
```

Die `.env`-Datei muss einen API-Key zu dem verwendeten LLM beinhalten. Dieser trägt den Namen `LLM_API_KEY`. Die `.env`-Datei muss wie folgt formatiert sein:

```env
LLM_API_KEY=ABC12345
```

### Hinweise zum Logging
Ein Logging ist vorhanden und erfolgt über die Bibliothek `logging`.
Es werden `Info`-, `Warning`- und `Error`-Messages in das Terminal des Dockercontainers geschrieben.
