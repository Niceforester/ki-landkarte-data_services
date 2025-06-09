FROM python:3.10-slim

WORKDIR /app

COPY extractor /app/extractor

RUN pip install --no-cache-dir beautifulsoup4

ENTRYPOINT ["python", "-m", "extractor"]
