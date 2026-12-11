"""Staged rollout of the detail-page meta title/description fix.

The old build_meta_title cut every title at 68 characters (often mid-word,
e.g. "... | KR Camp") and guide/school pages ignored `seo_title` and
`seo_description`. Fixing that at once would change ~140 titles on pages
that already have search impressions; .cursor/rules/seo-safety.mdc allows
at most 3 such changes per PR. So the new logic applies only to the pages
listed here. Pages that earn clicks stay out; add those (and any wording
change on a page with impressions) at most 3 per PR.

Key: "<kind>:<id>:<lang>" with kind guide|school|stay and lang en|ja.
"""

from app.seo.meta import build_meta_description, build_meta_title, build_meta_title_v2

# 2026-12-11 (owner-approved exception to the 3-per-PR limit), split by
# Search Console 2026-11-12..12-09. Pages with any click are left out.

# B: impressions but 0 clicks. Same title text and description as before;
#    only the format is fixed (no duplicate brand/year, no mid-word cut).
TITLE_FORMAT_ONLY: frozenset[str] = frozenset({
    "school:school_ewha-language-center:en",
    "guide:seoul-neighborhoods:en",
    "guide:sim-esim-korea:en",
    "guide:women-universities-korea:en",
    "school:univ_unist-ulsan-national-institute-of-science-and-technology:en",
    "school:school_seoultech-korean-language-center:en",
    "guide:monthly-budget-seoul:en",
    "school:univ_busan-foreign-studies:en",
    "school:univ_jeonbuk-national-university:ja",
    "guide:career-after-graduation-korea:en",
    "school:school_ulsan-university-korean-language-center:en",
    "guide:dorm-application:en",
    "school:school_kyung-hee-university-iie:en",
    "school:univ_seoultech:en",
    "guide:top-engineering-tech-universities:en",
    "guide:knua-admission-entrance-difficulty:en",
    "school:school_incheon-national-university-korean-language-institute:en",
    "guide:best-national-universities-korea:ja",
    "guide:korean-resume-writing-tips:en",
    "guide:working-holiday-vs-student-visa:en",
    "school:univ_chungbuk-national-university:en",
    "school:univ_myongji-university:en",
    "school:school_sungshin-womens-university-korean-language-center:en",
    "school:school_soonchunhyang-university-korean-language-institute:en",
    "school:school_chungnam-national-university-korean-language-center:en",
    "guide:seoul-vs-incheon:en",
    "school:univ_soongsil-university:en",
    "guide:gyeongsang-national-university-guide:en",
    "school:univ_soongsil-university:ja",
    "school:univ_yonsei-university-wonju-campus:en",
    "guide:housing:en",
    "guide:creative-arts-design-schools:en",
    "guide:health-clinic-korea:ja",
    "guide:korean-holiday-foods-tasting-guide:en",
    "guide:korean-holidays-lunar-new-year-chuseok-participate:en",
    "school:school_dongduk-womens-university-korean-language-institute:en",
    "school:school_sangmyung-university-korean-language-education-center:en",
    "guide:summer-internship-korea:en",
})

# D: no impressions in those 28 days; also switches to seo_title/seo_description.
TITLE_FIX_PAGES: frozenset[str] = frozenset({
    # Batch 1, already live since 2026-12-11: kept so these titles do not flip back.
    "school:univ_yonsei-university:ja",
    "school:univ_youngsan-university:ja",
    "school:univ_yonsei-university:en",
    "school:univ_pusan-national-university:en",
    "school:school_youngsan-university-korean-language-institute:en",
    "guide:topik-study-plan:ja",
    "guide:topik-study-plan:en",
    "school:univ_chung-ang-university:ja",
    "school:univ_sungkyunkwan-university:en",
    "school:univ_hanyang-university:ja",
    "guide:signing-room-contract-korea:en",
    "guide:bicycle-korea:ja",
    "school:univ_chungnam-national-university:ja",
    "school:univ_kwangwoon-university:ja",
    "guide:goshiwon-guide:en",
    "school:univ_dong-a-university:ja",
    "guide:housing:ja",
    "school:univ_korea-university:ja",
    "school:univ_chonnam-national-university:ja",
    "school:univ_sejong-university:en",
    "school:univ_korea-national-sport-university:ja",
    "guide:daegu-study:ja",
    "guide:topik:ja",
    "school:school_chonnam-national-university-korean-language-institute:en",
    "school:school_inha-university-korean-language-institute:en",
    "guide:internship-korea:en",
    "school:univ_kangwon-national-university:ja",
    "school:univ_daegu-university:ja",
    "school:univ_jeonbuk-national-university:en",
    "school:univ_kaist-korea-advanced-institute-of-science-and-technology:en",
    "school:school_hanyang-university-erica-international-language-institute:en",
    "guide:bicycle-korea:en",
    "school:school_seoul-tech-korean-language-center:en",
    "guide:remittance-korea:ja",
    "school:univ_duksung-womens-university:ja",
    "school:univ_korea-national-university-of-transportation:ja",
    "guide:monthly-budget-seoul:ja",
    "school:school_hufs-seoul-korean-language-education-center:en",
    "school:univ_dgist-daegu-gyeongbuk-institute-of-science-and-technology:en",
    "guide:seoul-vs-incheon:ja",
    "guide:top-10-english-taught-korean-universities-comparison-2026:en",
    "school:school_dongguk-university-korean-language-institute:en",
    "school:univ_university-of-seoul:ja",
    "guide:japanese-student-communities:en",
    "school:school_university-of-seoul-international-language-institute:en",
    "school:univ_korea-university-of-technology-and-education:ja",
    "guide:best-national-universities-korea:en",
    "school:univ_dongguk-university:ja",
    "school:school_gangnam-korean-language-academy:ja",
    "school:school_pukyong-national-university-korean-language-center:en",
    "guide:visa:en",
    "guide:busan-student-life:ja",
    "school:univ_sejong-university:ja",
})


def _key(kind: str, ident: str, lang: str) -> str:
    return f"{kind}:{ident}:{'ja' if lang == 'ja' else 'en'}"


def in_rollout(kind: str, ident: str, lang: str) -> bool:
    return _key(kind, ident, lang) in TITLE_FIX_PAGES


def format_only(kind: str, ident: str, lang: str) -> bool:
    return _key(kind, ident, lang) in TITLE_FORMAT_ONLY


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
    if format_only(kind, ident, lang):
        return build_meta_title_v2(legacy_title, lang), build_meta_description(legacy_desc, fallback_desc)
    if not in_rollout(kind, ident, lang):
        return build_meta_title(legacy_title, lang), build_meta_description(legacy_desc, fallback_desc)
    override = override or {}
    title = override.get("title") or item.get("seo_title") or legacy_title
    desc = override.get("description") or item.get("seo_description") or legacy_desc
    return build_meta_title_v2(title, lang), build_meta_description(desc, fallback_desc)
