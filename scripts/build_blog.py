#!/usr/bin/env python3
"""Turn the articles Soro publishes into standalone pages on solomonawusah.com.

For every article Soro has published this writes:
  blog/<slug>/index.html  a complete page Google can read without running JavaScript
  blog/sitemap.xml        every article page, with its publish date
  blog/articles.json      the slugs, so /blog/?post=<slug> can forward to /blog/<slug>/
  blog/latest/index.html  a compact list of the newest articles, embedded on the Google Sites
  blog/llms.txt           a plain summary of every article for AI tools
  blog/index.html         (between its BLOG-DATA / BLOG-LIST markers) Blog data and a plain
                          article list, so crawlers and AI tools that skip JavaScript see the posts

--changed-out FILE writes the addresses of new or changed pages to FILE;
--ping FILE sends those addresses to IndexNow (Bing, Yandex, Seznam, Naver...).
"""
import html
import json
import re
import sys
import urllib.request
from pathlib import Path
from urllib.parse import quote

TOKEN = "3f9f5825-b834-477b-97bb-8206aa67592a"
API = f"https://app.trysoro.com/api/embed/{TOKEN}"
SITE = "https://solomonawusah.com"
BLOG = f"{SITE}/blog/"
AUTHOR = "Dr. Solomon Chukwuemeka Awusah"
AUTHOR_ID = f"{SITE}/solomon-awusah/#person"
INDEXNOW_KEY = "873f1cfe5ec350fc321db56d30d540f2"

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "blog"
SLUG_OK = re.compile(r"^[a-z0-9][a-z0-9-]{0,150}$")


