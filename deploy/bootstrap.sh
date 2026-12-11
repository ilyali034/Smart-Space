#!/usr/bin/env bash
# First-time setup on the server. Safe to re-run: existing secrets and tokens are kept.
set -euo pipefail
cd "$(dirname "$0")/.."
DC="docker compose -f docker-compose.prod.yml"

command -v docker >/dev/null || { echo "docker is required"; exit 1; }
command -v openssl >/dev/null || { echo "openssl is required"; exit 1; }

if [ ! -f .env ]; then
  cp .env.prod.example .env
  chmod 600 .env
  # one distinct secret per GENERATE_ME; the database password must match in DATABASE_URL
  DB_PASS="$(openssl rand -hex 24)"
  sed -i "s|^POSTGRES_PASSWORD=.*|POSTGRES_PASSWORD=${DB_PASS}|" .env
  sed -i "s|^DATABASE_URL=.*|DATABASE_URL=postgresql+asyncpg://smartspace:${DB_PASS}@postgres:5432/smartspace|" .env
  for var in MQTT_BACKEND_PASSWORD MQTT_GATEWAY_PASSWORD MQTT_SIMULATOR_PASSWORD; do
    sed -i "s|^${var}=GENERATE_ME|${var}=$(openssl rand -hex 24)|" .env
  done
  echo "created .env with generated secrets (keep a backup: losing it means losing database access)"
fi
if grep -q GENERATE_ME .env; then echo ".env still contains GENERATE_ME"; exit 1; fi

set_env() { # set_env KEY VALUE
  if grep -q "^$1=" .env; then sed -i "s|^$1=.*|$1=$2|" .env; else echo "$1=$2" >> .env; fi
}
get_env() { grep "^$1=" .env | head -1 | cut -d= -f2-; }

# Migrate existing installations away from the shared device account.
if ! grep -q '^MQTT_SIMULATOR_PASSWORD=' .env; then set_env MQTT_SIMULATOR_PASSWORD "$(openssl rand -hex 24)"; fi
if ! grep -q '^MQTT_DEVICE_CREDENTIALS=' .env; then set_env MQTT_DEVICE_CREDENTIALS ""; fi

echo "==> building and starting database, broker, backend"
$DC up -d --build postgres mqtt backend caddy

echo "==> waiting for the backend"
for _ in $(seq 1 60); do
  [ "$($DC ps --format '{{.Health}}' backend 2>/dev/null)" = "healthy" ] && break
  sleep 2
done
[ "$($DC ps --format '{{.Health}}' backend)" = "healthy" ] || { $DC logs --tail 50 backend; exit 1; }

mint() { # mint NAME ROLE -> prints the raw token
  $DC run --rm -T backend smart-space-token --name "$1" --role "$2" | sed -n 's/^token (shown once): //p'
}

if [ -z "$(get_env GATEWAY_API_TOKEN)" ]; then
  set_env GATEWAY_API_TOKEN "$(mint gateway gateway)"
  echo "==> gateway token created"
fi
case ",$(get_env COMPOSE_PROFILES)," in *,gateway,*) ;; *) set_env COMPOSE_PROFILES "gateway$(get_env COMPOSE_PROFILES | sed 's/^./,&/')";; esac
$DC up -d gateway

if ! $DC exec -T postgres sh -c 'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB" -tAc "select 1 from api_token where role='"'"'admin'"'"' limit 1"' | grep -q 1; then
  echo "==> admin token (shown once, store it in a password manager):"
  mint admin admin
fi

echo "==> done. API: https://$(get_env DOMAIN)/api/v1/health"
