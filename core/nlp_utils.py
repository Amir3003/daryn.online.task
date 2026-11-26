"""Утилиты работы с текстом: предложения, слова и проверка цитат.

Главная функция — ``resolve_quote``: гарантирует, что цитата, пришедшая
от LLM, действительно является подстрокой исходного текста. Если модель
"сочинила" цитату, мы пытаемся найти ближайший реальный фрагмент, а если
не получилось — вызывающий код подставит реальное предложение
(см. ``fallback_span``).
"""
from __future__ import annotations

import difflib
import re
from dataclasses import dataclass
from typing import Iterable, List, Optional, Sequence

_WORD_RE = re.compile(r"\w+(?:[-’']\w+)*", re.UNICODE)
_SENT_RE = re.compile(r"[^.!?…\n]+(?:[.!?…]+|\n|$)", re.UNICODE)

# Буквы, которых нет в русском алфавите, но есть в казахском.
KK_ONLY_LETTERS = set("әғқңөұүһіӘҒҚҢӨҰҮҺІ")

_QUOTE_CHARS = "«»\"'“”„‟‘’ \t\r\n"


@dataclass(frozen=True)
class Span:
    """Фрагмент текста вместе с позицией в исходной строке."""

    text: str
    start: int
    end: int


# --------------------------------------------------------------------------- #
# Слова и предложения
# --------------------------------------------------------------------------- #
def tokenize(text: str) -> List[str]:
    """Слова в нижнем регистре."""
    return [w.lower() for w in _WORD_RE.findall(text)]


def count_words(text: str) -> int:
    return len(_WORD_RE.findall(text))


def split_sentences(text: str) -> List[Span]:
    """Делит текст на предложения, сохраняя позиции в исходной строке."""
    spans: List[Span] = []
    for m in _SENT_RE.finditer(text):
        raw = m.group(0)
        stripped = raw.strip()
        if not stripped:
            continue
        start = m.start() + (len(raw) - len(raw.lstrip()))
        spans.append(Span(stripped, start, start + len(stripped)))
    return _merge_abbreviations(text, spans)


def _merge_abbreviations(text: str, spans: List[Span]) -> List[Span]:
    """Склеивает "т." + "е." и подобные сокращения, ошибочно разрезанные по точке."""
    merged: List[Span] = []
    i = 0
    while i < len(spans):
        cur = spans[i]
        while i + 1 < len(spans) and _ends_with_abbreviation(cur.text):
            nxt = spans[i + 1]
            cur = Span(text[cur.start:nxt.end], cur.start, nxt.end)
            i += 1
        merged.append(cur)
        i += 1
    return merged


def _ends_with_abbreviation(sentence: str) -> bool:
    if not sentence.endswith("."):
        return False
    words = _WORD_RE.findall(sentence)
    return bool(words) and len(words[-1]) <= 1 and not words[-1].isdigit()


KK_STOPWORDS = {
    "және", "бұл", "үшін", "болып", "емес", "деген", "сондықтан", "мысалы",
    "яғни", "бірақ", "өйткені", "себебі", "сонымен", "қазақ", "болады",
    "керек", "мен", "бір", "деп", "ол", "де", "да",
}
_KK_STRONG_STOPWORDS = KK_STOPWORDS - {"де", "да", "ол", "мен"}


def detect_language_hint(text: str) -> Optional[str]:
    """Грубая эвристика: 'kk' или 'ru'; None, если данных мало или алфавит не кириллица."""
    letters = [c for c in text if c.isalpha()]
    if len(letters) < 15:
        return None
    cyrillic = sum(1 for c in letters if "\u0400" <= c <= "\u04ff")
    if cyrillic < len(letters) * 0.5:
        return None
    kk_letters = sum(1 for c in letters if c in KK_ONLY_LETTERS)
    stop = len(set(tokenize(text)) & _KK_STRONG_STOPWORDS)
    if kk_letters / len(letters) >= 0.02 or stop >= 2:
        return "kk"
    if kk_letters == 0 and stop == 0:
        return "ru"
    return None


# --------------------------------------------------------------------------- #
# Проверка и восстановление цитат
# --------------------------------------------------------------------------- #
def quote_exists(text: str, quote: str) -> bool:
    """Строгая проверка: цитата — точная подстрока текста."""
    return bool(quote) and quote in text


def find_exact(text: str, quote: str) -> Optional[Span]:
    if not quote:
        return None
    idx = text.find(quote)
    if idx < 0:
        return None
    return Span(quote, idx, idx + len(quote))