def get(path):
    req = urllib.request.Request(API + path, headers={"User-Agent": "solomonawusah-blog-builder"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def list_articles():
    articles, page, total = [], 1, 1
    while page <= total:
        data = get(f"/articles?page={page}")
        total = data.get("totalPages") or 1
        articles += data.get("articles") or []
        page += 1
    return articles


def clean(content):
    """Keep Soro's article HTML but drop anything that could run code."""
    content = re.sub(r"(?is)<(script|style|iframe|object|embed|form)\b.*?</\1\s*>", "", content)
    content = re.sub(r"(?is)<(script|iframe|object|embed|link|meta)\b[^>]*>", "", content)
    content = re.sub(r"(?i)\s+on[a-z]+\s*=\s*(\"[^\"]*\"|'[^']*'|[^\s>]+)", "", content)
    content = re.sub(r"(?i)(href|src)\s*=\s*([\"'])\s*javascript:[^\"']*\2", r'\1="#"', content)
    return content


def e(text):
    return html.escape(text or "", quote=True)


def page_html(a, others):
    url = f"{BLOG}{a['slug']}/"
    day = a["isoDate"][:10]
    ld = {
        "@context": "https://schema.org",
        "@type": "BlogPosting",
        "headline": a["title"],
        "description": a.get("excerpt") or "",
        "image": [a["image"]] if a.get("image") else [],
        "datePublished": a["isoDate"],
        "dateModified": a["isoDate"],
        "mainEntityOfPage": url,
        "url": url,
        "author": {"@type": "Person", "@id": AUTHOR_ID, "name": AUTHOR, "url": f"{SITE}/solomon-awusah/"},
        "publisher": {"@type": "Person", "@id": AUTHOR_ID, "name": AUTHOR},
    }
    more = "\n".join(
        f'      <li><a href="{BLOG}{o["slug"]}/">{e(o["title"])}</a></li>' for o in others[:5]
    )
    ld_json = json.dumps(ld, ensure_ascii=False, indent=2).replace("</", "<\\/")
    image = (
        f'  <img class="hero" src="{e(a["image"])}" alt="{e(a["title"])}" width="1536" height="1024">\n'
        if a.get("image") else ""
    )
    og_image = f'<meta property="og:image" content="{e(a["image"])}">\n' if a.get("image") else ""
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="color-scheme" content="light">
<title>{e(a["title"])} | {e(AUTHOR)}</title>
<meta name="description" content="{e(a.get("excerpt"))}">
<meta name="author" content="{e(AUTHOR)}">
<link rel="canonical" href="{url}">
<link rel="alternate" type="text/markdown" title="llms.txt" href="{BLOG}llms.txt">
<meta property="og:type" content="article">
<meta property="og:title" content="{e(a["title"])}">
<meta property="og:description" content="{e(a.get("excerpt"))}">
<meta property="og:url" content="{url}">
{og_image}<meta property="article:published_time" content="{e(a["isoDate"])}">
<meta name="twitter:card" content="summary_large_image">
<script type="application/ld+json">
{ld_json}
</script>
<style>
  :root {{ color-scheme: light; --bg:#f7f7f5; --ink:#1d2433; --muted:#5a6375; --accent:#1f5f8b; --line:#e3e5ea; }}
  * {{ box-sizing:border-box; }}
  body {{ margin:0; background:var(--bg); color:var(--ink); font:18px/1.7 Georgia, "Times New Roman", serif; }}
  main {{ max-width:720px; margin:0 auto; padding:40px 18px 72px; }}
  nav a, .meta, .more {{ font-family:system-ui, -apple-system, "Segoe UI", sans-serif; }}
  nav a {{ color:var(--accent); text-decoration:none; font-size:15px; }}
  h1 {{ font-size:36px; line-height:1.2; margin:18px 0 10px; }}
  .meta {{ color:var(--muted); font-size:15px; margin:0 0 24px; }}
  .meta a {{ color:inherit; }}
  .hero {{ width:100%; height:auto; border-radius:12px; margin:0 0 28px; display:block; }}
  article h2 {{ font-size:26px; line-height:1.3; margin:40px 0 12px; }}
  article h3 {{ font-size:21px; margin:28px 0 8px; }}
  article a {{ color:var(--accent); }}
  article li {{ margin:6px 0; }}
  .more {{ border-top:1px solid var(--line); margin-top:48px; padding-top:24px; font-size:16px; }}
  .more h2 {{ font-size:14px; letter-spacing:.06em; text-transform:uppercase; color:var(--muted); margin:0 0 10px; }}
  .more ul {{ padding-left:18px; margin:0; }}
  .more a {{ color:var(--accent); }}
</style>
</head>
<body>
<main>
  <nav><a href="{BLOG}">&larr; All articles</a></nav>
  <h1>{e(a["title"])}</h1>
  <p class="meta">By <a href="{SITE}/solomon-awusah/">{e(AUTHOR)}</a> &middot; <time datetime="{day}">{e(a.get("date") or day)}</time></p>
{image}  <article>
{clean(a["content"])}
  </article>
  <section class="more">
    <h2>More articles</h2>
    <ul>
{more}
    </ul>
  </section>
</main>
</body>
</html>
"""


def sitemap(articles):
    newest = max(a["isoDate"][:10] for a in articles)
    rows = [f"  <url><loc>{BLOG}</loc><lastmod>{newest}</lastmod></url>"]
    for a in articles:
        rows.append(f"  <url><loc>{BLOG}{quote(a['slug'])}/</loc><lastmod>{a['isoDate'][:10]}</lastmod></url>")
    return ('<?xml version="1.0" encoding="UTF-8"?>\n'
            '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
            + "\n".join(rows) + "\n</urlset>\n")


def latest_html(articles, count=10):
    """A small list of the newest articles, for embedding on other sites (Google Sites)."""
    items = "\n".join(
        f'  <li><a href="{BLOG}{quote(a["slug"])}/" target="_blank" rel="noopener">{e(a["title"])}</a>'
        f'<span>{e(a.get("date") or a["isoDate"][:10])}</span></li>'
        for a in articles[:count])
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="noindex, follow">
<meta name="color-scheme" content="light">
<title>Latest articles | {e(AUTHOR)}</title>
<link rel="canonical" href="{BLOG}">
<link rel="alternate" type="text/markdown" title="llms.txt" href="{BLOG}llms.txt">
<style>
  :root {{ color-scheme: light; }}
  body {{ margin: 0; padding: 4px 2px; background: #fff; color: #1f2933;
         font: 16px/1.45 Georgia, "Times New Roman", serif; }}
  ul {{ list-style: none; margin: 0; padding: 0; }}
  li {{ padding: 9px 0; border-bottom: 1px solid #e5e7eb; }}
  a {{ color: #0b3d66; text-decoration: none; font-weight: bold; }}
  a:hover {{ text-decoration: underline; }}
  span {{ display: block; color: #6b7280; font-size: 13px; margin-top: 2px; }}
  p {{ margin: 12px 0 0; font-size: 14px; }}
</style>
</head>
<body>
<ul>
{items}
</ul>
<p><a href="{BLOG}" target="_blank" rel="noopener">All articles on solomonawusah.com/blog &rarr;</a></p>
</body>
</html>
"""


def blog_llms(articles):
    """A plain-text guide to the blog for AI tools (see llmstxt.org)."""
    lines = [f"# Blog of {AUTHOR}", "",
             f"> Articles by {AUTHOR}, CEO and Executive Strategist of EPM Logistics Consulting and "
             "President of Vesters Edge Real Estate Development and Management Company, on leadership, "
             "healthcare operations, logistics and real estate. New articles are published several times a week.", "",
             f"- [Full profile summary for AI tools]({SITE}/llms.txt)",
             f"- [Personal page and background]({SITE}/solomon-awusah/)", "", "## Articles", ""]
    for a in articles:
        ex = " ".join((a.get("excerpt") or "").split())
        lines.append(f"- [{a['title']}]({BLOG}{a['slug']}/) ({a['isoDate'][:10]})" + (f": {ex}" if ex else ""))
    return "\n".join(lines) + "\n"


def fill_index(text, articles):
    """Put Blog data and a no-JavaScript article list between the markers in blog/index.html."""
    ld = {
        "@context": "https://schema.org",
        "@type": "Blog",
        "@id": f"{BLOG}#blog",
        "url": BLOG,
        "name": f"Blog of {AUTHOR}",
        "description": f"Articles by {AUTHOR} on leadership, healthcare operations, logistics and real estate.",
        "inLanguage": "en",
        "author": {"@type": "Person", "@id": AUTHOR_ID, "name": AUTHOR, "url": f"{SITE}/solomon-awusah/"},
        "publisher": {"@type": "Person", "@id": AUTHOR_ID, "name": AUTHOR},
        "blogPost": [{"@type": "BlogPosting", "headline": a["title"], "url": f"{BLOG}{a['slug']}/",
                      "datePublished": a["isoDate"], "author": {"@id": AUTHOR_ID}} for a in articles],
    }
    data = ('<script type="application/ld+json">\n'
            + json.dumps(ld, indent=1, ensure_ascii=False).replace("</", "<\\/") + "\n</script>")
    items = "\n".join(f'      <li><a href="{BLOG}{a["slug"]}/">{e(a["title"])}</a></li>' for a in articles)
    listing = f"<noscript>\n    <ul>\n{items}\n    </ul>\n  </noscript>"
    for name, body in (("BLOG-DATA", data), ("BLOG-LIST", listing)):
        text = re.sub(rf"(<!-- {name}:START[^>]*-->).*?(\s*<!-- {name}:END -->)",
                      lambda m: m.group(1) + "\n" + body + m.group(2), text, count=1, flags=re.S)
    return text


def write_if_changed(path, text, changed):
    path.parent.mkdir(parents=True, exist_ok=True)
    if not path.exists() or path.read_text(encoding="utf-8") != text:
        path.write_text(text, encoding="utf-8")
        changed.append(path)


def indexnow(urls):
    body = json.dumps({
        "host": "solomonawusah.com",
        "key": INDEXNOW_KEY,
        "keyLocation": f"{SITE}/{INDEXNOW_KEY}.txt",
        "urlList": urls,
    }).encode()
    req = urllib.request.Request("https://api.indexnow.org/indexnow", data=body,
                                 headers={"Content-Type": "application/json; charset=utf-8"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            print(f"IndexNow: {r.status} for {len(urls)} URL(s)")
    except Exception as err:  # a failed ping must not fail the build
        print(f"IndexNow failed: {err}")


def main():
    if "--ping" in sys.argv:
        urls = Path(sys.argv[sys.argv.index("--ping") + 1]).read_text().split()
        if urls:
            indexnow(urls)
        return
    listed = [a for a in list_articles() if SLUG_OK.match(a.get("slug") or "")]
    if not listed:
        raise SystemExit("Soro returned no articles; leaving the blog unchanged.")
    articles = []
    for a in listed:
        full = get(f"/articles/{quote(a['slug'])}")
        if full and full.get("content"):
            articles.append({**a, **full})
    articles.sort(key=lambda a: a["isoDate"], reverse=True)

    changed = []
    for a in articles:
        others = [o for o in articles if o["slug"] != a["slug"]]
        write_if_changed(OUT / a["slug"] / "index.html", page_html(a, others), changed)
    write_if_changed(OUT / "sitemap.xml", sitemap(articles), changed)
    write_if_changed(OUT / "latest" / "index.html", latest_html(articles), changed)
    write_if_changed(OUT / "llms.txt", blog_llms(articles), changed)
    index = OUT / "index.html"
    write_if_changed(index, fill_index(index.read_text(encoding="utf-8"), articles), changed)
    write_if_changed(OUT / "articles.json",
                     json.dumps([a["slug"] for a in articles], indent=0) + "\n", changed)

    print(f"{len(articles)} articles; {len(changed)} file(s) changed")
    page_urls = [f"{BLOG}{p.parent.name}/" for p in changed
                 if p.name == "index.html" and p.parent.name not in ("latest", "blog")]
    if "--changed-out" in sys.argv and page_urls:
        Path(sys.argv[sys.argv.index("--changed-out") + 1]).write_text("\n".join(page_urls + [BLOG]) + "\n")

if __name__ == "__main__":
    main()
