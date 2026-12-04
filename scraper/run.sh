#!/bin/bash
# Build and run the scraper once. Config comes from scraper/.env (see .env.example).
set -e
cd "$(dirname "$0")"
docker build -t jobhub-scraper .
docker run --rm --env-file .env jobhub-scraper
