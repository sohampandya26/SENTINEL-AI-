# Sentinel AI: scam and phishing detection platform

Team Sentinel · Tech Innovexa Expo 2027 (Track 5: AI, Cybersecurity & Cloud)

Full-stack Flask app. Paste a URL, email or SMS (English, Hindi, Gujarati, Hinglish) and get a 0 to 100 risk score, highlighted red flags with reasons, and next steps.

## Features
- **Hybrid engine** (`engine.py`): transparent rules (urgency, OTP/PIN requests, KYC threats, prize and fee bait, delivery and job scams, look-alike brand domains, shortened links, IP links, odd endings, hidden `@`) plus a scikit-learn TF-IDF + logistic regression model. If any rule fires: `max(rules, 0.6*rules + 0.4*ML%)`. If no rule fires, the ML can add at most 24 points, so ML alone never flags a message as Medium or High (this limits false alarms from a small model).
- **Accounts and roles:** sign up and log in (hashed passwords). The first account becomes **admin**; others are users.
- **History (CRUD):** save, search, filter by risk, paginate, delete, export CSV (spreadsheet-formula safe).
- **Admin dashboard:** users, scan totals, risk breakdown, latest scans, model status.
- **Security:** CSRF tokens, CSP and security headers, parameterised SQL, input limits, per-IP rate limit, HttpOnly/SameSite cookies, no secrets in code.
- Spot-the-scam quiz (8 demo messages) for the AI Quiz Arena.
- Light and dark themes, responsive, keyboard accessible.

## Put it online
See **DEPLOY.md** (Render blueprint, Docker, Procfile and CI are all included). Quick start locally: `./run.sh` (Mac/Linux) or `run.bat` (Windows).

## Setup
```bash
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
export SECRET_KEY="$(python -c 'import secrets;print(secrets.token_hex(32))')"   # Windows: set SECRET_KEY=...
python train.py          # trains model.joblib from data/train_demo.csv
python app.py            # http://127.0.0.1:5000
```
Config is read from environment variables (see `.env.example`): `SECRET_KEY`, `DATABASE` (SQLite file, created automatically), `SESSION_COOKIE_SECURE=1` on HTTPS.

## Data and model: please read
`data/train_demo.csv` is a **small demo set written by the team** so the project runs out of the box. It is not real-world data and the model trained on it is a demonstration, not an accuracy claim. For real results, train on a labelled dataset (for example the public UCI SMS Spam Collection plus your own collected Indian scam messages): `python train.py --data your.csv` (columns `text,label`, 1 = scam), and report the cross-validation score it prints.

## Tests
```bash
pytest -q
```

## Deploy
`gunicorn app:app` behind HTTPS (Render, Railway, or a VPS). Set `SECRET_KEY`, `SESSION_COOKIE_SECURE=1` and a persistent path for `DATABASE`. For many users, swap SQLite for PostgreSQL and use a shared rate-limit store such as Redis.

## Known limits
No domain-age or SSL lookups, no screenshot OCR or QR scanning, no email verification or password reset yet. A low score is never a guarantee of safety.
