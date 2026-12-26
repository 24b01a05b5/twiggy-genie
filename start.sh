#!/usr/bin/env bash
set -e

export MCP_URL="http://127.0.0.1:${PORT:-10000}/mcp"

exec python -m uvicorn backend.app.main:deployment_app \
  --host 0.0.0.0 --port "${PORT:-10000}"