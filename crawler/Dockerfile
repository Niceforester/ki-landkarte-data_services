
# Nutze ein schlankes Python-Image
FROM python:3.10-slim

# Setze das Arbeitsverzeichnis im Container
WORKDIR / crawler

# Kopiere lokale Dateien in das Container-Verzeichnis
COPY . .

# Installiere Python-Abhängigkeiten
RUN pip install --no-cache-dir -r requirements.txt

#Starte das CLI-Programm
ENTRYPOINT ["python", "-m", "crawler"]
#Mit Argument
CMD []