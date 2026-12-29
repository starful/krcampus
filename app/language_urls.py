"""English public pages use the bare path."""
import re


def lang_query(lang: str) -> str:
    return "?lang=ja" if lang == "ja" else ""


def clean_article_links(html: str) -> str:
    # Only local article links with a single default-language parameter.
    return re.sub(r'(href="/(?!/)[a-zA-Z0-9_/-]*)\?lang=en(?=["#])', r'\1', html)
