#!/usr/bin/env bash
set -euo pipefail

export DOCKER_REGISTRY="${DOCKER_REGISTRY:-sebastadev}"
export IMAGE_TAG="${IMAGE_TAG:-latest}"

echo "Construyendo las 10 imágenes linux/amd64 para ${DOCKER_REGISTRY}/ms-*:${IMAGE_TAG}..."
docker compose -f docker-compose.build.yml build

if [[ "${1:-}" != "--no-push" ]]; then
    echo "Publicando las 10 imágenes en Docker Hub..."
    docker compose -f docker-compose.build.yml push
fi

echo "Proceso completado."
