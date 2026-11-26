"""Оценка эссе по рубрике: валидация входа, анализ, проверка ответа, статус.

Ключевая гарантия: каждая ошибка в итоговом ответе содержит
``exact_quote`` — точную подстроку присланного текста. Выдуманные цитаты
исправляются (ближайший реальный фрагмент) либо отбрасываются и
заменяются замечанием встроенного анализатора по реальному тексту.
"""
from __future__ import annotations

import hashlib
import time
from typing import Any, Dict, List, Optional, Tuple

from . import llm_client, mock_llm
from .nlp_utils import (
    Span,
    count_words,
    detect_language_hint,
    fallback_span,
    resolve_quote,
)

MAX_WORDS = 500
MIN_WORDS = 5
SHORT_ANSWER_WORDS = 35
LOW_CONFIDENCE = 70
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


def normalize_rubric(rubric: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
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


def _overlaps(a: Span, b: Span) -> bool:
    return a.start < b.end and b.start < a.end


def _verify_errors(
    text: str,
    raw_errors: List[Dict[str, Any]],
    base_errors: List[Dict[str, Any]],
    lang: str,
) -> Tuple[List[Dict[str, Any]], int]:
    """Проверяет цитаты. Возвращает (ровно N_ERRORS ошибок, сколько цитат пришлось исправить/заменить).

    Ошибка, чью цитату не удалось найти в тексте, отбрасывается целиком
    (иначе пояснение не соответствовало бы цитате) и заменяется замечанием
    из ``base_errors`` — встроенного анализатора — либо нейтральным заполнителем.
    """
    verified: List[Dict[str, Any]] = []
    used: List[Span] = []
    corrected = 0

    def add(item: Dict[str, Any]) -> bool:
        nonlocal corrected
        original = item.get("exact_quote", "")
        span = resolve_quote(text, original) if isinstance(original, str) else None
        if span is None or any(_overlaps(span, u) for u in used):
            return False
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
            "verified": text[span.start:span.end] == span.text,
        })
        return True

    for item in raw_errors:
        if len(verified) >= N_ERRORS:
            break
        if not add(item):
            corrected += 1
    for item in base_errors:
        if len(verified) >= N_ERRORS:
            break
        add(item)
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

    verified.sort(key=lambda e: e["start"])
    return verified, corrected


def _merge_llm(base: Dict[str, Any], llm: Dict[str, Any]) -> Dict[str, Any]:
    """Накладывает валидные поля ответа внешней LLM на результат встроенного анализатора."""
    merged = dict(base)
    by_name = {s["criterion"].strip().lower(): s for s in llm.get("scores", [])}
    scores = []
    for s in base["scores"]:
        o = by_name.get(s["criterion"].strip().lower())
        scores.append(dict(s, score=o["score"], comment=o["comment"] or s["comment"]) if o else s)
    merged["scores"] = scores
    if llm.get("strengths"):
        merged["strengths"] = (llm["strengths"] + base["strengths"])[:N_STRENGTHS]
    if llm.get("errors"):
        merged["errors"] = llm["errors"]
        merged["base_errors"] = base["errors"]
    if llm.get("confidence") is not None:
        merged["confidence"] = llm["confidence"]
    return merged


async def evaluate_essay(
    text: str,
    language: str,
    rubric: List[Dict[str, Any]],
    *,
    llm: Optional[llm_client.LLMSettings] = None,
    title: Optional[str] = None,
) -> Dict[str, Any]:
    started = time.perf_counter()

    text = (text or "").replace("\r\n", "\n").replace("\r", "\n").strip()
    if not text:
        raise EvaluationError("Текст эссе пуст. Вставьте работу ученика.")
    words = count_words(text)
    if words > MAX_WORDS:
        raise EvaluationError(f"Текст слишком длинный: {words} слов (максимум {MAX_WORDS}).")
    if words < MIN_WORDS:
        raise EvaluationError(f"Текст слишком короткий: нужно минимум {MIN_WORDS} слов (сейчас — {words}).")

    hint = detect_language_hint(text)
    if language == "auto":
        language = hint or "ru"
    if language not in SUPPORTED_LANGUAGES:
        raise EvaluationError("Язык должен быть «kk» (казахский) или «ru» (русский).")

    rubric = normalize_rubric(rubric)

    try:
        raw = await mock_llm.generate(text, language, rubric)
    except Exception as exc:
        raise EvaluationError("Встроенный анализатор временно недоступен. Повторите попытку.", 503) from exc

    warnings: List[str] = []
    engine = "builtin"
    if llm is not None:
        try:
            llm_raw = await llm_client.analyze(llm, text, language, rubric)
            raw = _merge_llm(raw, llm_raw)
            engine = f"llm:{llm.label}"
        except llm_client.LLMError as exc:
            warnings.append(f"Внешний LLM недоступен ({exc}) — использован встроенный анализатор.")

    errors, corrected = _verify_errors(
        text, list(raw.get("errors", [])), list(raw.get("base_errors", raw.get("errors", []))), language
    )

    strengths = [str(s) for s in raw.get("strengths", []) if str(s).strip()][:N_STRENGTHS]
    for filler in FILLER_STRENGTHS[language]:
        if len(strengths) >= N_STRENGTHS:
            break
        if filler not in strengths:
            strengths.append(filler)

    by_name = {s["criterion"]: s for s in raw.get("scores", [])}
    scores = []
    for crit in rubric:
        s = by_name.get(crit["name"], {})
        try:
            value = float(s.get("score", 0.0))
        except (TypeError, ValueError):
            value = 0.0
        scores.append({
            "criterion": crit["name"],
            "score": max(0.0, min(crit["max_score"], value)),
            "max_score": crit["max_score"],
            "comment": str(s.get("comment", "")),
        })

    total = round(sum(s["score"] for s in scores), 2)
    max_total = round(sum(s["max_score"] for s in scores), 2)

    confidence = int(raw.get("confidence", 70))
    reasons: List[str] = []
    if hint is not None and hint != language:
        warnings.append(LANG_WARNINGS["ru"]["kk_text" if hint == "kk" else "ru_text"])
        confidence -= 15
        reasons.append("Язык работы не совпадает с выбранным")
    if corrected:
        confidence -= 2 * min(corrected, 3)
    confidence = max(30, min(99, confidence))

    if words < SHORT_ANSWER_WORDS:
        reasons.insert(0, f"Слишком короткий ответ ({words} сл., менее {SHORT_ANSWER_WORDS}) — требует ручной проверки")
    if confidence < LOW_CONFIDENCE:
        reasons.append(f"Низкая уверенность ИИ ({confidence}%)")

    return {
        "work_id": "W-" + hashlib.md5(text.encode("utf-8")).hexdigest()[:6].upper(),
        "title": (title or "").strip()[:120] or None,
        "text": text,
        "language": language,
        "detected_language": hint or language,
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
        "needs_review": bool(reasons),
        "review_reasons": reasons,
        "status": "manual_review" if reasons else "recommended",
        "engine": engine,
        "model": raw.get("model", mock_llm.MODEL_NAME) if engine == "builtin" else llm.label,  # type: ignore[union-attr]
        "processing_ms": int((time.perf_counter() - started) * 1000),
    }
