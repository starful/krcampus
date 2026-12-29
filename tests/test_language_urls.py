import re

from fastapi.testclient import TestClient

from app.language_urls import clean_article_links
from app.main import app

client = TestClient(app)


def test_default_language_redirect_preserves_other_parameters():
    for method in ("GET", "HEAD"):
        r = client.request(method, "/guide/visa?lang=en&tag=a&tag=b", follow_redirects=False)
        assert r.status_code == 301
        assert r.headers["location"] == "/guide/visa?tag=a&tag=b"
    assert client.get("/guide/visa", follow_redirects=False).status_code == 200
    assert client.get("/guide/visa?lang=ja", follow_redirects=False).status_code == 200
    for path in ("/api/not-a-route", "/static/not-a-file"):
        assert client.get(path + "?lang=en", follow_redirects=False).status_code != 301
    assert client.post("/guide/visa?lang=en", follow_redirects=False).status_code != 301


def test_public_links_use_bare_english_and_localized_translation():
    for path in ("/", "/guide", "/schools", "/universities", "/guide/visa"):
        page = client.get(path, follow_redirects=False)
        assert page.status_code == 200
        assert not re.search(r'href="/(?!/)[^"]*[?&]lang=en(?:&|#|")', page.text)
    assert 'href="/guide/visa"' in client.get("/guide").text
    assert "?lang=ja" in client.get("/guide?lang=ja").text


def test_article_links_leave_other_origins_and_languages_alone():
    for url in ("https://example.org/?lang=en", "//example.org/?lang=en", "/guide/visa?lang=ja"):
        html = f'<a href="{url}">link</a>'
        assert clean_article_links(html) == html
    assert clean_article_links('<a href="/guide/visa?lang=en#faq">') == '<a href="/guide/visa#faq">'
