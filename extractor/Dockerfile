FROM python:3.12-slim

WORKDIR /app

COPY extractor /app/extractor

RUN pip install --no-cache-dir beautifulsoup4


ENV PYTHONPATH=/app

ENTRYPOINT ["python", "-m", "extractor"]
