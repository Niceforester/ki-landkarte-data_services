# Crawler für Mitteldeutsche KI-Landkarte

## Ausführen

- `python -m crawler.crawler --file crawler/input.json`

## Dockerfile

- `docker build -f crawler/Dockerfile -t crawlerapi .`
- `docker run crawlerapi --file crawler/input.json`