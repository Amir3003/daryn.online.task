"""Оценка эссе по рубрике: валидация входа, вызов LLM, проверка ответа.

Ключевая гарантия: каждая ошибка в итоговом ответе содержит
``exact_quote`` — точную подстроку присланного текста. Выдуманные цитаты
исправляются (ближайший реальный фрагмент) либо заменяются реальным
предложением из эссе.
"""
from __future__ import annotations

from typing import Any, Dict, List, Tuple

from . import mock_llm
from .nlp_utils import (
    Span,
    count_words,
    detect_language_hint,
    fallback_span,
    resolve_quote,
)

MAX_WORDS = 500
MIN_WORDS = 5
MAX_CRITERIA = 6
SUPPORTED_LANGUAGES = ("ru", "kk")
N_STRENGTHS = 2
N_ERRORS = 3

LANG_WARNINGS = {
    "ru": {
        "kk_text": "Текст похож на казахский, но выбран русский язык — уверенность оценки снижена.",
        "ru_text": "Текст похож на русский, но выбран казахский язык — уверенность оценки снижена.",
    },
    "kk": {
        "kk_text": "Мәтін қазақ тіліне ұқсайды, бірақ орыс тілі таңдалған — бағалау сенімділігі төмендетілді.",
        "ru_text": "Мәтін орыс тіліне ұқсайды, бірақ қазақ тілі таңдалған — бағалау сенімділігі төмендетілді.",
    },
}
FILLER_STRENGTHS = {
    "ru": ["Работа написана по теме, позиция автора прослеживается.",
           "Текст читается связно и не содержит грубых смысловых ошибок."],
    "kk": ["Жұмыс тақырыпқа сай жазылған, автордың ұстанымы байқалады.",
           "Мәтін байланысты оқылады және мағыналық өрескел қателері жоқ."],
}
FILLER_ERROR = {
    "ru": ("Стиль", "Фрагмент можно сформулировать точнее.", "Уточните формулировку и добавьте конкретику."),
    "kk": ("Стиль", "Бұл үзіндіні нақтырақ тұжырымдауға болады.", "Тұжырымды нақтылап, нақты мәлімет қосыңыз."),
}


class EvaluationError(Exception):
    """Ошибка пользовательских данных (показывается преподавателю)."""

    def __init__(self, message: str, status_code: int = 422) -> None:
        super().__init__(message)
        self.message = message
        self.status_code = status_code


