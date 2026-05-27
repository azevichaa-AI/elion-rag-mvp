#!/usr/bin/env bash
set -euo pipefail
API=${API:-http://localhost:8000}

echo "[1/4] health"
curl -s "$API/health" | python -m json.tool

echo "[2/4] seed"
curl -s -X POST "$API/api/ingest/seed" | python -m json.tool

echo "[3/4] chat: tax deduction"
curl -s -X POST "$API/api/chat" \
  -H "Content-Type: application/json" \
  -d '{"message":"Какие документы есть для налогового вычета?"}' | python -m json.tool

echo "[4/4] stats"
curl -s "$API/api/admin/stats" | python -m json.tool
