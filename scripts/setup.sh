#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
if [[ ! -e .env ]]; then
  (umask 077
   set -o noclobber
   printf 'POSTGRES_PASSWORD=%s\nJWT_SECRET=%s\nS3_ACCESS_KEY=tecno-local\nS3_SECRET_KEY=%s\nDEMO_PASSWORD=A9!%s\nWEB_PORT=8080\nMINIO_PORT=9000\nWEB_ORIGIN=http://localhost:8080\nS3_PUBLIC_ENDPOINT=http://localhost:9000\n' \
     "$(openssl rand -hex 24)" "$(openssl rand -hex 24)" "$(openssl rand -hex 24)" "$(openssl rand -hex 24)" > .env)
   printf 'Se creó .env. Consulta DEMO_PASSWORD para las cuentas ficticias.\n'
fi
docker compose up --build --wait
printf 'Tienda disponible en http://localhost:8080\n'
