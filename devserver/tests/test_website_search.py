"""website_search: curated live search/read - parsers, allowlist, fail-safes."""
from my_app.services import website_search as WS


KUBI_FIXTURE = (
    '<div class="views-row result-item" data-counter="1">'
    '<p class="result-headline"><a href="/artikel/kuenste-natur" hreflang="de">'
    '<em>K\u00fcnste</em>, Natur, Nachhaltigkeit</a></p>'
    '<p class="result-from"><span class="result-cite">Von <a href="/autorinnen/goehler">'
    'Goehler, Adrienne</a></span> <span class="result-pub-year">(2020)</span></p>'
    '<p class="result-excerpt">\u2026 mit der kulturellen Dimension \u2026</p></div>'
    '<div class="views-row result-item" data-counter="2">'
    '<p class="result-headline"><a href="/artikel/zweiter">Zweiter Titel</a></p>'
    '<p class="result-excerpt">Text</p></div>'
)

RSS_FIXTURE = (
    '<?xml version="1.0" encoding="utf-8"?><rss version="2.0"><channel>'
    "<title>Search</title>"
    "<item><title>Decolonisation as Sankofa</title>"
    "<link>https://www.explore-vc.org/en/edu/sankofa.html</link>"
    "<description><![CDATA[<p>Art education in <b>Ghana</b></p>]]></description></item>"
    "</channel></rss>"
)

FAKE_SOURCES = [
    {
        "id": "kubi-online",
        "label": "kubi-online (German)",
        "base_url": "https://www.kubi-online.de",
        "search_url": "https://www.kubi-online.de/suche?search_api_fulltext={query}",
        "parser": "drupal_search_api",
        "license_note": "CC BY-NC-ND 4.0",
    },
    {
        "id": "explore-vc",
        "label": "Exploring Visual Cultures",
        "base_url": "https://www.explore-vc.org",
        "search_url": "https://www.explore-vc.org/en/search.feed?q={query}&type=rss",
        "parser": "rss_feed",
        "license_note": "",
    },
]


def test_kubi_parser_extracts_structured_hits(monkeypatch):
    monkeypatch.setattr(WS, "_load_sources", lambda: FAKE_SOURCES)
    monkeypatch.setattr(WS, "_fetch", lambda url: KUBI_FIXTURE)
    out = WS.search("kubi-online", "Nachhaltigkeit")
    assert "K\u00fcnste, Natur, Nachhaltigkeit (Goehler, Adrienne - 2020)" in out
    assert "https://www.kubi-online.de/artikel/kuenste-natur" in out
    assert "Zweiter Titel" in out
    assert "CC BY-NC-ND 4.0" in out
    assert "read_webpage" in out


def test_rss_parser_extracts_items(monkeypatch):
    monkeypatch.setattr(WS, "_load_sources", lambda: FAKE_SOURCES)
    monkeypatch.setattr(WS, "_fetch", lambda url: RSS_FIXTURE)
    out = WS.search("explore-vc", "decolonial")
    assert "Decolonisation as Sankofa" in out
    assert "https://www.explore-vc.org/en/edu/sankofa.html" in out
    assert "Art education in Ghana" in out


def test_unknown_site_and_unconfigured(monkeypatch):
    monkeypatch.setattr(WS, "_load_sources", lambda: FAKE_SOURCES)
    assert "unknown site_id" in WS.search("wikipedia", "x")
    monkeypatch.setattr(WS, "_load_sources", lambda: [])
    assert "no external sites are configured" in WS.search("kubi-online", "x")


def test_read_page_allowlist(monkeypatch):
    monkeypatch.setattr(WS, "_load_sources", lambda: FAKE_SOURCES)
    out = WS.read_page("https://evil.example.org/wp")
    assert out.startswith("Error: this page is not on a configured site")

    html = (
        "<html><head><title>Artikel</title><script>nav()</script></head>"
        "<body><div>Haupttext der Seite.</div><style>.x{}</style></body></html>"
    )
    monkeypatch.setattr(WS, "_fetch", lambda url: html)
    out = WS.read_page("https://www.kubi-online.de/artikel/x")
    assert "PAGE: Artikel" in out
    assert "Haupttext der Seite." in out
    assert "nav()" not in out and ".x{}" not in out
    assert "LICENSE: CC BY-NC-ND 4.0" in out


def test_read_page_truncates(monkeypatch):
    monkeypatch.setattr(WS, "_load_sources", lambda: FAKE_SOURCES)
    monkeypatch.setattr(WS, "_fetch", lambda url: "<html><body>" + "wort " * 5000 + "</body></html>")
    out = WS.read_page("https://www.kubi-online.de/artikel/lang", max_chars=1000)
    assert "[...truncated]" in out


# -- image weaving (read_webpage with_images) ---------------------------------

