import re
from datetime import datetime, timezone

from app.settings import DOMAIN, SITE_NAME


def build_canonical_url(path: str, lang: str | None = None) -> str:
    canonical = f"{DOMAIN}{path}"
    if lang == "ja":
        return f"{canonical}?lang={lang}"
    return canonical


def build_hreflang_urls(path: str) -> dict[str, str]:
    return {
        "en": build_canonical_url(path),
        "ja": build_canonical_url(path, "ja"),
        "x-default": build_canonical_url(path),
    }


def build_meta_title(raw_title: str, lang: str = "en", suffix: str | None = None) -> str:
    year = datetime.now(timezone.utc).strftime("%Y")
    base = f"[{year}] {raw_title}"
    title = f"{base} | {suffix or SITE_NAME}"
    return title[:68]


META_TITLE_MAX = 68
_BRAND_SUFFIX_RE = re.compile(r"\s*(?:\||｜|—|–|-)\s*(?:KR\s*Campus|Krcampus)\s*$", re.I)
_YEAR_PREFIX_RE = re.compile(r"^\s*\[(?:19|20)\d{2}\]\s*")
_SOFT_BREAK = " ,:;|｜、。・／/(（"


def clean_title(raw_title: str) -> str:
    """Strip a brand suffix or a "[2026]" prefix that a stored title already carries."""
    text = _BRAND_SUFFIX_RE.sub("", str(raw_title or "").strip())
    return _YEAR_PREFIX_RE.sub("", text).strip()


def _shorten(text: str, limit: int) -> str:
    """Cut at a word or punctuation boundary with an ellipsis, never mid-word."""
    if len(text) <= limit:
        return text
    cut = text[: limit - 1]
    pos = max(cut.rfind(ch) for ch in _SOFT_BREAK)
    if pos >= limit // 2:
        cut = cut[:pos]
    return cut.rstrip(" ,:;|｜、・-–—(（") + "…"


def build_meta_title_v2(raw_title: str, lang: str = "en", suffix: str | None = None) -> str:
    """Like build_meta_title, but drops parts instead of chopping words.

    No "[YEAR]" prefix when the title already names the year; the brand suffix
    goes first when everything does not fit; only then is the title shortened,
    at a word boundary. Used only for pages in app.seo.title_rollout.
    """
    year = datetime.now(timezone.utc).strftime("%Y")
    raw = clean_title(raw_title)
    base = raw if year in raw else f"[{year}] {raw}"
    title = f"{base} | {suffix or SITE_NAME}"
    if len(title) <= META_TITLE_MAX:
        return title
    if len(base) <= META_TITLE_MAX:
        return base
    return _shorten(base, META_TITLE_MAX)


def build_meta_description(raw_description: str, fallback: str) -> str:
    text = (raw_description or "").strip() or fallback
    if len(text) <= 155:
        return text
    return f"{text[:152].rstrip()}..."
