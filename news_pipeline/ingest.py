"""Ingest user-selected public RSS metadata. No article scraping."""
import hashlib
import html
import json
import re
import ssl
from urllib.request import Request, urlopen
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlparse
from .models import Article

class TextExtractor(HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts = []
    def handle_data(self, data):
        self.parts.append(data)

def plain_text(value):
    parser = TextExtractor()
    parser.feed(value or "")
    return re.sub(r"\s+", " ", html.unescape(" ".join(parser.parts))).strip()

def load_samples(path: Path):
    return [Article.model_validate(a) for a in json.loads(path.read_text(encoding="utf-8"))]

def ingest_rss(url, limit=5):
    import feedparser
    import certifi
    if urlparse(url).scheme not in ("http", "https"):
        raise ValueError("Provide an HTTP(S) public RSS feed URL.")
    # CLI is for trusted, user-supplied public feed URLs; not a public fetch endpoint.
    context = ssl.create_default_context()
    context.load_verify_locations(cafile=certifi.where())
    request = Request(url, headers={"User-Agent": "NewsIntelligencePipeline/2.0"})
    try:
        with urlopen(request, context=context, timeout=15) as response:
            raw = response.read(2_000_001)
    except OSError as exc:
        raise ValueError(f"RSS retrieval failed: {exc}") from exc
    if len(raw) > 2_000_000:
        raise ValueError("RSS feed exceeds the 2 MB local input limit.")
    feed = feedparser.parse(raw)
    if not feed.entries:
        raise ValueError(f"Feed has no readable entries. Parser: {feed.get('bozo_exception', 'no details')}")
    source = feed.feed.get("title", urlparse(url).netloc)
    articles, seen = [], set()
    for entry in feed.entries:
        link = entry.get("link", "")
        excerpt = plain_text(entry.get("summary", entry.get("description", "")))
        title = plain_text(entry.get("title", ""))
        if not title or not excerpt or link in seen or urlparse(link).scheme not in ("https", "http"):
            continue
        seen.add(link)
        articles.append(Article(id=hashlib.sha256(link.encode()).hexdigest()[:12], title=title[:500],
                                source=source, url=link, excerpt=excerpt[:12000],
                                published=entry.get("published", "")))
        if len(articles) >= limit:
            break
    if not articles:
        raise ValueError("Feed has no entries with a valid link and excerpt.")
    return articles
