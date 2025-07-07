# Crawler für Mitteldeutsche KI-Landkarte

## Ausführen

- `python -m crawler.crawler`

Mit Testeingabe:
- `python -m crawler.crawler --file crawler/input.json`

## Build Container

- `docker build -t crawler -f crawler/Dockerfile .`

## Start Container

- `docker run --rm --network=ds crawler`

Mit Testeingabe:
- `docker run --rm --network=ds crawler --file crawler/input.json`