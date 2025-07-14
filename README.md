# Data Services für Mitteldeutsche KI-Landkarte

## Ausführen

### Alle Services

Start:
- `docker compose up --build -d`

Stop:
- `docker compose down`


### Einzelne Services

RabbitMQ Container starten:
- `docker run --rm -it -d -p 15672:15672 -p 5672:5672 --name rabbitmq rabbitmq:3-management`

Wenn die Services als Container gestartet werden, ist ein Docker Netzwerk nötig.

Ein Dockernetzwerk starten:
- `docker network create ds`

RabbitMQ Container mit Netzwerk starten:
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

Die folgenden Fehlermeldungen der Data Services werden erwartet:
```
yyyy-mm-dd hh:mm:ss,xxx [INFO] Connection to amqp://guest:******@localhost/ closed. Reconnecting after 5 seconds

yyyy-mm-dd hh:mm:ss,xxx [WARNING] RabbitMQ connection lost: [Errno 320] CONNECTION_FORCED - broker forced connection closure with reason 'shutdown'

yyyy-mm-dd hh:mm:ss,xxx [ERROR] Unexpected connection close from remote "amqp://guest:******@rabbitmq:5672/", Connection.Close(reply_code=320, reply_text="CONNECTION_FORCED - broker forced connection closure with reason 'shutdown'")
NoneType: None

yyyy-mm-dd hh:mm:ss,xxx [WARNING] Connection attempt to "amqp://guest:******@rabbitmq/" failed: [Errno 111] Connect call failed ('172.18.0.2', 5672). Reconnecting after 5 seconds.

yyyy-mm-dd hh:mm:ss,xxx [INFO] Cancelled
```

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
