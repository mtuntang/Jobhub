#!/bin/bash
# Build and run the scraper once. Config comes from scraper/.env (see .env.example).
set -e
cd "$(dirname "$0")"
mkdir -p data

case "$(uname -s)" in
    MINGW*|MSYS*) host_data="$(pwd -W)/data" ;;
    *) host_data="$(pwd -P)/data" ;;
esac

docker build -t jobhub-scraper .
MSYS_NO_PATHCONV=1 docker run --rm --env-file .env \
    --mount "type=bind,source=$host_data,target=/opt/jobhub-scraper/data" \
    --env LM_STUDIO_DEFAULT_BASE_URL=http://host.docker.internal:1234/v1 \
    jobhub-scraper
