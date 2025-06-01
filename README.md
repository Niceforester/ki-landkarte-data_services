# Data Services für Mitteldeutsche KI-Landkarte

## Installation

- Python 3.12
- `pip install -r requirements.txt`
 
Crawler:
- `python crawler/crawler`

Extractor:
- `python extractor/extractor`

Updater:
- `python updater/updater`

## Entwicklung

- Empfohlene IDE: [PyCharm](https://www.jetbrains.com/pycharm/)
- Einrichtung des Git Pre-Commit-Hook

```sh
git config --local core.hooksPath .githooks/
chmod +x .githooks/pre-commit
```

## Hilfreiche Links

- [Python Dokumentation](https://docs.python.org/3.12/)
