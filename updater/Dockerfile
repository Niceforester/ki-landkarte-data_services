FROM python:3.12

WORKDIR /app

COPY requirements.txt .

RUN pip install --no-cache-dir -r requirements.txt

RUN python -m spacy download de_core_news_md

COPY . .

ENTRYPOINT ["python", "-m", "updater.updater"]

ENV RABBITMQ_HOST="rabbitmq"

ENV BACKEND_DAS_URL="http://backend_das:8001"
