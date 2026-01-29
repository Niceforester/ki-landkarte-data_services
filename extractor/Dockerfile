FROM python:3.12

WORKDIR /app

COPY requirements.txt .

RUN pip install --no-cache-dir -r requirements.txt

COPY . .

ENTRYPOINT ["python", "-m", "extractor.extractor"]

ENV RABBITMQ_HOST="rabbitmq"

ENV BACKEND_DAS_URL="http://backend_das:8001"
