# Chalkline

A minimal, self-hosted feed for math/physics blogs: newest post up top with
an excerpt, ten recent titles per blog, and an email whenever something new
goes up. No server, no database — just GitHub Pages + GitHub Actions.

## How it fits together

```
feeds.json          — the list of blogs you follow (edit this to add/remove)
scripts/fetch_feeds.py  — pulls every feed, writes data.json
scripts/send_digest.py  — emails anything in data.json not seen before
data.json            — generated output the site reads (don't hand-edit)
index.html           — the site itself, reads data.json client-side
.github/workflows/update.yml — runs the two scripts on a schedule
```

## 1. Set up the repo

1. Create a new GitHub repo and push this folder to it.
2. Go to **Settings → Pages**, set source to the `main` branch, root folder.
   Your feed will be live at `https://<you>.github.io/<repo>/`.

## 2. Add your blogs

Edit `feeds.json`. Each entry needs:

```json
{
  "name": "Blog title",
  "author": "Who writes it",
  "url": "https://example.com/",
  "feed_url": "https://example.com/feed/",
  "topics": ["topic one", "topic two"],
  "active": true
}
```

Finding `feed_url` for a given blog:
- **Blogger / `*.blogspot.com`** → append `/feeds/posts/default`
- **WordPress (`*.wordpress.com` or self-hosted)** → append `/feed/`
- **Anything else** → check the page source for
  `<link type="application/rss+xml" href="...">`, or try `/rss`, `/atom.xml`,
  `/index.xml`.

Set `"active": false` for a blog you want kept in the archive/UI but skipped
by the fetcher (e.g. one that's gone quiet) — the site will still show its
last 10 posts from whatever `data.json` already has, but the Action won't
keep re-polling it every 6 hours.

## 3. Run the fetcher

Locally, to test:

```bash
pip install -r requirements.txt
python3 scripts/fetch_feeds.py
```

This rewrites `data.json`. Open `index.html` via a local server (not
`file://`, since the browser's `fetch()` needs http) to check it, e.g.:

```bash
python3 -m http.server 8000
# then visit http://localhost:8000
```

## 4. Turn on email notifications

`scripts/send_digest.py` emails you a plain-text digest of any post whose
link isn't yet in `seen_links.json`. To enable it in GitHub Actions, add
these **repo secrets** (Settings → Secrets and variables → Actions):

| Secret | Example |
|---|---|
| `SMTP_HOST` | `smtp.gmail.com` |
| `SMTP_PORT` | `465` |
| `SMTP_USER` | `you@gmail.com` |
| `SMTP_PASS` | a Gmail **app password**, not your real password |
| `DIGEST_TO` | `you@gmail.com` |
| `DIGEST_FROM` | `you@gmail.com` (optional, defaults to `SMTP_USER`) |

If you'd rather use a transactional service (Resend, SendGrid, etc.)
instead of Gmail SMTP, swap the `send_email()` function in
`scripts/send_digest.py` for their API call — the rest of the script
(diffing against `seen_links.json`) stays the same.

Without those secrets set, the script just prints the digest to the Action
log instead of emailing — handy for testing.

## 5. Automation

`.github/workflows/update.yml` runs every 6 hours (edit the cron line to
change that), fetches all active feeds, emails anything new, and commits
the updated `data.json` / `seen_links.json` back to the repo. You can also
trigger it manually from the **Actions** tab (`workflow_dispatch`).

## Notes

- The very first run will treat *every* post currently in each feed as
  "new" and email all of them at once. If you'd rather start clean, run
  `fetch_feeds.py` once locally, then manually create `seen_links.json`
  as an array of every link currently in `data.json`, commit it, and let
  the Action take over from there.
- `data.json` ships pre-populated with real posts from the three seed
  blogs so the site isn't empty on first load — the next Action run will
  overwrite it with live data.