IMG_PAGE = (
    "<html><head><title>Gallery</title></head><body>"
    "<main><h1>Water Bodies</h1>"
    "<p>Commentary before the picture.</p>"
    '<img src="/images/evc/logo.svg">'
    '<img src="/images/art/piece1.jpg" alt="Installation view">'
    "<p>Fig. 1: The installation from the entrance.</p>"
    '<img src="https://cdn.elsewhere.net/x.jpg" alt="External piece">'
    "<p>Closing interpretation.</p></main></body></html>"
)


def test_read_page_counts_unseen_images(monkeypatch):
    monkeypatch.setattr(WS, "_load_sources", lambda: FAKE_SOURCES)
    monkeypatch.setattr(WS, "_fetch", lambda url: IMG_PAGE)
    out = WS.read_page("https://www.explore-vc.org/en/galleries/x.html")
    assert "[[IMG:" not in out
    assert "carries 2 content image(s)" in out
    assert "with_images=true" in out
    # the interpretive text is intact
    assert "Commentary before the picture." in out
    assert "Fig. 1: The installation from the entrance." in out
    assert "Closing interpretation." in out


def test_read_page_weaves_image_accounts_in_place(monkeypatch):
    monkeypatch.setattr(WS, "_load_sources", lambda: FAKE_SOURCES)
    monkeypatch.setattr(WS, "_fetch", lambda url: IMG_PAGE)
    monkeypatch.setattr(WS, "_fetch_image_bytes", lambda url: b"\x89PNG")
    out = WS.read_page(
        "https://www.explore-vc.org/en/galleries/x.html",
        with_images=True,
        describe_image=lambda b: "A hall with two hanging panels.",
    )
    assert "[[IMG:" not in out
    # the visual account stands BETWEEN its neighbouring commentary lines
    before = out.index("Commentary before the picture.")
    account = out.index("A hall with two hanging panels.")
    caption = out.index("Fig. 1: The installation from the entrance.")
    assert before < account < caption
    assert "Installation view" in out
    # the interpretive commentary survives the weaving untouched
    assert "Closing interpretation." in out
    # the svg logo never became an image; the off-site one is named, not fetched
    assert "logo" not in out
    assert "hosted off-site, not fetched" in out


def test_read_page_marks_unseen_on_vision_failure(monkeypatch):
    monkeypatch.setattr(WS, "_load_sources", lambda: FAKE_SOURCES)
    monkeypatch.setattr(WS, "_fetch", lambda url: IMG_PAGE)
    monkeypatch.setattr(WS, "_fetch_image_bytes", lambda url: b"x")
    out = WS.read_page(
        "https://www.explore-vc.org/en/galleries/x.html",
        with_images=True,
        describe_image=lambda b: None,
    )
    assert "you have NOT seen this picture" in out


def test_read_page_image_budget_is_visible(monkeypatch):
    many = "".join(
        f'<img src="/im/p{i}.jpg" alt="P{i}"><p>Text {i}</p>' for i in range(6)
    )
    monkeypatch.setattr(WS, "_load_sources", lambda: FAKE_SOURCES)
    monkeypatch.setattr(
        WS, "_fetch", lambda url: f"<html><body><main>{many}</main></body></html>"
    )
    monkeypatch.setattr(WS, "_fetch_image_bytes", lambda url: b"x")
    out = WS.read_page(
        "https://www.explore-vc.org/x.html",
        with_images=True,
        describe_image=lambda b: "Seen.",
    )
    assert out.count("seen through the vision channel") == 4
    assert out.count("budget of this call - NOT seen") == 2


# -- a public Zotero group ----------------------------------------------------

ZOTERO_SOURCE = {
    "id": "project-zotero",
    "label": "the project's Zotero collection",
    "about": "public at https://www.zotero.org/groups/1/g/library",
    "base_url": "https://www.zotero.org/groups/1/g",
    "search_url": "https://api.zotero.org/groups/1/items/top",
    "parser": "zotero_group",
    "license_note": "bibliographic record",
}


class _Response:
    def __init__(self, data, status=200, version="7", total=0):
        self._data, self.status_code = data, status
        self.headers = {"Last-Modified-Version": version, "Total-Results": str(total)}

    def json(self):
        return self._data


def _work(key, title, abstract="", **data):
    return {"key": key, "data": {
        "itemType": "journalArticle", "title": title, "abstractNote": abstract,
        "creators": [{"creatorType": "author", "firstName": "Ada", "lastName": "Beispiel"}],
        "date": "2024-05-01", "collections": ["C1"], **data}}


