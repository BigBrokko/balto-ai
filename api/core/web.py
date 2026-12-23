import re
import unicodedata
import xml.etree.ElementTree as ET
from difflib import SequenceMatcher
from html import unescape
from urllib.parse import quote, urlencode, urlparse

import httpx

from core.db import add_article

USER_AGENT = "BaltoAI/0.1 (portfolio project; https://github.com/BigBrokko/balto-ai)"
ALLOWED_HOSTS = {"nl.wikipedia.org", "www.nu.nl", "nu.nl"}
NU_FEED = "https://www.nu.nl/rss"
WIKIPEDIA_RANDOM = "https://nl.wikipedia.org/api/rest_v1/page/random/summary"
WIKIPEDIA_TITLE_SEARCH = "https://nl.wikipedia.org/w/rest.php/v1/search/title"
WIKIPEDIA_SEARCH = "https://nl.wikipedia.org/w/rest.php/v1/search/page"
WIKIPEDIA_SUMMARY = "https://nl.wikipedia.org/api/rest_v1/page/summary/"
SEARCH_RESULTS = 3
TITLE_SIMILARITY = 0.8
EXACT, CLOSE, MENTIONED = 3, 2, 1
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


def normalize(text: str) -> str:
    text = unicodedata.normalize("NFKD", text.lower())
    return "".join(c for c in text if c.isalnum())


def significant_words(text: str) -> set[str]:
    return {w for w in (normalize(part) for part in re.split(r"\W+", text)) if len(w) >= 4}


def title_score(topic: str, title: str) -> int:
    wanted, name = normalize(topic), normalize(re.sub(r"\s*\(.*?\)", "", title))
    if not wanted or not name:
        return 0
    if wanted == name:
        return EXACT
    if wanted in name or (len(name) >= 4 and name in wanted):
        return CLOSE
    return CLOSE if SequenceMatcher(None, wanted, name).ratio() >= TITLE_SIMILARITY else 0


def match_score(topic: str, article: dict, names: tuple[str, ...] = ()) -> int:
    best = max(title_score(topic, name) for name in (article["title"], *names))
    if best:
        return best
    words = significant_words(topic)
    return MENTIONED if words and words <= significant_words(f"{article['title']} {article['text']}") else 0


def search_wikipedia(topics: list[str], client: httpx.Client | None = None) -> dict | None:
    best, best_score = None, 0
    seen: set[str] = set()
    for topic in topics:
        query = urlencode({"q": topic, "limit": SEARCH_RESULTS})
        for endpoint in (WIKIPEDIA_TITLE_SEARCH, WIKIPEDIA_SEARCH):
            for page in get(f"{endpoint}?{query}", client).json().get("pages", []):
                key = page.get("key")
                if not key or key in seen:
                    continue
                seen.add(key)
                article = parse_wikipedia_summary(get(WIKIPEDIA_SUMMARY + quote(key, safe=""), client).json())
                if not article:
                    continue
                names = tuple(n for n in (page.get("title"), page.get("matched_title")) if n)
                score = max(match_score(t, article, names) for t in topics)
                if score > best_score:
                    best, best_score = article, score
                if best_score == EXACT:
                    return best
        if best_score >= CLOSE:
            return best
    return best


def fetch_wikipedia(count: int, client: httpx.Client | None = None) -> list[dict]:
    articles = []
    for _ in range(count):
        article = parse_wikipedia_summary(get(WIKIPEDIA_RANDOM, client).json())
        if article:
            articles.append(article)
    return articles
