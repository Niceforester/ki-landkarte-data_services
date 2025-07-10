# Updater für Mitteldeutsche KI-Landkarte

## Ausführen

- `python -m updater.updater --file updater/input.json`

## Build Container

- `docker build -t updater -f updater/Dockerfile .`

## Start Container

- `docker run --rm --network=ds updater --file updater/input.json`
