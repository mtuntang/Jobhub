FROM python:3.12-slim

WORKDIR /opt/jobhub-scraper
ENV PYTHONUNBUFFERED=1

COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# Config (S3_BUCKET_NAME, AWS creds, search terms) comes from the environment at run time.
ENTRYPOINT ["python", "main.py"]
