from urllib.parse import unquote

import httpx
import pytest

from core import web
from core.web import (
    fetch_nu,
    fetch_wikipedia,
    is_allowed,
    parse_rss,
    parse_wikipedia_summary,
    refresh_articles,
    search_wikipedia,
    strip_html,
)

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


def search_client(results: dict[tuple[str, str], list[dict]], summaries: dict[str, dict], asked: list | None = None) -> httpx.Client:
    def handler(request: httpx.Request) -> httpx.Response:
        url = str(request.url)
        for endpoint in (web.WIKIPEDIA_TITLE_SEARCH, web.WIKIPEDIA_SEARCH):
            if url.startswith(endpoint):
                query = request.url.params["q"]
                if asked is not None:
                    asked.append(query)
                return httpx.Response(200, json={"pages": results.get((endpoint, query), [])})
        return httpx.Response(200, json=summaries[unquote(url.removeprefix(web.WIKIPEDIA_SUMMARY))])
    return httpx.Client(transport=httpx.MockTransport(handler))


def summary(title: str, extract: str, kind: str = "standard") -> dict:
    key = title.replace(" ", "_")
    return {"type": kind, "title": title, "extract": extract,
            "content_urls": {"desktop": {"page": f"https://nl.wikipedia.org/wiki/{key}"}}}


TITLE, PAGE = web.WIKIPEDIA_TITLE_SEARCH, web.WIKIPEDIA_SEARCH
KNOL = summary("Enzo Knol", "Enzo Knol is een Nederlandse youtuber.")
SLAVIC = summary("Slavische talen", "De Slavische talen vormen een taalfamilie.")
ACID = summary("Acid (youtuber)", "Acid is het pseudoniem van een Belgische youtuber.")
GIRLFRIEND = summary("Anna-Livia Smekens", "Anna-Livia Smekens is de vriendin van Nathan van der Gunst, bekend als Acid.")


def test_search_wikipedia_finds_the_article_by_title():
    client = search_client({(TITLE, "enzoknol"): [{"key": "Enzo_Knol", "title": "Enzo Knol"}]}, {"Enzo_Knol": KNOL})

    article = search_wikipedia(["enzoknol"], client)

    assert article is not None
    assert article["title"] == "Enzo Knol"
    assert article["source"] == "wikipedia"


def test_search_wikipedia_ignores_articles_about_something_else():
    client = search_client({(PAGE, "enzoknol"): [{"key": "Slavische_talen"}]}, {"Slavische_talen": SLAVIC})
    assert search_wikipedia(["enzoknol"], client) is None


def test_search_wikipedia_follows_redirects():
    client = search_client(
        {(TITLE, "Nathan van der Gunst"): [{"key": "Acid_(youtuber)", "title": "Acid (youtuber)", "matched_title": "Nathan van der Gunst"}]},
        {"Acid_(youtuber)": ACID},
    )
    article = search_wikipedia(["Nathan van der Gunst"], client)
    assert article is not None
    assert article["title"] == "Acid (youtuber)"


def test_article_about_the_person_beats_an_article_that_mentions_them():
    asked = []
    client = search_client(
        {
            (TITLE, "Nathan van der Gunst"): [],
            (PAGE, "Nathan van der Gunst"): [{"key": "Anna-Livia_Smekens", "title": "Anna-Livia Smekens"}],
            (TITLE, "Acid"): [{"key": "Acid_(youtuber)", "title": "Acid (youtuber)"}],
        },
        {"Anna-Livia_Smekens": GIRLFRIEND, "Acid_(youtuber)": ACID},
        asked,
    )

    article = search_wikipedia(["Nathan van der Gunst", "Acid"], client)

    assert article is not None
    assert article["title"] == "Acid (youtuber)"
    assert asked == ["Nathan van der Gunst", "Nathan van der Gunst", "Acid"]


def test_only_a_mention_is_better_than_nothing():
    client = search_client({(PAGE, "Nathan van der Gunst"): [{"key": "Anna-Livia_Smekens"}]}, {"Anna-Livia_Smekens": GIRLFRIEND})
    article = search_wikipedia(["Nathan van der Gunst"], client)
    assert article is not None
    assert article["title"] == "Anna-Livia Smekens"


def test_search_wikipedia_skips_disambiguation_pages():
    client = search_client(
        {(TITLE, "enzoknol"): [{"key": "Knol"}, {"key": "Enzo_Knol"}]},
        {"Knol": summary("Knol", "Knol kan verwijzen naar:", "disambiguation"), "Enzo_Knol": KNOL},
    )
    article = search_wikipedia(["enzoknol"], client)
    assert article is not None
    assert article["title"] == "Enzo Knol"


def test_search_wikipedia_finds_nothing():
    assert search_wikipedia(["enzoknol"], search_client({}, {})) is None


@pytest.mark.parametrize(("topic", "title", "names", "text", "expected"), [
    ("enzoknol", "Enzo Knol", (), "", web.EXACT),
    ("Acid", "Acid (youtuber)", (), "", web.EXACT),
    ("Nathan van der Gunst", "Acid (youtuber)", ("Nathan van der Gunst",), "", web.EXACT),
    ("pinguins", "Pinguïns", (), "", web.EXACT),
    ("honden", "Hond", (), "", web.CLOSE),
    ("de geschiedenis van Rome", "Romeinse Rijk", (), "De geschiedenis van Rome begon ...", web.MENTIONED),
    ("Nathan van der Gunst", "Anna-Livia Smekens", (), GIRLFRIEND["extract"], web.MENTIONED),
    ("enzoknol", "Slavische talen", (), "De Slavische talen vormen een taalfamilie.", 0),
])
def test_match_score(topic, title, names, text, expected):
    assert web.match_score(topic, {"title": title, "text": text}, names) == expected


def test_refresh_keeps_going_when_one_source_fails(monkeypatch):
    added = []
    monkeypatch.setattr(web, "add_article", lambda url, title, source, text: added.append(title) or True)
    client = client_for({
        web.NU_FEED: lambda r: httpx.Response(500),
        web.WIKIPEDIA_RANDOM: lambda r: httpx.Response(200, json=WIKI),
    })

    assert refresh_articles(wikipedia_count=1, client=client) == 1
    assert added == ["Pinguïns"]
