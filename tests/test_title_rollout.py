from app.seo import title_rollout
from app.seo.meta import build_meta_title, build_meta_title_v2, clean_title


def test_clean_title_strips_brand_and_year():
    assert clean_title("[2026] Foo | KR Campus") == "Foo"
    assert clean_title("Foo｜KR Campus") == "Foo"
    assert clean_title("PNU 2026 Guide | Krcampus") == "PNU 2026 Guide"


def test_v2_never_repeats_brand_or_year():
    t = build_meta_title_v2("[2026] Korea Dorm Application Guide | KR Campus")
    assert t.count("KR Campus") <= 1
    assert t.count("[") <= 1


def test_v2_skips_year_prefix_when_title_has_year():
    assert not build_meta_title_v2("Busan Budget 2026").startswith("[")


def test_v2_cuts_at_word_boundary():
    t = build_meta_title_v2("word " * 30)
    assert len(t) <= 68
    assert t.endswith("…")
    assert t[:-1].rstrip().endswith("word")


def test_pages_outside_rollout_keep_legacy_output():
    item = {"seo_title": "New SEO Title", "seo_description": "new desc"}
    title, desc = title_rollout.detail_meta(
        "guide", "not-in-rollout", "en", item,
        legacy_title="Old Title", legacy_desc="old desc", fallback_desc="fb",
    )
    assert title == build_meta_title("Old Title", "en")
    assert desc == "old desc"


def test_format_only_keeps_text_and_description(monkeypatch):
    monkeypatch.setattr(title_rollout, "TITLE_FORMAT_ONLY", frozenset({"guide:x:en"}))
    item = {"seo_title": "Different SEO Title", "seo_description": "new desc"}
    title, desc = title_rollout.detail_meta(
        "guide", "x", "en", item,
        legacy_title="[2026] Old Title | KR Campus", legacy_desc="old desc", fallback_desc="fb",
    )
    assert title == "[2026] Old Title | KR Campus"
    assert desc == "old desc"
