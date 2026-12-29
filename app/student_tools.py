"""University finder and English-taught degrees hub (2026-12).

Data comes from app/static/json/schools_data(.ja).json (built from app/content):
- universities: tuition.yearly_tuition + tuition.admission_fee (KRW)
- language institutes: tuition.quarterly_tuition (one ~10-week term) + registration_fee
Region is read from the address (the map coordinates are not reliable for every school).
"""
from __future__ import annotations

import re
import statistics
from functools import lru_cache
from typing import Any

from app.content_loader import load_guides, load_school_data

REGIONS: list[dict[str, Any]] = [
    {"key": "seoul", "en": "Seoul", "ja": "ソウル",
     "words": ("Seoul", "서울")},
    # Gyeonggi before Jeolla: Gwangju-si is in Gyeonggi too.
    {"key": "gyeonggi", "en": "Gyeonggi & Incheon", "ja": "京畿・仁川",
     "words": ("Gyeonggi", "경기", "Incheon", "인천", "Suwon", "Yongin", "Seongnam", "Ansan", "Goyang", "Bucheon")},
    {"key": "busan", "en": "Busan, Ulsan & Gyeongnam", "ja": "釜山・蔚山・慶南",
     "words": ("Busan", "부산", "Ulsan", "울산", "Gyeongsangnam", "Gyeongnam", "경남", "Changwon", "Jinju", "Gimhae")},
    {"key": "daegu", "en": "Daegu & Gyeongbuk", "ja": "大邱・慶北",
     "words": ("Daegu", "대구", "Gyeongsangbuk", "Gyeongbuk", "경북", "Pohang", "Gyeongsan", "Andong", "Gumi")},
    {"key": "chungcheong", "en": "Daejeon, Sejong & Chungcheong", "ja": "大田・世宗・忠清",
     "words": ("Daejeon", "대전", "Sejong", "세종", "Chungcheong", "Chungnam", "Chungbuk", "충남", "충북",
               "Cheonan", "Cheongju", "Asan", "Chungju")},
    {"key": "jeolla", "en": "Gwangju & Jeolla", "ja": "光州・全羅",
     "words": ("Gwangju", "광주", "Jeolla", "Jeonnam", "Jeonbuk", "전남", "전북", "Jeonju", "Mokpo", "Suncheon", "Iksan")},
    {"key": "gangwon", "en": "Gangwon", "ja": "江原",
     "words": ("Gangwon", "강원", "Chuncheon", "Wonju", "Gangneung")},
    {"key": "jeju", "en": "Jeju", "ja": "済州", "words": ("Jeju", "제주")},
]

# Distance-learning universities: real fees, but not comparable with campus degrees in the summary numbers.
DISTANCE_IDS = frozenset({"univ_korea-national-open-university"})

# Universities readers search for most (EN pages Google has not indexed yet, 2026-12-08).
FLAGSHIP_IDS = [
    "univ_seoul-national-university",
    "univ_yonsei-university",
    "univ_korea-university",
    "univ_kaist-korea-advanced-institute-of-science-and-technology",
    "univ_sungkyunkwan-university",
    "univ_hanyang-university",
    "univ_ewha-womans-university",
    "univ_kyung-hee-university",
    "univ_pohang-university-of-science-and-technology",
]

# The three overlapping English-taught guides, each given one job on the hub.
ENGLISH_GUIDES = [
    {"slug": "university-english-tracks",
     "en": "Start here: what an English-taught program in Korea is, who can apply and how admissions work.",
     "ja": "まずはここから：韓国の英語プログラムとは何か、誰が出願できるか、選考の流れ。"},
    {"slug": "korean-universities-english-bachelor-programs",
     "en": "Full four-year English bachelor's degrees, ranked by how much of the curriculum is really in English.",
     "ja": "4年間すべて英語で学べる学士課程を、英語で受けられる授業の多さで比較。"},
    {"slug": "top-10-english-taught-universities",
     "en": "Getting in without TOPIK: KAIST, SNU, Yonsei and others compared on English score thresholds and deadlines.",
     "ja": "TOPIKなしで入る：KAIST・ソウル大・延世大などの英語スコア基準と出願時期。"},
]


def region_for_address(address: str | None) -> str | None:
    text = address or ""
    for r in REGIONS:
        if any(w in text for w in r["words"]):
            return r["key"]
    return None


def region_options(lang: str) -> list[dict[str, str]]:
    lk = "ja" if lang == "ja" else "en"
    return [{"key": r["key"], "label": r[lk]} for r in REGIONS]


def _int(v: Any) -> int:
    try:
        n = int(float(str(v).replace(",", "")))
    except (TypeError, ValueError):
        return 0
    return max(n, 0)


def _features_text(item: dict) -> str:
    return " ".join(str(x) for x in (item.get("features") or [])).lower()


_JA_TITLE_TAIL = re.compile(r"(の)?(完全)?(韓国)?留学(完全)?(ガイド|情報|・).*$|(の)?完全.*$|ガイド.*$|の紹介.*$|徹底.*$")


