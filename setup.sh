#!/usr/bin/env bash
set -e
[ ! -f ".env" ] && cp .env.example .env
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt
cd ..
cd frontend
npm install
cd ..
echo "Setup complete! Start Backend (port 8000) & Frontend (port 5173)."
