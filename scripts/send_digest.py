#!/usr/bin/env python3
"""
Compares data.json against seen_links.json (the state from the previous run),
emails a digest of any genuinely new posts, then updates seen_links.json.

Reads SMTP config from environment variables (set as GitHub Actions secrets):
  SMTP_HOST, SMTP_PORT, SMTP_USER, SMTP_PASS, DIGEST_TO, DIGEST_FROM

If SMTP_USER / SMTP_PASS are not set, the script prints what it would have
sent and exits without emailing — safe to run locally to test.
"""
import json
import os
import smtplib
from email.mime.text import MIMEText
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_PATH = ROOT / "data.json"
SEEN_PATH = ROOT / "seen_links.json"


def load_seen() -> set:
    if SEEN_PATH.exists():
        return set(json.loads(SEEN_PATH.read_text()))
    return set()


def save_seen(links: set) -> None:
    SEEN_PATH.write_text(json.dumps(sorted(links), indent=2))


def build_digest_text(new_posts: list) -> str:
    lines = [f"{len(new_posts)} new post(s) since the last check:\n"]
    for p in new_posts:
        lines.append(f"— {p['blog']}")
        lines.append(f"  {p['title']}")
        lines.append(f"  {p['link']}")
        if p.get("date"):
            lines.append(f"  {p['date'][:10]}")
        lines.append("")
    return "\n".join(lines)


def send_email(subject: str, body: str) -> None:
    host = os.environ.get("SMTP_HOST", "smtp.gmail.com")
    port = int(os.environ.get("SMTP_PORT", "465"))
    user = os.environ.get("SMTP_USER")
    password = os.environ.get("SMTP_PASS")
    to_addr = os.environ.get("DIGEST_TO")
    from_addr = os.environ.get("DIGEST_FROM", user)

    if not user or not password or not to_addr:
        print("[info] SMTP_USER / SMTP_PASS / DIGEST_TO not set — printing digest instead of emailing.\n")
        print(body)
        return

    msg = MIMEText(body)
    msg["Subject"] = subject
    msg["From"] = from_addr
    msg["To"] = to_addr

    with smtplib.SMTP_SSL(host, port) as server:
        server.login(user, password)
        server.sendmail(from_addr, [to_addr], msg.as_string())
    print(f"Sent digest to {to_addr}: {subject}")


def main() -> None:
    data = json.loads(DATA_PATH.read_text())
    seen = load_seen()

    new_posts = []
    for blog in data["blogs"]:
        for post in blog["posts"]:
            if post["link"] not in seen:
                new_posts.append({**post, "blog": blog["name"]})

    if not new_posts:
        print("No new posts since last run.")
        return

    subject = (
        f"{len(new_posts)} new post" + ("s" if len(new_posts) != 1 else "")
        + " on your math feed"
    )
    send_email(subject, build_digest_text(new_posts))

    seen |= {p["link"] for p in new_posts}
    save_seen(seen)


if __name__ == "__main__":
    main()
