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

## Daily refresh
A Claude scheduled task ("PrettyLitter Leaderboard daily refresh") pulls fresh data from the Euka connector, rewrites `data/data.json`, runs `build.py`, republishes the private Claude artifact, and, if this folder is a git clone with a remote, commits and pushes so GitHub Pages updates too.
It runs while the Claude desktop app is open and the computer is awake.

## Not automated
- The "Great video examples" cards are hand-picked (see `EX` in `src/app.js`).
- The January star avatar is `img/av.jpg`. When the 30-day #1 creator changes, replace it with that creator's profile picture (Euka `creator.profileImageUrl`).
