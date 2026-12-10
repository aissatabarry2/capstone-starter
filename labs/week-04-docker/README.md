# TP4 – Docker, Compose, GHCR

## Prérequis
Docker Desktop (ou Codespaces).

## Build et test
docker build -t capstone-api:0.1 .
docker run --rm -p 8000:8000 capstone-api:0.1
curl -s localhost:8000/health   # résultat : {"status":"ok"}

## Compose
docker compose up -d --build
docker compose ps
(capture : docs/img/tp4-compose.png)
docker compose down

## Comparaison de taille
| Image | Taille |
|---|---|
| multi-stage (capstone-api:0.1) | XXX MB |
| single-stage (capstone-api:single) | XXX MB |

## Sécurité
docker run --rm capstone-api:0.1 id → uid=10001(appuser)
HEALTHCHECK ajouté, base figée en python:3.12-slim.

## CI / GHCR
Lien du run vert : <URL>
Image : ghcr.io/<owner>/<repo>:main

## Exercice IA
- Prompt : « Revois ce Dockerfile … »
- Ce que l'IA a proposé : …
- Ce que j'ai corrigé / refusé : …
- Vérification : docker build OK, image testée avec curl.