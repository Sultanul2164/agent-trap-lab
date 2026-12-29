# Agent Trap Lab

A decoy portfolio site that uses hidden bait to detect AI agents probing a website. `site/` shows placement for third-party hosted traps. `tarpit/` is a self-hosted endless-folder trap written in Flask.

## Contents

* `site/`: fictional portfolio with placeholder trap URLs
* `scripts/check.py`: checks that each path in `robots.txt` also has a hidden link and a comment
* `docs/architecture.md`: diagram, decisions and limits

## Run

```
python scripts/check.py
python -m http.server -d site 8000
```

## Status

* \[x] Decoy site and trap placement
* \[ ] Deployed with real trap URLs (kept out of this repo)
* \[ ] Alert tested end to end
* \[ ] n8n alert workflow

## Self-hosted trap

```
pip install -r requirements.txt
TRAP\_SECRET=change-me ADMIN\_TOKEN=change-me python tarpit/app.py
pytest
```

Open `http://127.0.0.1:8000`. The dashboard is at `/dashboard` (any username, `ADMIN\_TOKEN` as password). Set `WEBHOOK\_URL` to send one alert per caught IP, signed with HMAC-SHA256 in `X-Signature`.

Flow: bait, then 403 with a leaked path, then generated folders (depth 50, 60 requests per minute per IP).

This is a lab build. Before public use, add a production server, HTTPS and correct client IP handling behind a proxy. Rate limits and events are held in memory.

Token canary: the home page leaks a fake API key in a comment. Using it on `/api/orders` records a `canary` event and still returns 401.
heavy\_file: It is a Flask route (/heavy-file) that streams a synthetic 300 MB payload (300 × 1 MB chunks of "X" / b"X") on demand instead of reading a real file from disk. In your setup, it plugs into the same rate-limiting and logging hooks as the rest of your tarpit app.   



