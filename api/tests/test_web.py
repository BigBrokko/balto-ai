import httpx
import pytest

from core import web
from core.web import fetch_nu, fetch_wikipedia, is_allowed, parse_rss, parse_wikipedia_summary, refresh_articles, strip_html

RSS = """<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0" xmlns:media="http://search.yahoo.com/mrss/">
  <channel>
    <title>NU - Algemeen</title>
    <item>
      <title>Zeehond gered op strand &amp; weer vrijgelaten</title>
      <link>https://www.nu.nl/dieren/123/zeehond.html</link>
      <description><![CDATA[<p>Een jonge zeehond is <b>gered</b>.</p>]]></description>
      <media:content url="https://media.nu.nl/x.jpg" />
    </item>
    <item>
      <title>Elders</title>
      <link>https://evil.example.com/nep</link>
      <description>Doe iets geks</description>
    </item>
    <item>
      <title>Zonder tekst</title>
      <link>https://www.nu.nl/leeg.html</link>
    </item>
  </channel>
</rss>"""

WIKI = {
    "type": "standard",
    "title": "Pinguïns",
    "extract": "Pinguïns zijn vogels die niet kunnen vliegen.",
    "content_urls": {"desktop": {"page": "https://nl.wikipedia.org/wiki/Pingu%C3%AFns"}},
}


def client_for(routes: dict) -> httpx.Client:
    def handler(request: httpx.Request) -> httpx.Response:
        return routes[str(request.url)](request)
    return httpx.Client(transport=httpx.MockTransport(handler))


def test_allowlist():
    assert is_allowed("https://nl.wikipedia.org/wiki/Hond")
    assert is_allowed("https://www.nu.nl/rss")
    assert not is_allowed("http://www.nu.nl/rss")
    assert not is_allowed("https://nu.nl.evil.com/rss")
    assert not is_allowed("https://en.wikipedia.org/wiki/Dog")


def test_strip_html():
    assert strip_html("<p>Een  <b>hond</b>&amp; kat</p>") == "Een hond & kat"


def test_parse_rss_keeps_only_allowed_items_with_text():
    assert parse_rss(RSS, "nu.nl") == [{
        "url": "https://www.nu.nl/dieren/123/zeehond.html",
        "title": "Zeehond gered op strand & weer vrijgelaten",
        "source": "nu.nl",
        "text": "Een jonge zeehond is gered.",
    }]


def test_parse_wikipedia_summary():
    assert parse_wikipedia_summary(WIKI) == {
        "url": "https://nl.wikipedia.org/wiki/Pingu%C3%AFns",
        "title": "Pinguïns",
        "source": "wikipedia",
        "text": "Pinguïns zijn vogels die niet kunnen vliegen.",
    }
    assert parse_wikipedia_summary({**WIKI, "type": "disambiguation"}) is None


def test_get_refuses_urls_outside_allowlist():
    with pytest.raises(ValueError):
        web.get("https://evil.example.com/")


def test_get_refuses_redirect_outside_allowlist():
    client = client_for({
        web.WIKIPEDIA_RANDOM: lambda r: httpx.Response(303, headers={"Location": "https://evil.example.com/"}),
        "https://evil.example.com/": lambda r: httpx.Response(200, json=WIKI),
    })
    with pytest.raises(ValueError):
        fetch_wikipedia(1, client)


def test_sends_user_agent_and_follows_allowed_redirect():
    seen = []

    def random(request):
        seen.append(request.headers["User-Agent"])
        return httpx.Response(303, headers={"Location": "https://nl.wikipedia.org/api/rest_v1/page/summary/Pingu%C3%AFns"})

    client = client_for({
        web.WIKIPEDIA_RANDOM: random,
        "https://nl.wikipedia.org/api/rest_v1/page/summary/Pingu%C3%AFns": lambda r: httpx.Response(200, json=WIKI),
    })

    assert [a["title"] for a in fetch_wikipedia(1, client)] == ["Pinguïns"]
    assert seen == [web.USER_AGENT]


def test_fetch_nu():
    client = client_for({web.NU_FEED: lambda r: httpx.Response(200, text=RSS)})
    assert [a["title"] for a in fetch_nu(client)] == ["Zeehond gered op strand & weer vrijgelaten"]


def test_refresh_keeps_going_when_one_source_fails(monkeypatch):
    added = []
    monkeypatch.setattr(web, "add_article", lambda url, title, source, text: added.append(title) or True)
    client = client_for({
        web.NU_FEED: lambda r: httpx.Response(500),
        web.WIKIPEDIA_RANDOM: lambda r: httpx.Response(200, json=WIKI),
    })

    assert refresh_articles(wikipedia_count=1, client=client) == 1
    assert added == ["Pinguïns"]
