# Data Services für Mitteldeutsche KI-Landkarte

## Ausführen

### Alle Services

Start:
- `docker compose up --build -d`

Stop:
- `docker compose down`


### Einzelne Services

Ein Dockernetzwerk starten:
- `docker network create ds`

RabbitMQ Container starten:
- `docker run --rm -it -d -p 15672:15672 -p 5672:5672 --network=ds --name rabbitmq rabbitmq:3-management`

Das RabbitMQ Dashboard ist anschließend under folgender Url erreichbar:
- [`127.0.0.1:15672`](http://127.0.0.1:15672/)
- Username: `guest`
- Password: `guest`

Crawler:
- siehe [crawler/README.md](crawler/README.md)

Extractor:
- siehe [extractor/README.md](extractor/README.md)
  
Updater:
- siehe [updater/README.md](updater/README.md)

## Entwicklung

- Python 3.12
- Empfohlene IDE: [PyCharm](https://www.jetbrains.com/pycharm/)
- Einrichtung der Git Hooks

```sh
git config --local core.hooksPath .githooks/
chmod +x .githooks/*
```

- Linter:
  - `ruff check .`
- Formatter:
  - `ruff format .`

## Hilfreiche Links

- [Python Dokumentation](https://docs.python.org/3.12/)
