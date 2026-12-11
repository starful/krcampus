"""Staged rollout of the detail-page meta title/description fix.

The old build_meta_title cut every title at 68 characters (often mid-word,
e.g. "... | KR Camp") and guide/school pages ignored `seo_title` and
`seo_description`. Fixing that at once would change ~140 titles on pages
that already have search impressions; .cursor/rules/seo-safety.mdc allows
at most 3 such changes per PR. So the new logic applies only to the pages
listed here; add up to 3 keys per PR and watch Search Console in between.

Key: "<kind>:<id>:<lang>" with kind guide|school|stay and lang en|ja.
"""

from app.seo.meta import build_meta_description, build_meta_title, build_meta_title_v2

TITLE_FIX_PAGES: frozenset[str] = frozenset({
    # Batch 1 (2026-12-11): titles that repeat the brand or the year.
    "school:univ_yonsei-university:ja",
    "school:univ_youngsan-university:ja",
    "guide:dorm-application:en",
})


def _key(kind: str, ident: str, lang: str) -> str:
    return f"{kind}:{ident}:{'ja' if lang == 'ja' else 'en'}"


def in_rollout(kind: str, ident: str, lang: str) -> bool:
    return _key(kind, ident, lang) in TITLE_FIX_PAGES


def detail_meta(
    kind: str,
    ident: str,
    lang: str,
    item: dict,
    *,
    legacy_title: str,
    legacy_desc: str,
    fallback_desc: str,
    override: dict | None = None,
) -> tuple[str, str]:
    """(meta_title, meta_description) for a detail page.

    Pages outside the rollout keep exactly the old output.
    """
    if not in_rollout(kind, ident, lang):
        return build_meta_title(legacy_title, lang), build_meta_description(legacy_desc, fallback_desc)
    override = override or {}
    title = override.get("title") or item.get("seo_title") or legacy_title
    desc = override.get("description") or item.get("seo_description") or legacy_desc
    return build_meta_title_v2(title, lang), build_meta_description(desc, fallback_desc)
