
FROM python:3.12

WORKDIR / crawler

COPY . .

RUN pip install --no-cache-dir -r ../requirements.txt

ENTRYPOINT ["python", "-m", "crawler"]
#Mit Argument
CMD []