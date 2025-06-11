
FROM python:3.11-slim
WORKDIR /app

COPY requirements.txt .
COPY . .

ENV PYTHONPATH=/app


ENTRYPOINT ["python", "-m", "extractor"]
