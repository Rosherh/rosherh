#!/usr/bin/env python3
"""Build an RSS 2.0 feed for the Dev.Rosherh blog on vc.ru (subsite 5810978).

vc.ru has no per-author RSS, so the blog-post-workflow action reads this
generated file instead. Stdlib only, prints the XML to stdout.

Usage: python3 vc_feed.py > vc-feed.xml
"""

import datetime
import email.utils
import json
import sys
import urllib.request
from xml.sax.saxutils import escape

SUBSITE_ID = 5810978
API = f"https://api.vc.ru/v2.8/timeline?subsitesIds={SUBSITE_ID}"
SITE_URL = "https://vc.ru/developer"
FEED_TITLE = "Dev.Rosherh on vc.ru"
FEED_DESC = "Posts by Dev.Rosherh on vc.ru: AI, backend, self-hosting"
UA = "Mozilla/5.0 (compatible; rosherh-vc-feed/1.0; +https://rosherh.ru)"
LIMIT = 20


def fetch_items():
    req = urllib.request.Request(API, headers={"User-Agent": UA, "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        payload = json.load(resp)

    items = []
    for raw in payload.get("result", {}).get("items", []):
        data = raw.get("data") or {}
        if raw.get("type") != "entry":
            continue
        if data.get("subsiteId") != SUBSITE_ID:
            continue
        if data.get("isRemovedByUserRequest"):
            continue
        title = (data.get("title") or "").strip()
        url = (data.get("url") or "").strip()
        if not title or not url:
            continue
        items.append(
            {
                "date": int(data.get("date") or 0),
                "url": url,
                "title": title,
                "summary": (data.get("summaryContent") or "").strip(),
            }
        )

    items.sort(key=lambda x: x["date"], reverse=True)
    return items[:LIMIT]


def rfc822(ts):
    return email.utils.format_datetime(datetime.datetime.fromtimestamp(ts, datetime.timezone.utc))


def render(items):
    out = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<rss version="2.0">',
        "  <channel>",
        f"    <title>{escape(FEED_TITLE)}</title>",
        f"    <link>{escape(SITE_URL)}</link>",
        f"    <description>{escape(FEED_DESC)}</description>",
        "    <language>ru</language>",
        f"    <lastBuildDate>{rfc822(int(datetime.datetime.now(datetime.timezone.utc).timestamp()))}</lastBuildDate>",
    ]
    for it in items:
        out += [
            "    <item>",
            f"      <title>{escape(it['title'])}</title>",
            f"      <link>{escape(it['url'])}</link>",
            f'      <guid isPermaLink="true">{escape(it["url"])}</guid>',
            f"      <pubDate>{rfc822(it['date'])}</pubDate>",
            f"      <description>{escape(it['summary'])}</description>",
            "    </item>",
        ]
    out += ["  </channel>", "</rss>", ""]
    return "\n".join(out)


def main():
    try:
        items = fetch_items()
    except Exception as exc:  # keep the previous feed rather than publishing an empty one
        print(f"vc_feed: {exc}", file=sys.stderr)
        return 1
    if not items:
        print("vc_feed: no items returned", file=sys.stderr)
        return 1
    sys.stdout.write(render(items))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
