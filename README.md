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

Die folgenden Fehlermeldungen der Data Services werden erwartet:
```
updater    | usage: __main__.py [-h] --file FILE
updater    | __main__.py: error: the following arguments are required: --file
crawler    | usage: __main__.py [-h] --file FILE
crawler    | __main__.py: error: the following arguments are required: --file
extractor  | usage: __main__.py [-h] --file FILE
extractor  | __main__.py: error: the following arguments are required: --file
updater exited with code 2
crawler exited with code 2
extractor exited with code 2
```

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
