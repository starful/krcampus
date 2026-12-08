"""University finder and English-taught degrees hub."""
from __future__ import annotations

import json

from fastapi import APIRouter, Query, Request
from fastapi.responses import HTMLResponse

from app.context import default_updated_at, templates
from app.i18n import get_ui_text
from app.seo.meta import build_canonical_url, build_hreflang_urls, build_meta_description, build_meta_title
from app.student_tools import (
    english_guides,
    finder_items,
    flagship_rows,
    region_options,
    tuition_stats,
)

router = APIRouter()


def _lk(lang: str) -> str:
    return "ja" if lang == "ja" else "en"


def _json(data) -> str:
    return json.dumps(data, ensure_ascii=False).replace("</", "<\\/")


def _faq_ld(rows: list[tuple[str, str]]) -> str:
    return json.dumps({
        "@context": "https://schema.org",
        "@type": "FAQPage",
        "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in rows],
    }, ensure_ascii=False)


def _won(n: int) -> str:
    return f"₩{n:,}"


def _seo(path: str, lang: str, title: str, desc: str) -> dict:
    return {
        "canonical_url": build_canonical_url(path, lang),
        "hreflang_urls": build_hreflang_urls(path),
        "updated_at": default_updated_at(),
        "meta_title": build_meta_title(title, lang),
        "meta_description": build_meta_description(desc, desc),
    }


@router.get("/tools/university-finder", response_class=HTMLResponse)
async def university_finder(request: Request, lang: str = Query("en")):
    lk = _lk(lang)
    items = finder_items(lk)
    stats = tuition_stats(lk)
    regions = region_options(lk)
    names = {r["key"]: r["label"] for r in regions}
    unis = sorted((i for i in items if i["type"] == "university"), key=lambda i: i["yearly"])
    initial = [dict(i, region_label=names.get(i["region"], "—")) for i in unis[:30]]
    u, s = stats["universities"], stats["institutes"]
    n_unis = sum(1 for i in items if i["type"] == "university")
    n_schools = len(items) - n_unis
    if lk == "ja":
        title = "韓国の大学・語学堂を探す — 学費・地域・寮で比較"
        desc = (f"韓国の大学{n_unis}校と語学堂{n_schools}校を年間学費・地域・寮で絞り込み。"
                f"大学の年間学費は{_won(u['min'])}〜{_won(u['max'])}（中央値{_won(u['median'])}）。")
    else:
        title = "Korean University Finder: Tuition, Region & Dorms"
        desc = (f"Filter {n_unis} Korean universities and {n_schools} language institutes by yearly tuition, region and dorms. "
                f"University tuition runs {_won(u['min'])}–{_won(u['max'])} a year.")
    return templates.TemplateResponse(request, "tools_university_finder.html", {
        "current_lang": lang, "lk": lk, "ui": get_ui_text(lang),
        **_seo("/tools/university-finder", lang, title, desc),
        "page_title": title,
        "items_json": _json(items),
        "regions": regions,
        "initial_items": initial,
        "stats": stats,
        "n_unis": n_unis,
        "n_schools": n_schools,
        "won": _won,
    })


@router.get("/english-taught", response_class=HTMLResponse)
async def english_taught(request: Request, lang: str = Query("en")):
    lk = _lk(lang)
    stats = tuition_stats(lk)
    u = stats["universities"]
    flagships = flagship_rows(lk)
    if lk == "ja":
        title = "韓国の大学に英語で留学する — 英語プログラム総まとめ"
        desc = ("韓国の大学で英語で学位を取る方法を整理。英語プログラムの種類、ガイド3本の使い分け、"
                f"主要大学の年間学費（{_won(u['min'])}〜{_won(u['max'])}）を比較できます。")
        faq = [
            ("韓国語ができなくても韓国の大学に入れますか？",
             "英語で学位が取れるプログラムなら、TOPIKなしで英語スコア（TOEFL・IELTSなど）で出願できる大学があります。"
             "必要なスコアと対象学部は大学ごとに違うので、各大学の募集要項を確認してください。"),
            ("韓国の大学の学費はどのくらいですか？",
             f"KR Campusに掲載している大学{u['n']}校の年間学費は{_won(u['min'])}〜{_won(u['max'])}、中央値は{_won(u['median'])}です。"
             "ほかに入学金がかかり、学部によっても変わります。"),
        ]
    else:
        title = "Study in Korea in English: English-Taught Degrees"
        desc = ("How to earn a degree in Korea in English: the program types, which of our three guides to read for what, "
                f"and yearly tuition at major universities ({_won(u['min'])}–{_won(u['max'])}).")
        faq = [
            ("Can I study at a Korean university without speaking Korean?",
             "Yes, through English-taught degree programs. Many accept an English score such as TOEFL or IELTS instead of TOPIK. "
             "Required scores and eligible majors differ by university, so check each school's admission guide."),
            ("How much does a Korean university cost per year?",
             f"Across the {u['n']} universities on KR Campus, yearly tuition ranges from {_won(u['min'])} to {_won(u['max'])}, "
             f"with a median of {_won(u['median'])}. An entrance fee comes on top, and fees vary by major."),
        ]
    return templates.TemplateResponse(request, "english_taught.html", {
        "current_lang": lang, "lk": lk, "ui": get_ui_text(lang),
        **_seo("/english-taught", lang, title, desc),
        "page_title": title,
        "guides": english_guides(lk),
        "flagships": flagships,
        "cheapest": stats["cheapest_universities"],
        "stats": stats,
        "faq": faq,
        "faq_json_ld": _faq_ld(faq),
        "won": _won,
    })
