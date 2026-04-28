from __future__ import annotations

import re
import unicodedata

TOKEN_RE = re.compile(r"[a-zA-Z0-9][a-zA-Z0-9_\-]+")
STOPWORDS = {
    "about",
    "after",
    "and",
    "are",
    "based",
    "between",
    "for",
    "from",
    "how",
    "into",
    "near",
    "of",
    "on",
    "or",
    "recent",
    "related",
    "research",
    "review",
    "study",
    "the",
    "to",
    "using",
    "with",
    "关于",
    "论文",
    "文献",
    "研究",
    "近年",
    "近五年",
    "帮我",
    "寻找",
    "整理",
}


def normalize_title(value: str) -> str:
    normalized = unicodedata.normalize("NFKC", value).casefold()
    normalized = re.sub(r"[^\w\s]", " ", normalized, flags=re.UNICODE)
    normalized = re.sub(r"\s+", " ", normalized)
    return normalized.strip()


def tokenize(value: str) -> list[str]:
    return [
        token.casefold()
        for token in TOKEN_RE.findall(unicodedata.normalize("NFKC", value))
        if token.casefold() not in STOPWORDS and len(token) > 1
    ]


def short_sentence(value: str | None, max_chars: int = 240) -> str:
    if not value:
        return "No abstract is available for this paper."
    text = re.sub(r"\s+", " ", value).strip()
    sentence_end = re.search(r"(?<=[.!?])\s+", text)
    if sentence_end and sentence_end.start() <= max_chars:
        return text[: sentence_end.start() + 1]
    if len(text) <= max_chars:
        return text
    return text[: max_chars - 3].rstrip() + "..."

