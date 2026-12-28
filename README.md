# Agent Trap Lab

A decoy portfolio site that uses hidden bait to detect AI agents probing a website. The traps themselves come from a third-party hosted service. This repo covers placement, design and checks.

## Contents
- `site/`: fictional portfolio with placeholder trap URLs
- `scripts/check.py`: checks that each path in `robots.txt` also has a hidden link and a comment
- `docs/architecture.md`: diagram, decisions and limits

## Run
```
python scripts/check.py
python -m http.server -d site 8000
```

## Status
- [x] Decoy site and trap placement
- [ ] Deployed with real trap URLs (kept out of this repo)
- [ ] Alert tested end to end
- [ ] n8n alert workflow
