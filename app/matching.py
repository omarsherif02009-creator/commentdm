"""Keyword matching with Arabic-aware normalization (no web framework needed)."""
import re
import unicodedata

_DIACRITICS = re.compile(r"[\u064B-\u0652\u0640]")  # tashkeel + tatweel
_SPLIT = re.compile(r"[\s,#;،؛]+")
_MAP = str.maketrans({"أ": "ا", "إ": "ا", "آ": "ا", "ٱ": "ا", "ى": "ي", "ة": "ه"})


def normalize(text: str) -> str:
    text = unicodedata.normalize("NFKC", text or "").lower()
    text = _DIACRITICS.sub("", text)
    return text.translate(_MAP).strip()


def parse_keywords(raw: str) -> list[str]:
    """Split on spaces, commas (Arabic too) and '#', like hashtags."""
    return [k for k in (normalize(p) for p in _SPLIT.split(raw or "")) if k]


def matches(comment: str, raw_keywords: str) -> bool:
    """True if the comment contains any keyword, even inside a longer sentence.
    No keywords means every comment matches."""
    keywords = parse_keywords(raw_keywords)
    if not keywords:
        return True
    text = normalize(comment)
    return any(k in text for k in keywords)
