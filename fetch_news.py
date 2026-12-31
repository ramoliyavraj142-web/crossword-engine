"""Save one day's news (IST) to data/YYYY-MM-DD.json. Re-running adds new articles."""
import argparse
import calendar
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

import feedparser
import trafilatura

IST = timezone(timedelta(hours=5, minutes=30))

HINDU = "https://www.thehindu.com/{}/feeder/default.rss"
EXPRESS = "https://indianexpress.com/section/{}/feed/"
FEEDS = {
    "sports": [HINDU.format("sport"), EXPRESS.format("sports")],
    "entertainment": [HINDU.format("entertainment"), EXPRESS.format("entertainment")],
    "current_affairs": [
        HINDU.format("news/national"), HINDU.format("business"),
        HINDU.format("sci-tech/technology"), EXPRESS.format("india"),
        EXPRESS.format("business"), EXPRESS.format("technology"),
    ],
}
MIN_CHARS = 500  # shorter text is usually a paywall or a video page


def entry_date(entry):
    t = entry.get("published_parsed") or entry.get("updated_parsed")
    if not t:
        return None
    return datetime.fromtimestamp(calendar.timegm(t), IST).date().isoformat()


def article_text(url):
    html = trafilatura.fetch_url(url)
    return (trafilatura.extract(html) or "") if html else ""


def fetch(date, per_feed):
    path = Path("data") / f"{date}.json"
    saved = json.loads(path.read_text(encoding="utf-8")) if path.exists() else []
    seen = {a["url"] for a in saved}

    for topic, urls in FEEDS.items():
        for feed_url in urls:
            entries = feedparser.parse(trafilatura.fetch_url(feed_url) or "").entries
            added = 0
            for e in entries:
                if added >= per_feed:
                    break
                url = e.get("link")
                if not url or url in seen or entry_date(e) != date:
                    continue
                text = article_text(url)
                if len(text) < MIN_CHARS:
                    continue
                saved.append({"title": e.get("title", "").strip(), "url": url,
                              "published_date": date, "topic": topic, "text": text})
                seen.add(url)
                added += 1
            print(f"{feed_url}: {len(entries)} in feed, {added} added")

    path.parent.mkdir(exist_ok=True)
    path.write_text(json.dumps(saved, ensure_ascii=False, indent=2), encoding="utf-8")
    counts = {t: sum(a["topic"] == t for a in saved) for t in FEEDS}
    print(f"\nSaved {len(saved)} articles to {path}: {counts}")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--date", default=datetime.now(IST).date().isoformat())
    p.add_argument("--per-feed", type=int, default=10)
    args = p.parse_args()
    fetch(args.date, args.per_feed)
