# Put Sentinel AI online for everyone

You need a free GitHub account and a free Render account. About 10 minutes.

## Option A: Render (recommended, no credit card for the free plan)
1. Create a GitHub repository and upload everything in this folder (keep `render.yaml`).
2. On render.com choose **New > Blueprint**, connect the repository and press **Apply**.
3. Wait for the build. Render gives you a public link like `https://sentinel-ai.onrender.com`.
4. Open the link, go to **Sign up** and create your account first: **the first account becomes the admin**.

Free-plan limits: the site sleeps after about 15 minutes without visitors (the first visit then takes ~30 seconds) and the SQLite database resets on every redeploy. Open the site a few minutes before your demo.

## Keeping data permanently
- Render: switch the service to a paid plan, add a **Disk** mounted at `/var/data`, and set `DATABASE=/var/data/sentinel.db`.
- Or move to PostgreSQL (small code change in `app.py`; SQLite is used only for simplicity).

## Option B: Docker (any VPS, Railway, Fly.io, Google Cloud Run)
```bash
docker build -t sentinel-ai .
docker run -p 8000:8000 -e SECRET_KEY=$(openssl rand -hex 32) -e SESSION_COOKIE_SECURE=0 -v sentinel-data:/data sentinel-ai
```
Put it behind HTTPS and set `SESSION_COOKIE_SECURE=1`. The `Procfile` also works on Railway and Heroku-style hosts.

## Custom domain
Buy a domain, then add it in your host's dashboard (Render: Settings > Custom Domains) and create the DNS record they show.

## Honest note on "forever"
No free host promises to run a site forever. For something that stays up with no maintenance, pay for a small plan (about USD 7 per month) with a disk, or keep the repository on GitHub so you can redeploy in minutes. The single-file demo page also works anywhere as a static page.
