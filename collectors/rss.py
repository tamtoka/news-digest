import logging
import re
from calendar import timegm
from datetime import datetime, timezone
from html import unescape
from urllib.parse import urldefrag, urljoin, urlsplit

import feedparser
import requests


SOURCES = {
    "Python Insider": "https://blog.python.org/rss.xml",
    "GitHub Changelog": "https://blog.github.com/changelog/feed/",
    "Хабр · Python": "https://habr.com/ru/rss/hubs/python/all/",
}
LOG = logging.getLogger(__name__)


def collect(database):
    successful = 0
    for source, url in SOURCES.items():
        try:
            response = requests.get(url, timeout=(5, 12))
            response.raise_for_status()
            feed = feedparser.parse(response.content)
            if not feed.version or (feed.bozo and not feed.entries):
                raise ValueError("некорректная RSS-лента")
            rows = []
            now = datetime.now(timezone.utc)
            for entry in feed.entries:
                title = " ".join(unescape(entry.get("title", "")).split())
                link = urldefrag(urljoin(response.url, entry.get("link", ""))).url
                address = urlsplit(link)
                if not title or not entry.get("link") or address.scheme not in ("https", "http") or not address.hostname:
                    continue
                published = entry.get("published_parsed") or entry.get("updated_parsed")
                date = min(datetime.fromtimestamp(timegm(published), timezone.utc), now) if published else now
                summary = " ".join(unescape(re.sub(r"<[^>]+>", " ", entry.get("summary", ""))).split())
                rows.append((title, link, source, summary[:600], date.isoformat(timespec="seconds")))
        except (requests.RequestException, ValueError, OverflowError) as error:
            LOG.warning("%s: сбор пропущен (%s)", source, error)
            continue
        LOG.info("%s: прочитано %d, добавлено %d", source, len(rows), database.save(rows))
        successful += 1
    return successful