def _zotero(monkeypatch, works):
    """The group behind a stubbed API; returns the list of requests it got."""
    from my_app.services import knowledge_library, zotero_group
    calls = []

    def get(url, params, version=None):
        calls.append((url, params.get("start"), version))
        if url.endswith("/collections"):
            return _Response([{"key": "C1", "data": {"name": "Creative Practice"}}])
        if version:
            return _Response([], status=304)
        start = params["start"]
        return _Response(works[start:start + params["limit"]], total=len(works))

    monkeypatch.setattr(zotero_group, "_get", get)
    monkeypatch.setattr(zotero_group, "_GROUPS", {})
    monkeypatch.setattr(zotero_group, "_FAILED", {})
    monkeypatch.setattr(knowledge_library, "translate_query", lambda q: None)
    monkeypatch.setattr(WS, "_load_sources", lambda: FAKE_SOURCES + [ZOTERO_SOURCE])
    return calls


def test_zotero_search_reaches_the_abstract_and_every_page(monkeypatch):
    works = [_work(f"K{n}", f"Filler {n}") for n in range(130)]
    works.append(_work("LASTWORK", "Songs with machines", "On authorship in generated music."))
    _zotero(monkeypatch, works)
    out = WS.search("project-zotero", "authorship")
    assert "1 hit(s)" in out
    assert "Songs with machines (Ada Beispiel - 2024)" in out
    assert "https://www.zotero.org/groups/1/g/items/LASTWORK" in out
    # The fixed opening chat_routes counts as a search that came back empty.
    assert WS.search("project-zotero", "Zebrafink").startswith("No hits on ")


def test_zotero_terms_stay_on_this_server_and_the_group_is_read_once(monkeypatch):
    from my_app.services import zotero_group
    calls = _zotero(monkeypatch, [_work("ABCD2345", "Machines and authorship")])
    WS.search("project-zotero", "authorship")
    read_once = len(calls)
    WS.search("project-zotero", "machines")
    assert len(calls) == read_once
    assert "authorship" not in str(calls)
    # After the interval one request asks whether the group has changed.
    zotero_group._GROUPS[ZOTERO_SOURCE["search_url"]]["checked"] -= zotero_group.REFRESH_S + 1
    assert "Machines and authorship" in WS.search("project-zotero", "machines")
    assert calls[read_once:] == [(ZOTERO_SOURCE["search_url"], 0, "7")]


def test_zotero_record_is_read_as_a_record(monkeypatch):
    from my_app.services import resona_entities
    _zotero(monkeypatch, [_work("ABCD2345", "Machines and authorship", "An abstract.",
                                DOI="10.1/x", publicationTitle="A Journal")])
    url = "https://www.zotero.org/groups/1/g/items/ABCD2345"
    out = WS.read_page(url)
    assert out.startswith(f"PAGE: Machines and authorship\nURL: {url}\n")
    record, link = "Ada Beispiel (2024). A Journal", "https://doi.org/10.1/x"
    assert f"RECORD: {record}\nLINK: {link}\n" in out
    assert "Collections: Creative Practice" in out and "Abstract: An abstract." in out
    assert "The text of the work itself is not part of it." in out
    card = resona_entities.from_tool_call("read_webpage", {"url": url}, out)
    assert card["facts"] == [url, record, link]
    assert WS.read_page("https://www.zotero.org/groups/1/g/library").startswith("Error")
    # Addresses copied from the web library carry more than the key.
    copied = "https://www.zotero.org/groups/1/g/collections/C1C1C1C1/items/ABCD2345/collection"
    assert WS.read_page(copied).startswith(f"PAGE: Machines and authorship\nURL: {copied}\n")


def test_zotero_contact_block_stays_out_and_an_author_read_may_be_named(monkeypatch):
    from my_app.services import evidence_duty
    _zotero(monkeypatch, [_work("ABCD2345", "Machines", publisher="Press. Tel: 1; e-mail: a@b.org")])
    url = "https://www.zotero.org/groups/1/g/items/ABCD2345"
    assert "a@b.org" not in WS.read_page(url)
    reply, shelf = f"Beispiel (2024) asks who speaks. [src: {url}]", {"surnames": {"Beispiel": {"other-work"}}}
    assert evidence_duty.validate(reply, [("web", url)], lexicon=shelf) == []
    assert evidence_duty.validate("Beispiel (2024) asks who speaks. [own]", [], lexicon=shelf)


def test_zotero_unreachable_reports_an_error_and_a_read_group_outlives_an_outage(monkeypatch):
    import requests
    from my_app.services import zotero_group
    _zotero(monkeypatch, [_work("ABCD2345", "Machines and authorship")])
    assert "1 hit(s)" in WS.search("project-zotero", "machines")

    def down(*a, **k):
        raise requests.ConnectionError("down")

    monkeypatch.setattr(zotero_group, "_get", down)
    zotero_group._GROUPS[ZOTERO_SOURCE["search_url"]]["checked"] -= zotero_group.REFRESH_S + 1
    assert "1 hit(s)" in WS.search("project-zotero", "machines")
    monkeypatch.setattr(zotero_group, "_GROUPS", {})
    assert WS.search("project-zotero", "machines").startswith("Error: the live search")
