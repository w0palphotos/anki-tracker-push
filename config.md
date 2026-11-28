# Anki Tracker Push: Configuration

| Key | Purpose | Default |
|---|---|---|
| `apiUrl` | Full URL of the tracker API endpoint | none — required |
| `token` | Shared secret sent as an `Authorization: Bearer` header | none — required |
| `minSecondsBetweenPushes` | Minimum seconds between non-forced pushes | `15` |

Install from AnkiWeb with code `697164252`
(https://ankiweb.net/shared/info/697164252), or copy this folder into Anki's
add-ons directory.

Anki stores the live config at `addons21/anki-tracker-push/config.json` and
exposes it under **Tools → Add-ons → Anki Tracker Push → Config**. The
`config.json` in this repository is only the default template.

Example `config.json`:

```json
{
  "apiUrl": "https://your-domain.com/api/anki",
  "token": "your-shared-secret",
  "minSecondsBetweenPushes": 15
}
```

Profile open, profile close, state changes, card answers, sync completion,
and the 15 s heartbeat all push regardless of the throttle. The throttle only
applies to other non-forced pushes. An invalid or negative
`minSecondsBetweenPushes` falls back to 15 s.

Use the deployed HTTPS endpoint for `apiUrl` in normal use.
`http://<lan-ip>:3001/api/anki` works on the local network when the API process
is running. `http://<lan-ip>:5173/api/anki` is only the Vite dev proxy and
stops working as soon as `npm run dev` is stopped — do not use it as a
permanent endpoint.

Failed pushes are retried up to three times with 1 s then 2 s backoff. Network
errors, timeouts, HTTP 429 and 5xx responses are retried; 4xx errors such as
401 are not, because the request itself is invalid. Every attempt is logged to
Anki's Debug Console with a `[anki-tracker]` prefix.
