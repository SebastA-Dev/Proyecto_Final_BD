param(
    [string]$Registry = "sebastadev",
    [string]$Tag = "latest",
    [switch]$NoPush
)

$ErrorActionPreference = "Stop"

$env:DOCKER_REGISTRY = $Registry
$env:IMAGE_TAG = $Tag

Write-Host "Construyendo las 10 imágenes linux/amd64 para ${Registry}/ms-*:${Tag}..." -ForegroundColor Cyan
docker compose -f docker-compose.build.yml build

if (-not $NoPush) {
    Write-Host "Publicando las 10 imágenes en Docker Hub..." -ForegroundColor Green
    docker compose -f docker-compose.build.yml push
}

Write-Host "Proceso completado." -ForegroundColor Green
