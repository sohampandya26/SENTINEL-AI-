#!/usr/bin/env sh
set -e
[ -d .venv ] || python3 -m venv .venv
. .venv/bin/activate
pip install -q -r requirements.txt
[ -f model.joblib ] || python train.py
export SECRET_KEY="${SECRET_KEY:-$(python -c "import secrets;print(secrets.token_hex(32))")}"
python app.py