def _find_flexible(text: str, quote: str) -> Optional[Span]:
    """Поиск без учёта регистра и с произвольными пробелами между словами."""
    parts = quote.split()
    if not parts:
        return None
    pattern = r"\s+".join(re.escape(p) for p in parts)
    m = re.search(pattern, text, flags=re.IGNORECASE | re.UNICODE)
    if not m:
        return None
    return Span(text[m.start():m.end()], m.start(), m.end())


def resolve_quote(
    text: str, quote: str, min_ratio: float = 0.72
) -> Optional[Span]:
    """Превращает цитату LLM в реальный фрагмент исходного текста.

    Порядок попыток:
    1. точное вхождение;
    2. вхождение после снятия кавычек/пробелов по краям;
    3. вхождение без учёта регистра и разных пробелов;
    4. нечёткое сопоставление с ближайшим предложением (difflib).

    Возвращает ``Span`` с *настоящим* текстом из ``text`` либо ``None``.
    Гарантия: если результат не None, то ``span.text == text[span.start:span.end]``.
    """
    if not isinstance(quote, str) or not quote.strip():
        return None

    for candidate in (quote, quote.strip(_QUOTE_CHARS)):
        span = find_exact(text, candidate)
        if span:
            return span

    stripped = quote.strip(_QUOTE_CHARS)
    span = _find_flexible(text, stripped)
    if span:
        return span

    needle = stripped.lower()
    best: Optional[Span] = None
    best_ratio = 0.0
    for sent in split_sentences(text):
        ratio = difflib.SequenceMatcher(None, needle, sent.text.lower()).ratio()
        if ratio > best_ratio:
            best, best_ratio = sent, ratio
    if best is not None and best_ratio >= min_ratio:
        return best
    return None


def excerpt(
    text: str,
    sent: Span,
    match_start: int,
    match_end: int,
    max_len: int = 180,
) -> Span:
    """Вырезает из предложения фрагмент не длиннее ``max_len`` вокруг совпадения.

    Результат всегда — подстрока ``text`` по границам слов.
    """
    if sent.end - sent.start <= max_len:
        return sent
    lo = max(sent.start, match_start - max_len // 4)
    hi = min(sent.end, lo + max_len)
    if hi < match_end:
        hi = min(sent.end, match_end)
        lo = max(sent.start, hi - max_len)
    if lo > sent.start:
        nxt = text.find(" ", lo, match_start if match_start > lo else hi)
        if nxt != -1:
            lo = nxt + 1
    if hi < sent.end:
        prv = text.rfind(" ", max(lo, match_end), hi)
        if prv != -1:
            hi = prv
    frag = text[lo:hi].strip()
    lo += len(text[lo:hi]) - len(text[lo:hi].lstrip())
    return Span(frag, lo, lo + len(frag))


def _overlaps(a: Span, b: Span) -> bool:
    return a.start < b.end and b.start < a.end


def word_windows(text: str, count: int) -> List[Span]:
    """``count`` реальных фрагментов из слов текста, равномерно по тексту."""
    matches = list(_WORD_RE.finditer(text))
    n = len(matches)
    if n == 0 or count <= 0:
        return []
    size = max(1, min(8, n // max(count, 1)))
    spans: List[Span] = []
    for i in range(count):
        first = min(i * n // count, n - 1)
        last = min(first + size - 1, n - 1)
        s, e = matches[first].start(), matches[last].end()
        spans.append(Span(text[s:e], s, e))
    return spans


def fallback_span(text: str, used: Iterable[Span], prefer_long: bool = True) -> Optional[Span]:
    """Реальный фрагмент текста, не пересекающийся с уже использованными.

    Сначала пробуем неиспользованные предложения (по убыванию длины),
    затем — окна из слов.
    """
    used_list: Sequence[Span] = list(used)
    sentences = [s for s in split_sentences(text) if len(s.text) >= 3]
    sentences.sort(key=lambda s: len(s.text), reverse=prefer_long)
    for sent in sentences:
        cand = excerpt(text, sent, sent.start, sent.start)
        if not any(_overlaps(cand, u) for u in used_list):
            return cand
    for count in (3, 6):
        for win in word_windows(text, count):
            if not any(_overlaps(win, u) for u in used_list):
                return win
    for win in word_windows(text, 3):
        if win.text and not any(win == u for u in used_list):
            return win
    return None
