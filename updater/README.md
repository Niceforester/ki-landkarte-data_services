# Updater für Mitteldeutsche KI-Landkarte

## Ausführen

- `python -m updater.updater updater/input.json`

## Build Container

- `docker build -t updater -f updater/Dockerfile .`

## Start Container

- `docker run --rm --network=ds updater updater/input.json`
