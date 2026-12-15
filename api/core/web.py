import re
import xml.etree.ElementTree as ET
from html import unescape
from urllib.parse import urlparse

import httpx

from core.db import add_article

USER_AGENT = "BaltoAI/0.1 (portfolio project; https://github.com/BigBrokko/balto-ai)"
ALLOWED_HOSTS = {"nl.wikipedia.org", "www.nu.nl", "nu.nl"}
NU_FEED = "https://www.nu.nl/rss"
WIKIPEDIA_RANDOM = "https://nl.wikipedia.org/api/rest_v1/page/random/summary"
TIMEOUT = 10
MAX_TEXT = 4000


def is_allowed(url: str) -> bool:
    parsed = urlparse(url)
    return parsed.scheme == "https" and parsed.hostname in ALLOWED_HOSTS


def get(url: str, client: httpx.Client | None = None) -> httpx.Response:
    if not is_allowed(url):
        raise ValueError(f"Not on the allowlist: {url}")
    client = client or httpx.Client()
    response = client.get(url, headers={"User-Agent": USER_AGENT}, timeout=TIMEOUT, follow_redirects=True)
    if not is_allowed(str(response.url)):
        raise ValueError(f"Redirected outside the allowlist: {response.url}")
    response.raise_for_status()
    return response


def strip_html(text: str) -> str:
    text = unescape(re.sub(r"<[^>]+>", " ", text))
    text = re.sub(r"\s+", " ", text)
    return re.sub(r" ([.,!?;:])", r"\1", text).strip()[:MAX_TEXT]


def parse_rss(xml_text: str, source: str) -> list[dict]:
    articles = []
    for item in ET.fromstring(xml_text).iter("item"):
        url = (item.findtext("link") or "").strip()
        title = strip_html(item.findtext("title") or "")
        text = strip_html(item.findtext("description") or "")
        if is_allowed(url) and title and text:
            articles.append({"url": url, "title": title, "source": source, "text": text})
    return articles


def parse_wikipedia_summary(data: dict) -> dict | None:
    if data.get("type") != "standard":
        return None
    url = data.get("content_urls", {}).get("desktop", {}).get("page", "")
    title = strip_html(data.get("title", ""))
    text = strip_html(data.get("extract", ""))
    if not (is_allowed(url) and title and text):
        return None
    return {"url": url, "title": title, "source": "wikipedia", "text": text}


def fetch_nu(client: httpx.Client | None = None) -> list[dict]:
    return parse_rss(get(NU_FEED, client).text, "nu.nl")


def refresh_articles(wikipedia_count: int = 5, client: httpx.Client | None = None) -> int:
    added = 0
    for name, fetch in (("nu.nl", lambda: fetch_nu(client)), ("wikipedia", lambda: fetch_wikipedia(wikipedia_count, client))):
        try:
            articles = fetch()
        except (httpx.HTTPError, ValueError, ET.ParseError) as e:
            print(f"Could not fetch {name}: {e}")
            continue
        for article in articles:
            if add_article(article["url"], article["title"], article["source"], article["text"]):
                added += 1
    return added


def fetch_wikipedia(count: int, client: httpx.Client | None = None) -> list[dict]:
    articles = []
    for _ in range(count):
        article = parse_wikipedia_summary(get(WIKIPEDIA_RANDOM, client).json())
        if article:
            articles.append(article)
    return articles
