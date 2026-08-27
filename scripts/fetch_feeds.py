#!/usr/bin/env python3
"""
Reads feeds.json, pulls every feed, and writes data.json with:
  - the single newest post across all blogs (with a ~200-word excerpt)
  - the 10 most recent post titles per blog

Run manually with:  python3 scripts/fetch_feeds.py
Run automatically by .github/workflows/update.yml on a schedule.
"""
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

import feedparser

ROOT = Path(__file__).resolve().parent.parent
FEEDS_PATH = ROOT / "feeds.json"
DATA_PATH = ROOT / "data.json"

POSTS_PER_BLOG = 10
EXCERPT_WORD_LIMIT = 200


def strip_html(html: str) -> str:
    """Very small HTML-to-text cleaner — good enough for RSS/Atom summaries."""
    if not html:
        return ""
    text = re.sub(r"<[^>]+>", " ", html)
    text = re.sub(r"\s+", " ", text).strip()
    return text


def excerpt(text: str, word_limit: int = EXCERPT_WORD_LIMIT) -> str:
    words = text.split()
    if len(words) <= word_limit:
        return text
    return " ".join(words[:word_limit]).rstrip(",.;:") + "…"


def entry_datetime(entry) -> datetime:
    parsed = entry.get("published_parsed") or entry.get("updated_parsed")
    if parsed:
        return datetime(*parsed[:6], tzinfo=timezone.utc)
    # Fall back to epoch so undated entries sort last, not first.
    return datetime(1970, 1, 1, tzinfo=timezone.utc)


def fetch_blog(blog: dict) -> dict:
    parsed = feedparser.parse(blog["feed_url"])
    entries = sorted(parsed.entries, key=entry_datetime, reverse=True)

    posts = []
    for e in entries[:POSTS_PER_BLOG]:
        dt = entry_datetime(e)
        summary_html = e.get("summary", "") or (
            e.get("content", [{}])[0].get("value", "") if e.get("content") else ""
        )
        posts.append(
            {
                "title": e.get("title", "(untitled)"),
                "link": e.get("link", blog["url"]),
                "date": dt.isoformat() if dt.year > 1970 else None,
                "excerpt": excerpt(strip_html(summary_html)),
            }
        )

    return {
        "name": blog["name"],
        "author": blog.get("author", ""),
        "url": blog["url"],
        "topics": blog.get("topics", []),
        "posts": posts,
    }


def main() -> None:
    feeds = json.loads(FEEDS_PATH.read_text())
    active_feeds = [f for f in feeds if f.get("active", True)]

    blogs = []
    for blog in active_feeds:
        try:
            blogs.append(fetch_blog(blog))
        except Exception as exc:  # noqa: BLE001 — one bad feed shouldn't kill the run
            print(f"[warn] failed to fetch {blog['name']!r}: {exc}", file=sys.stderr)

    # Find the single newest post across every blog for the "latest" spot.
    latest = None
    for blog in blogs:
        if not blog["posts"]:
            continue
        candidate = blog["posts"][0]
        if candidate["date"] is None:
            continue
        if latest is None or candidate["date"] > latest["date"]:
            latest = {**candidate, "blog": blog["name"], "blog_url": blog["url"]}

    data = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "latest_post": latest,
        "blogs": blogs,
    }

    DATA_PATH.write_text(json.dumps(data, indent=2, ensure_ascii=False))
    print(f"Wrote {DATA_PATH} — {len(blogs)} blogs, latest: {latest['title'] if latest else 'none'}")


if __name__ == "__main__":
    main()