def _plain_ja_name(name: str) -> str:
    """Japanese display names often carry a page title (「ソウル大学校（SNU）留学完全ガイド：…」): keep the name."""
    name = re.split(r"[：:|｜]| - ", name)[0].strip()
    name = name.replace("（韓国留学）", "")
    name = _JA_TITLE_TAIL.sub("", name).strip()
    if not name or "2026" in name or len(name) > 30:
        return ""
    return name


@lru_cache(maxsize=2)
def catalog(lang: str = "en") -> tuple[dict[str, Any], ...]:
    """Every school with a usable fee. Names come from the Japanese data when lang=ja."""
    schools_en, _ = load_school_data("en")
    ja_names: dict[str, str] = {}
    if lang == "ja":
        schools_ja, _ = load_school_data("ja")
        for s in schools_ja:
            b = s.get("basic_info") or {}
            name = _plain_ja_name(str(b.get("name_display") or ""))
            if s.get("id") and name:
                ja_names[s["id"]] = name
    out = []
    for s in schools_en:
        sid = s.get("id")
        if not sid:
            continue
        b = s.get("basic_info") or {}
        t = s.get("tuition") or {}
        is_univ = s.get("category") == "university"
        if is_univ:
            yearly = _int(t.get("yearly_tuition"))
            if not yearly:
                continue
            admission = _int(t.get("admission_fee"))
            term = round(yearly / 2)
            first_year = yearly + admission
        else:
            term = _int(t.get("quarterly_tuition"))
            if not term:
                continue
            admission = _int(t.get("registration_fee"))
            yearly = term * 4
            first_year = yearly + admission
        out.append({
            "id": sid,
            "name": ja_names.get(sid) or b.get("name_en") or b.get("name_display") or sid,
            "name_ko": b.get("name_ko") or "",
            "type": "university" if is_univ else "school",
            "region": region_for_address(b.get("address")),
            "dorm": "dorm" in _features_text(s),
            "distance": sid in DISTANCE_IDS,
            "yearly": yearly,
            "term": term,
            "admission": admission,
            "first_year": first_year,
            "link": f"/school/{sid}",
        })
    return tuple(out)


def finder_items(lang: str) -> list[dict[str, Any]]:
    return [dict(x) for x in catalog("ja" if lang == "ja" else "en")]


def tuition_stats(lang: str = "en") -> dict[str, Any]:
    items = catalog("ja" if lang == "ja" else "en")
    unis = sorted((i for i in items if i["type"] == "university" and i["id"] not in DISTANCE_IDS),
                  key=lambda i: i["yearly"])
    insts = sorted((i for i in items if i["type"] == "school"), key=lambda i: i["term"])

    def summary(rows, key):
        vals = [r[key] for r in rows]
        if not vals:
            return {"n": 0, "min": 0, "median": 0, "max": 0}
        return {"n": len(vals), "min": min(vals), "median": int(statistics.median(vals)), "max": max(vals)}

    return {
        "universities": summary(unis, "yearly"),
        "institutes": summary(insts, "term"),
        "cheapest_universities": unis[:6],
        "region_counts": {r["key"]: sum(1 for i in items if i["region"] == r["key"]) for r in REGIONS},
    }


def flagship_rows(lang: str) -> list[dict[str, Any]]:
    by_id = {i["id"]: i for i in catalog("ja" if lang == "ja" else "en")}
    return [by_id[i] for i in FLAGSHIP_IDS if i in by_id]


def english_guides(lang: str) -> list[dict[str, Any]]:
    """The three guides with their hub blurb. A guide without a Japanese version links to English."""
    lk = "ja" if lang == "ja" else "en"
    en = {g["link"].split("/guide/")[-1].split("?")[0]: g for g in load_guides("en")}
    ja = {g["link"].split("/guide/")[-1].split("?")[0]: g for g in load_guides("ja")} if lk == "ja" else {}
    out = []
    for row in ENGLISH_GUIDES:
        slug = row["slug"]
        g = ja.get(slug) or en.get(slug)
        if not g:
            continue
        in_ja = slug in ja
        out.append({
            "slug": slug,
            "title": g["title"],
            "blurb": row[lk],
            "link": f"/guide/{slug}" + ("?lang=ja" if in_ja else ""),
            "english_only": lk == "ja" and not in_ja,
        })
    return out


TOOL_GUIDE_SLUGS = frozenset({
    "university-english-tracks", "korean-universities-english-bachelor-programs",
    "top-10-english-taught-universities", "transfer-university-korea", "top-womens-universities-korea",
    "engineering-universities-korea", "best-national-universities-korea", "spring-vs-fall-intake",
    "school-choice", "language-to-degree", "cost", "scholarship", "gks-guide", "d4-to-d2-visa-change",
    "d4-to-d2", "k-pop-media-majors", "creative-arts-design-schools",
})


def tools_cta_kind(slug: str) -> str | None:
    if slug in {g["slug"] for g in ENGLISH_GUIDES}:
        return "english"
    if slug in TOOL_GUIDE_SLUGS:
        return "finder"
    return None
