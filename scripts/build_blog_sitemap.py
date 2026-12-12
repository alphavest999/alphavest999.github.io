#!/usr/bin/env python3
"""Build blog/sitemap.xml from the articles Soro publishes to solomonawusah.com/blog/."""
import json
import urllib.request
from pathlib import Path
from urllib.parse import quote
from xml.sax.saxutils import escape

API = "https://app.trysoro.com/api/embed/3f9f5825-b834-477b-97bb-8206aa67592a/articles?page={}"
BLOG = "https://solomonawusah.com/blog/"
OUT = Path(__file__).resolve().parent.parent / "blog" / "sitemap.xml"


def fetch(page):
    req = urllib.request.Request(API.format(page), headers={"User-Agent": "blog-sitemap-builder"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def main():
    articles, page, total = [], 1, 1
    while page <= total:
        data = fetch(page)
        total = data.get("totalPages") or 1
        articles += data.get("articles") or []
        page += 1
    if not articles:
        raise SystemExit("Soro returned no articles; leaving the sitemap unchanged.")

    newest = max(a["isoDate"][:10] for a in articles)
    rows = [f"  <url><loc>{BLOG}</loc><lastmod>{newest}</lastmod></url>"]
    for a in sorted(articles, key=lambda a: a["isoDate"], reverse=True):
        loc = escape(f"{BLOG}?post={quote(a['slug'])}")
        rows.append(f"  <url><loc>{loc}</loc><lastmod>{a['isoDate'][:10]}</lastmod></url>")
    xml = ('<?xml version="1.0" encoding="UTF-8"?>\n'
           '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
           + "\n".join(rows) + "\n</urlset>\n")
    OUT.write_text(xml, encoding="utf-8")
    print(f"Wrote {len(articles)} articles to {OUT}")


if __name__ == "__main__":
    main()
