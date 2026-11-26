#!/usr/bin/env bash
set -euo pipefail

# Safe deploy / update script for aaPanel Linux servers.
# Leaves .env, shopee_cookies.json, shopee_storage_state.json, and DB intact.

APP_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$APP_DIR"

echo "============================================================"
echo "  APS INTELLIGENCE - AAPANEL SAFE DEPLOY / UPDATE"
echo "============================================================"

if [ ! -f ".env" ]; then
  echo "[!] File .env belum ditemukan. Menyalin dari .env.example..."
  cp .env.example .env
  echo "[!] Silakan edit .env (isi DATABASE_URL MySQL aaPanel) lalu jalankan ulang script ini."
  exit 1
fi

if [ -d ".git" ]; then
  echo "[1/4] Menarik pembaruan kode dari GitHub (main)..."
  git pull --ff-only origin main
else
  echo "[1/4] Folder ini bukan repo Git, melewati git pull."
fi

if [ ! -d ".venv" ]; then
  echo "[2/4] Membuat Python virtual environment (.venv)..."
  python3 -m venv .venv
fi

echo "[2/4] Mengaktifkan .venv dan memperbarui dependensi..."
source .venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt

echo "[3/4] Memastikan tabel & seed baseline database siap..."
python setup_database.py

echo "[4/4] Memastikan Chromium Playwright tersedia..."
playwright install chromium

echo "============================================================"
echo "  SELESAI! Jangan lupa klik RESTART di Python Manager aaPanel."
echo "============================================================"
