"""University finder and English-taught hub."""
from __future__ import annotations

import re

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.student_tools import (
    _plain_ja_name,
    catalog,
    english_guides,
    flagship_rows,
    region_for_address,
    tools_cta_kind,
)

client = TestClient(app)


@pytest.mark.parametrize(
    "address, region",
    [
        ("1 Gwanak-ro, Gwanak-gu, Seoul, 08826, Republic of Korea", "seoul"),
        ("206 World Cup-ro, Yeongtong-gu, Suwon-si, Gyeonggi-do", "gyeonggi"),
        ("Gwangju-si, Gyeonggi-do", "gyeonggi"),
        ("77 Yongbong-ro, Buk-gu, Gwangju", "jeolla"),
        ("501 Jinju-daero, Jinju, Gyeongnam, 52828", "busan"),
        ("291 Daehak-ro, Yuseong-gu, Daejeon", "chungcheong"),
        ("", None),
    ],
)
def test_region_for_address(address, region):
    assert region_for_address(address) == region


def test_ja_names_drop_page_titles():
    assert _plain_ja_name("ソウル大学校（SNU）留学完全ガイド：最高峰の学術環境で夢を叶える") == "ソウル大学校（SNU）"
    assert _plain_ja_name("[2026] Busan University of Foreign Studies (BUFS) | KR Campus") == ""


def test_catalog_has_every_school_with_fees_and_a_region():
    items = catalog("en")
    assert sum(1 for i in items if i["type"] == "university") >= 70
    assert sum(1 for i in items if i["type"] == "school") >= 40
    assert all(i["region"] for i in items)
    assert all(i["yearly"] > 0 and i["first_year"] >= i["yearly"] for i in items)
    assert not any("|" in i["name"] or "Guide" in i["name"] for i in items)


def test_flagships_and_guides():
    assert len(flagship_rows("en")) >= 8
    guides = english_guides("ja")
    assert len(guides) == 3
    assert guides[0]["link"].endswith("?lang=ja")


@pytest.mark.parametrize("path", ["/tools/university-finder", "/english-taught"])
@pytest.mark.parametrize("lang", ["en", "ja"])
def test_pages_render_indexable(path, lang):
    url = path + ("?lang=ja" if lang == "ja" else "")
    res = client.get(url)
    assert res.status_code == 200
    canonical = re.search(r'rel="canonical" href="([^"]+)"', res.text).group(1)
    assert canonical == "https://krcampus.net" + url
    assert 'name="robots" content="index,follow"' in res.text
    assert 'hreflang="ja"' in res.text


def test_pages_in_sitemap():
    xml = client.get("/sitemap.xml").text
    for path in ("/tools/university-finder", "/english-taught"):
        assert f"https://krcampus.net{path}<" in xml
        assert f"https://krcampus.net{path}?lang=ja<" in xml


def test_tool_boxes_on_guides_and_schools():
    assert tools_cta_kind("university-english-tracks") == "english"
    assert tools_cta_kind("transfer-university-korea") == "finder"
    assert tools_cta_kind("bicycle-korea") is None
    assert 'href="/english-taught?lang=en"' in client.get("/guide/university-english-tracks").text
    assert "/tools/university-finder?lang=en&type=university" in client.get("/school/univ_seoul-national-university").text


def test_short_serp_titles_are_not_cut():
    html = client.get("/guide/top-womens-universities-korea").text
    title = re.search(r"<title>(.*?)</title>", html, re.S).group(1).strip()
    assert title.endswith("| KR Campus")


def test_distance_university_left_out_of_summary():
    from app.student_tools import tuition_stats
    st = tuition_stats("en")
    assert all(i["id"] != "univ_korea-national-open-university" for i in st["cheapest_universities"])
    assert st["universities"]["min"] >= 1_000_000