def _normalize_rubric(rubric: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    if not rubric:
        raise EvaluationError("Добавьте хотя бы один критерий оценивания.")
    if len(rubric) > MAX_CRITERIA:
        raise EvaluationError(f"Критериев не может быть больше {MAX_CRITERIA}.")
    result = []
    for i, item in enumerate(rubric, start=1):
        name = str(item.get("name", "")).strip()
        try:
            max_score = float(item.get("max_score"))
        except (TypeError, ValueError):
            raise EvaluationError(f"Критерий №{i}: максимальный балл должен быть числом.")
        if not name:
            raise EvaluationError(f"Критерий №{i}: укажите название.")
        if not (0 < max_score <= 100):
            raise EvaluationError(f"Критерий «{name}»: максимальный балл должен быть от 0 до 100.")
        result.append({"name": name, "max_score": max_score})
    return result


def _verify_errors(text: str, raw_errors: List[Dict[str, Any]], lang: str) -> Tuple[List[Dict[str, Any]], int]:
    """Проверяет цитаты; возвращает (ошибки, сколько цитат пришлось исправить)."""
    verified: List[Dict[str, Any]] = []
    used: List[Span] = []
    corrected = 0

    for item in raw_errors:
        original = item.get("exact_quote", "")
        span = resolve_quote(text, original)
        if span is not None and any(span.start < u.end and u.start < span.end for u in used):
            span = None  # дубль/пересечение с уже использованной цитатой
        if span is None:
            span = fallback_span(text, used)
        if span is None:
            continue
        if span.text != original:
            corrected += 1
        used.append(span)
        verified.append({
            "category": str(item.get("category", "")),
            "exact_quote": span.text,
            "explanation": str(item.get("explanation", "")),
            "suggestion": str(item.get("suggestion", "")),
            "start": span.start,
            "end": span.end,
            "verified": text[span.start:span.end] == span.text and span.text in text,
        })

    # добираем до N_ERRORS, если LLM вернула меньше
    while len(verified) < N_ERRORS:
        span = fallback_span(text, used)
        if span is None:
            break
        category, expl, sugg = FILLER_ERROR[lang]
        used.append(span)
        corrected += 1
        verified.append({
            "category": category, "exact_quote": span.text, "explanation": expl,
            "suggestion": sugg, "start": span.start, "end": span.end, "verified": True,
        })

    verified = verified[:N_ERRORS]
    verified.sort(key=lambda e: e["start"])
    return verified, corrected


async def evaluate_essay(text: str, language: str, rubric: List[Dict[str, Any]]) -> Dict[str, Any]:
    if language not in SUPPORTED_LANGUAGES:
        raise EvaluationError("Язык должен быть «kk» (казахский) или «ru» (русский).")

    text = (text or "").replace("\r\n", "\n").replace("\r", "\n").strip()
    if not text:
        raise EvaluationError("Текст эссе пуст. Вставьте работу ученика.")
    words = count_words(text)
    if words > MAX_WORDS:
        raise EvaluationError(f"Текст слишком длинный: {words} слов (максимум {MAX_WORDS}).")
    if words < MIN_WORDS:
        raise EvaluationError(f"Текст слишком короткий: нужно минимум {MIN_WORDS} слов (сейчас — {words}).")

    rubric = _normalize_rubric(rubric)

    try:
        raw = await mock_llm.generate(text, language, rubric)
    except Exception as exc:  # настоящая LLM может упасть по сети/квоте
        raise EvaluationError("Сервис ИИ временно недоступен. Повторите попытку.", 503) from exc

    errors, corrected = _verify_errors(text, list(raw.get("errors", [])), language)

    strengths = [str(s) for s in raw.get("strengths", []) if str(s).strip()][:N_STRENGTHS]
    for filler in FILLER_STRENGTHS[language]:
        if len(strengths) >= N_STRENGTHS:
            break
        if filler not in strengths:
            strengths.append(filler)

    # баллы: только по рубрике пользователя, в допустимых пределах
    by_name = {s["criterion"]: s for s in raw.get("scores", [])}
    scores = []
    for crit in rubric:
        s = by_name.get(crit["name"], {})
        value = float(s.get("score", 0.0))
        scores.append({
            "criterion": crit["name"],
            "score": max(0.0, min(crit["max_score"], value)),
            "max_score": crit["max_score"],
            "comment": str(s.get("comment", "")),
        })

    total = round(sum(s["score"] for s in scores), 2)
    max_total = round(sum(s["max_score"] for s in scores), 2)

    confidence = int(raw.get("confidence", 70))
    warnings: List[str] = []
    hint = detect_language_hint(text)
    if hint is not None and hint != language:
        warnings.append(LANG_WARNINGS["ru"]["kk_text" if hint == "kk" else "ru_text"]
                        if language == "ru" else
                        LANG_WARNINGS["kk"]["kk_text" if hint == "kk" else "ru_text"])
        confidence -= 15
    if corrected:
        confidence -= 2 * min(corrected, 3)
    confidence = max(30, min(99, confidence))

    return {
        "text": text,
        "language": language,
        "word_count": words,
        "total_score": total,
        "max_total": max_total,
        "percent": round(total / max_total * 100) if max_total else 0,
        "confidence": confidence,
        "scores": scores,
        "strengths": strengths,
        "errors": errors,
        "quotes_corrected": corrected,
        "warnings": warnings,
        "model": raw.get("model", mock_llm.MODEL_NAME),
    }
