# PrettyLitter Creator Leaderboard

Static one-page site (GitHub Pages). `index.html` is generated; do not edit it by hand.

- `data/data.json` holds every number on the page (refreshed daily from Euka).
- `src/` holds page markup (`body.html`), logic (`app.js`) and styles (`base.css`, `extra.css`).
- `img/` holds the images embedded into the page.
- `python3 build.py` rebuilds `index.html` from the above.

## Put it online (GitHub Pages)
1. Create a public repo, e.g. `prettylitter-leaderboard`, and upload everything in this folder.
2. Settings > Pages > Deploy from a branch > `main` / root.
3. Site: https://<your-github-name>.github.io/prettylitter-leaderboard/

## Daily refresh (GitHub Actions, same method as the Head & Shoulders site)
`.github/workflows/update.yml` runs every day at 13:00 UTC (you can also run it by hand: Actions tab > "Update leaderboard data" > Run workflow). It:
1. runs `scripts/update_data.py`, which calls the Euka MCP endpoint with the secret `EUKA_MCP_TOKEN` and rewrites `data/data.json` (top 50 creators for 30 days and all time, top 30 videos, the four hero numbers) and, when the #1 creator changes, the star photo `img/av.webp`;
2. runs `python build.py` to regenerate `index.html`;
3. commits and pushes the changes, which makes GitHub Pages republish.

One-time setup: repo Settings > Secrets and variables > Actions > New repository secret, name `EUKA_MCP_TOKEN`, value = your Euka MCP access token. Never put the token in a file.

## Not automated
- The "Great video examples" cards are hand-picked (see `EX` in `src/app.js`).
