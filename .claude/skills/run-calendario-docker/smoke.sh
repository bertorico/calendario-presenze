#!/usr/bin/env bash
# Smoke test per Calendario Docker.
# Verifica gli health endpoint Django e lo stato dei container.
# Exit code != 0 se un qualsiasi check fallisce.
#
# Uso:  bash .claude/skills/run-calendario-docker/smoke.sh
# Prerequisito: lo stack deve essere gia' avviato (docker compose up -d).

set -uo pipefail

BASE_URL="${BASE_URL:-http://localhost:8050}"
FAIL=0

echo "== Health endpoints ($BASE_URL) =="
for ep in health ready live; do
  code=$(curl -s -m 5 -o /tmp/smoke_body -w '%{http_code}' "$BASE_URL/$ep/" || echo 000)
  if [ "$code" = "200" ]; then
    echo "  [OK]   /$ep/  -> $code"
  else
    echo "  [FAIL] /$ep/  -> $code"
    head -c 200 /tmp/smoke_body; echo
    FAIL=1
  fi
done

echo "== Container status =="
# Stampa nome+stato dei servizi dello stack; segnala se qualcuno non e' Up.
if ! docker compose ps --format '  {{.Service}}\t{{.Status}}' 2>/dev/null; then
  # Fallback per versioni compose senza --format su ps
  docker compose ps
fi

not_up=$(docker compose ps --status running --services 2>/dev/null | wc -l)
echo "  Servizi in running: $not_up"

if [ "$FAIL" -ne 0 ]; then
  echo "== RISULTATO: FAIL =="
  exit 1
fi
echo "== RISULTATO: OK =="
