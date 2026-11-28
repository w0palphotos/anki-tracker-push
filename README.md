# Anki Tracker Push

Pushes your Anki review activity to a tracker API in real time, so your portfolio site can show a live Discord-style presence card and a GitHub-style review heatmap without manual exports. The presence card is **persistent** — when Anki closes it stays on the page in an idle state instead of disappearing.

Forked from [Monacraft/AnkiDiscord](https://github.com/Monacraft/AnkiDiscord). Discord RPC (`pypresence`) was removed; updates are now plain HTTP POSTs.

## Install on your Anki PC

### From AnkiWeb

The add-on is published at
[Anki Tracker Push](https://ankiweb.net/shared/info/697164252). In Anki, open
**Tools → Add-ons → Get Add-ons...** and paste this code:

```text
697164252
```

Anki downloads and installs it. Restart Anki, then set `apiUrl` and `token`
under **Tools → Add-ons → Anki Tracker Push → Config**. The listing supports
Anki 2.1.45 through 26.09 and newer.

### From this repository

Copy this **whole folder** into Anki's add-ons directory. Keep the folder name
`anki-tracker-push`, since the add-on looks up its config by module name.

```sh
# Linux
cp -r . ~/.local/share/Anki2/addons21/anki-tracker-push

# macOS
cp -r . ~/Library/Application\ Support/Anki2/addons21/anki-tracker-push

# Windows (PowerShell)
Copy-Item -Recurse . "$env:APPDATA\Anki2\addons21\anki-tracker-push"
```

Or zip the folder (with `__init__.py` at the archive root) and use
**Tools → Add-ons → Install Add-on from File**.

Restart Anki, then open **Tools → Add-ons → Anki Tracker Push → Config**:

```json
{
  "apiUrl": "https://your-domain.com/api/anki",
  "token": "your-shared-secret",
  "minSecondsBetweenPushes": 15
}
```

Anki saves your edits to `addons21/anki-tracker-push/config.json`. The
`config.json` in this repository is only the default template.

Use the deployed HTTPS endpoint for `apiUrl`. `http://<host>:5173/api/anki` is
the Vite dev proxy and works only while `npm run dev` is running on that host;
`http://<host>:3001/api/anki` is the direct local API. An add-on pointed at a
stopped dev server simply fails to update the site.

Review a card or open a profile to push. Anki's Debug Console
(Tools → Debug Console, or View → Developer → Console) shows `[anki-tracker]`
lines with the result of each attempt.

## Sharing on AnkiWeb

This add-on is published at https://ankiweb.net/shared/info/697164252 with
code `697164252`. Users install it with **Tools → Add-ons → Get Add-ons...**
and paste that code. For a fork, upload your own package and AnkiWeb will
assign a different code.

Package the files as `anki-tracker-push.ankiaddon`:

```sh
cd anki-tracker-push
zip -r ../anki-tracker-push.ankiaddon __init__.py stats.py meta.json manifest.json config.json
```

AnkiWeb requires `__init__.py` at the archive root with no wrapping folder, and
rejects archives containing `__pycache__`. Delete `__pycache__` before zipping.
Upload the file at https://ankiweb.net/shared/addons/ with your AnkiWeb
account, choose the supported Anki versions, and AnkiWeb will issue the code.

The add-on needs an `apiUrl` and `token` to push anywhere. Do not ship a
working token in the package — users configure their own tracker endpoint
under Tools → Add-ons → Anki Tracker Push → Config.

## Sharing outside AnkiWeb

When you distribute the `.ankiaddon` directly — GitHub releases, your own
site, or a chat message — the archive must include `manifest.json` at its root.
It needs at least two keys:

```json
{
  "package": "anki-tracker-push",
  "name": "Anki Tracker Push",
  "mod": 1795780699
}
```

`package` is the folder name Anki installs into, and `name` is what appears in
Anki's add-on list. `conflicts` (a list of incompatible package names) and
`mod` (an update timestamp) are optional. Without `manifest.json`, Anki cannot
give a file-installed add-on a proper name.

Installers use **Tools → Add-ons → Install Add-on from File...** and select the
`.ankiaddon`. No numeric AnkiWeb code is involved.

## Features

| Feature | What it does |
|---|---|
| Live presence | Reports app state (reviewing, browsing, editing, menus), cards left, cards done today, session start time |
| Accurate counts | Reads the root deck node to avoid double-counting nested decks |
| Real-time push | Fires on card answers, state changes, syncs, and a 15 s heartbeat; private pushes honor `minSecondsBetweenPushes`, with 3 attempts and 1 s/2 s backoff on network failures |
| Heatmap history | Buckets reviews across 371 days using Anki's `day_cutoff` rollover |
| Streak logic | Counts consecutive active days; today at 0 does not break the streak |
| Card inventory | Sends total cards in the collection alongside review history |

## What it sends

### Live update

```json
{
  "v": 1,
  "days": [["2026-11-18", 56], ["2026-11-17", 33]],
  "today": 56,
  "totalReviews": 3121,
  "totalCards": 1501,
  "currentStreak": 43,
  "updatedAt": "2026-11-18T18:58:36Z",
  "presence": {
    "status": "online",
    "state": "Daily reviews",
    "details": "68 cards left (56 done today)",
    "startedAt": 1795027639,
    "icon": "tick-dark"
  }
}
```

### Shutdown ping

When Anki closes, a lightweight offline signal is sent so the web card flips to offline immediately. Stored review history is not touched.

```json
{
  "v": 1,
  "presence": { "status": "offline" }
}
```

## Web integration

Full guide: **[docs/web-integration.md](docs/web-integration.md)** — architecture,
API reference (`GET`/`POST`, auth, 45 s presence freshness, storage modes),
frontend polling pattern, the review heatmap, and how to reuse the
Discord-style presence card in your own site.

A ready-to-copy card component ships at
**[docs/AnkiDiscordCard.vue](docs/AnkiDiscordCard.vue)** — a plain Vue 3 SFC
with no extra dependencies. It renders the live activity when Anki is open
(state, cards left, elapsed timer) and a persistent idle card when it's
closed. See the guide for the `presence` prop shape and usage snippets.

## Embeddable card for any README

The API also renders the same stats as a self-contained SVG. Paste this in a
README on any GitHub account and it shows a GitHub-style review heatmap that
updates whenever the add-on pushes a new session:

Here is the card from my live endpoint:

![Anki review card with a year of activity, totals, streak, and today's count](docs/anki-embed.png)

```md
![My Anki reviews](https://w0pal.my.id/api/anki?format=svg)
```

Swap `w0pal.my.id` for the host running your own `api/anki.js`. The link is
public and read-only, so no token goes in the URL. Only counts, streak, card
total, and the sync date are exposed, never card contents.

Optional query parameters:

| Parameter | Values | Default |
|---|---|---|
| `theme` | `tokyonight`, `dark`, `light` | `tokyonight` |
| `weeks` | `4`–`53` | `53` |
| `title` | up to 48 characters | `Anki reviews` |

For example:
`https://w0pal.my.id/api/anki?format=svg&theme=dark&weeks=26`.

GitHub rewrites external image URLs through `camo.githubusercontent.com` on
its own. Use the original `https://w0pal.my.id/...` URL in your Markdown.
A copied camo URL contains a signed, per-render path and can stop resolving,
so it is not a good link to share. The SVG is cached at the edge for 60
seconds, so a new push shows up on the next render after that window plus
GitHub's image cache.

## Persistence: Upstash Redis (optional)

The tracker API runs in one of two modes:

| Mode | Data survives Anki close? | Setup |
|---|---|---|
| In-memory | No | Nothing |
| Upstash Redis | Yes | Set env vars on the server |

Without Redis, the API keeps stats in process memory. When Anki closes and the serverless function scales down, the data is gone. Your site shows a "Waiting for Anki sync" state until you open Anki again.

With Redis, the last known state persists, so your portfolio shows the heatmap and streak even while Anki is closed.

### Configure Redis on the server

Set these on your host (example for Vercel):

```sh
vercel env add UPSTASH_REDIS_REST_URL production
vercel env add UPSTASH_REDIS_REST_TOKEN production
vercel env add ANKI_TRACKER_TOKEN production
```

Or add them to `.env` locally:

```env
UPSTASH_REDIS_REST_URL=https://your-instance.upstash.io
UPSTASH_REDIS_REST_TOKEN=your-upstash-token
ANKI_TRACKER_TOKEN=your-shared-secret
```

The API falls back to in-memory mode when the Redis vars are absent, so you can run it with no database if you only need live data while Anki is open.

## Troubleshooting

| Symptom | Cause / fix |
|---|---|
| "Synced from Anki" date stops advancing | `apiUrl` is unreachable. Check the Debug Console for `[anki-tracker] push failed ... Connection refused` and point the add-on at the deployed HTTPS endpoint or the running local API |
| `[anki-tracker] Not configured` | The add-on folder was renamed, so Anki cannot find its `config.json` — restore `anki-tracker-push` and re-enter the config |
| `401 unauthorized` in console | Add-on `token` ≠ server `ANKI_TRACKER_TOKEN`; this error is not retried |
| `push failed (attempt 1/3) ... retrying` | Transient network/server failure — the add-on retries at 1 s and 2 s; if it never recovers the endpoint is down |
| Card flips offline while Anki is open | Heartbeats blocked; pushes fire every 15 s and the API marks presence stale after 45 s |

## Example output

### Anki closed, stats served from Redis

![Anki closed, stats persisted in Redis](docs/anki-closed-redis.png)

### Anki open, live Discord presence card

![Anki open, live Discord presence card](docs/anki-open-live.png)

## Testing

```sh
python3 tests/test_stats.py
python3 -m unittest tests.test_push -v
```

`test_stats.py` covers bucket boundaries, the 371-day window, empty buckets,
and the streak rule (today still empty does not reset yesterday's streak).
`test_push.py` covers the configurable throttle, forced pushes, retry/backoff,
and the no-retry rule for auth errors.
