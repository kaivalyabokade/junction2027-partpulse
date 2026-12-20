#!/usr/bin/env bash
set -e
cd "$(dirname "$0")"
echo "Starting PartPulse MIDC Full-Stack Server (Python + SQLite)..."
exec python3 backend/server.py
