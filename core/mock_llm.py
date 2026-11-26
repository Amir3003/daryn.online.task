"""Имитация LLM для демо (ключа OpenAI / KazLLM пока нет).

``generate`` принимает тот же запрос, что получила бы настоящая модель, —
текст, язык и рубрику — анализирует *реальный* текст эссе и возвращает
JSON-подобный словарь в формате, который ожидает ``core.evaluator``.
Все цитаты берутся из присланного текста.

Для подключения настоящей модели достаточно заменить тело ``generate``
вызовом API и вернуть словарь той же структуры.
"""
from __future__ import annotations

import asyncio
import hashlib
import re
from typing import Any, Dict, List, Optional, Tuple

from .nlp_utils import Span, excerpt, split_sentences, tokenize

MODEL_NAME = "Daryn Linguistic Engine 1.0 (встроенный анализатор)"

CONNECTIVES = {
    "ru": [
        "во-первых", "во-вторых", "однако", "поэтому", "таким образом",
        "например", "кроме того", "следовательно", "напротив", "в заключение",
        "потому что", "итак", "с одной стороны", "с другой стороны", "значит",
    ],
    "kk": [
        "алдымен", "сондықтан", "мысалы", "яғни", "бірақ", "алайда", "демек",
        "сонымен", "бір жағынан", "екінші жағынан", "қорытындылай", "өйткені",
        "себебі", "сол себепті", "сонымен қатар",
    ],
}
CONCLUSION = {
    "ru": ["в заключение", "таким образом", "итак", "подводя итог", "в итоге"],
    "kk": ["қорытындылай", "сонымен", "қорыта айтқанда", "демек"],
}
OPINION = {
    "ru": ["я думаю", "мне кажется", "по-моему", "я считаю", "на мой взгляд"],
    "kk": ["менің ойымша", "маған көрінеді", "менің пікірімше", "мен ойлаймын", "мен санаймын"],
}
COMMA_CONJ = {
    "ru": r"потому что|который|которая|которое|которые|которых|чтобы|хотя",
    "kk": r"бірақ|себебі|өйткені",
}

GRAMMAR_KEYS = ("граммат", "пунктуац", "орфограф", "грамотн", "сауаттылық", "емле", "тыныс")
ARGUMENT_KEYS = ("аргумент", "довод", "логик", "структур", "композиц", "тезис", "дәлел", "құрылым")
STYLE_KEYS = ("стил", "лексик", "речь", "словар", "сөз", "тіл", "мәнер")

# ключ проблемы -> (категория, шаблон пояснения, шаблон рекомендации)
ISSUES: Dict[str, Dict[str, Tuple[str, str, str]]] = {
    "ru": {
        "repeat_word": ("Стиль",
            "Слово «{w}» повторяется подряд — вероятно, опечатка или небрежность.",
            "Уберите повтор или замените одно из слов синонимом."),
        "lowercase_start": ("Грамматика",
            "Предложение начинается со строчной буквы.",
            "Начните предложение с заглавной буквы."),
        "punct_repeat": ("Пунктуация",
            "Повторяющиеся знаки препинания («{p}») нарушают нормы письменной речи.",
            "Оставьте один знак препинания (многоточие допустимо только там, где оно оправдано)."),
        "missing_comma": ("Пунктуация",
            "Перед союзом или союзным словом «{c}» не хватает запятой.",
            "Поставьте запятую перед «{c}»."),
        "long_sentence": ("Стиль",
            "Предложение слишком длинное ({n} слов) — его трудно воспринимать.",
            "Разбейте его на два–три более коротких предложения."),
        "opinion": ("Аргументация",
            "Тезис выражен как личное мнение и не подкреплён фактом, примером или ссылкой.",
            "Добавьте конкретный пример, статистику или цитату, подтверждающие мысль."),
        "too_short": ("Стиль",
            "Фраза слишком короткая и обрывочная, мысль не раскрыта.",
            "Объедините её с соседним предложением или раскройте мысль подробнее."),
        "generic_argument": ("Аргументация",
            "Утверждение стоит усилить: не хватает логической связки с предыдущим тезисом и примера.",
            "Добавьте связку («поэтому», «например», «следовательно») и конкретный аргумент."),
        "generic_style": ("Стиль",
            "Формулировка получилась общей и шаблонной.",
            "Замените общие слова более точными и выразительными."),
        "generic_grammar": ("Грамматика",
            "Проверьте согласование слов и порядок слов в этом фрагменте.",
            "Перечитайте фрагмент вслух и проверьте согласование."),
    },
    "kk": {
        "repeat_word": ("Стиль",
            "«{w}» сөзі қатар қайталанған — бұл қате немесе немқұрайлылық болуы мүмкін.",
            "Қайталануды алып тастаңыз немесе бір сөзді синонимімен ауыстырыңыз."),
        "lowercase_start": ("Грамматика",
            "Сөйлем кіші әріптен басталған.",
            "Сөйлемді бас әріптен бастаңыз."),
        "punct_repeat": ("Пунктуация",
            "Тыныс белгілерінің қайталануы («{p}») жазбаша тіл нормасына сай емес.",
            "Бір ғана тыныс белгісін қалдырыңыз."),
        "missing_comma": ("Пунктуация",
            "«{c}» жалғаулығының алдында үтір жоқ.",
            "«{c}» алдына үтір қойыңыз."),
        "long_sentence": ("Стиль",
            "Сөйлем тым ұзын ({n} сөз), оны түсіну қиын.",
            "Оны екі-үш қысқа сөйлемге бөліңіз."),
        "opinion": ("Аргументация",
            "Пікір жеке көзқарас ретінде берілген, бірақ нақты дерекпен немесе мысалмен бекітілмеген.",
            "Ойыңызды растайтын нақты мысал, дерек немесе дәйексөз қосыңыз."),
        "too_short": ("Стиль",
            "Сөйлем тым қысқа, ой толық ашылмаған.",
            "Көрші сөйлеммен біріктіріңіз немесе ойды толығырақ ашыңыз."),
        "generic_argument": ("Аргументация",
            "Бұл тұжырымды күшейту керек: алдыңғы ойға логикалық байланыс пен мысал жетіспейді.",
            "Байланыстырушы сөз («сондықтан», «мысалы», «демек») және нақты дәлел қосыңыз."),
        "generic_style": ("Стиль",
            "Тұжырым жалпы және үйреншікті болып шыққан.",
            "Жалпы сөздерді нақтырақ және әсерлірек сөздермен ауыстырыңыз."),
        "generic_grammar": ("Грамматика",
            "Осы үзіндідегі сөздердің қиысуын және сөз тәртібін тексеріңіз.",
            "Үзіндіні дауыстап оқып, қиысуды тексеріңіз."),
    },
}

# приоритет обнаружения (меньше — важнее)
PRIORITY = {
    "repeat_word": 1, "lowercase_start": 2, "punct_repeat": 3, "missing_comma": 4,
    "long_sentence": 5, "opinion": 6, "too_short": 7,
}
GENERIC_ORDER = ["generic_argument", "generic_style", "generic_grammar"]

COMMENTS = {
    "ru": ["Отлично", "Хорошо, есть небольшие замечания",
           "Удовлетворительно, требуется доработка", "Требуется существенная доработка"],
    "kk": ["Өте жақсы", "Жақсы, шағын ескертулер бар",
           "Қанағаттанарлық, жетілдіру қажет", "Айтарлықтай жетілдіру қажет"],
}


# --------------------------------------------------------------------------- #
# Вспомогательное
# --------------------------------------------------------------------------- #
def _jitter(seed: str, spread: float) -> float:
    """Детерминированный "шум" в диапазоне [-spread, +spread]."""
    h = int(hashlib.md5(seed.encode("utf-8")).hexdigest()[:8], 16)
    return ((h % 2001) / 1000.0 - 1.0) * spread


def _count_phrases(text_lower: str, phrases: List[str]) -> int:
    return sum(1 for p in phrases if p in text_lower)


def _metrics(text: str, sentences: List[Span], lang: str) -> Dict[str, Any]:
    words = tokenize(text)
    n = len(words)
    low = text.lower()
    return {
        "n": n,
        "sentences": len(sentences),
        "diversity": (len(set(words)) / n) if n else 0.0,
        "connectives": _count_phrases(low, CONNECTIVES[lang]),
        "avg_len": n / max(len(sentences), 1),
        "conclusion": _count_phrases(low, CONCLUSION[lang]) > 0,
    }


# --------------------------------------------------------------------------- #
# Поиск проблем в реальном тексте
# --------------------------------------------------------------------------- #
def _detect_issues(text: str, sentences: List[Span], lang: str) -> List[Dict[str, Any]]:
    found: List[Dict[str, Any]] = []
    comma_re = re.compile(r"(\S)\s+(" + COMMA_CONJ[lang] + r")(?!\w)", re.IGNORECASE | re.UNICODE)
    for idx, sent in enumerate(sentences):
        s = sent.text
        words = re.findall(r"\w+", s, flags=re.UNICODE)

        m = re.search(r"\b(\w{2,})\s+\1\b", s, flags=re.IGNORECASE | re.UNICODE)
        if m:
            found.append(_issue("repeat_word", idx, sent, m, w=m.group(1)))

        if idx > 0 and s[:1].isalpha() and s[:1].islower():
            prev_words = re.findall(r"\w+", sentences[idx - 1].text, flags=re.UNICODE)
            if not prev_words or len(prev_words[-1]) > 2:
                found.append(_issue("lowercase_start", idx, sent, None))

        m = re.search(r"[!?]{2,}|,{2,}|\.{4,}|\s,|\s\.(?!\.)", s)
        if m:
            found.append(_issue("punct_repeat", idx, sent, m, p=m.group(0).strip() or m.group(0)))

        for m in comma_re.finditer(s):
            if m.group(1) not in ",;:—–-":
                found.append(_issue("missing_comma", idx, sent, m, c=m.group(2)))
                break

        if len(words) > 25:
            found.append(_issue("long_sentence", idx, sent, None, n=len(words)))

        low = s.lower()
        if any(p in low for p in OPINION[lang]) and not re.search(r"\d", s):
            found.append(_issue("opinion", idx, sent, None))

        if 1 <= len(words) <= 3 and len(s) >= 4 and len(sentences) > 3:
            found.append(_issue("too_short", idx, sent, None))
    return found


def _issue(key: str, idx: int, sent: Span, match: Optional["re.Match[str]"], **params: Any) -> Dict[str, Any]:
    if match is not None:
        ms, me = sent.start + match.start(), sent.start + match.end()
    else:
        ms = me = sent.start
    return {"key": key, "idx": idx, "sent": sent, "ms": ms, "me": me, "params": params}


def _build_errors(text: str, sentences: List[Span], lang: str) -> List[Dict[str, Any]]:
    """Выбирает ровно 3 замечания с реальными цитатами."""
    candidates = sorted(_detect_issues(text, sentences, lang), key=lambda c: (PRIORITY[c["key"]], c["idx"]))
    chosen: List[Dict[str, Any]] = []
    used_sent: set = set()
    used_cat: set = set()

    for strict in (True, False):  # сначала разные категории, потом — любые
        for c in candidates:
            if len(chosen) == 3:
                break
            category = ISSUES[lang][c["key"]][0]
            if c["idx"] in used_sent or (strict and category in used_cat):
                continue
            chosen.append(c)
            used_sent.add(c["idx"])
            used_cat.add(category)

    # добираем общими замечаниями по ещё не использованным предложениям
    free = [i for i in range(len(sentences)) if i not in used_sent]
    free.sort(key=lambda i: -len(sentences[i].text))
    for g, idx in zip(GENERIC_ORDER, free):
        if len(chosen) == 3:
            break
        sent = sentences[idx]
        chosen.append({"key": g, "idx": idx, "sent": sent, "ms": sent.start, "me": sent.start, "params": {}})
        used_sent.add(idx)

    chosen.sort(key=lambda c: c["sent"].start)

    errors = []
    for c in chosen:
        category, expl, sugg = ISSUES[lang][c["key"]]
        frag = excerpt(text, c["sent"], c["ms"], c["me"])
        errors.append({
            "category": category,
            "exact_quote": frag.text,
            "explanation": expl.format(**c["params"]),
            "suggestion": sugg.format(**c["params"]),
        })
    return errors


# --------------------------------------------------------------------------- #
# Оценки, сильные стороны, уверенность
# --------------------------------------------------------------------------- #
def _strengths(m: Dict[str, Any], lang: str) -> List[str]:
    ru = lang == "ru"
    pct = round(m["diversity"] * 100)
    avg = round(m["avg_len"], 1)
    options: List[Tuple[bool, str]] = [
        (m["connectives"] >= 2,
         f"Грамотно использованы связующие слова и логические переходы ({m['connectives']} шт.), текст получился связным."
         if ru else f"Байланыстырушы сөздер мен логикалық өтулер орынды қолданылған ({m['connectives']}), мәтін байланысты шыққан."),
        (m["diversity"] >= 0.6 and m["n"] >= 20,
         f"Разнообразный словарный запас: доля уникальных слов — {pct}%."
         if ru else f"Сөздік қор бай және алуан түрлі: бірегей сөздер үлесі — {pct}%."),
        (8 <= m["avg_len"] <= 20,
         f"Длина предложений сбалансирована (в среднем {avg} слов), текст легко читается."
         if ru else f"Сөйлем ұзындығы теңгерімді (орта есеппен {avg} сөз), мәтін оңай оқылады."),
        (m["sentences"] >= 4,
         f"Мысль выстроена последовательно: в тексте {m['sentences']} предложений."
         if ru else f"Ой дәйекті құрылған: мәтінде {m['sentences']} сөйлем бар."),
        (m["n"] >= 120,
         f"Достаточный объём работы ({m['n']} слов): тема раскрыта развёрнуто."
         if ru else f"Жұмыс көлемі жеткілікті ({m['n']} сөз): тақырып кеңінен ашылған."),
        (m["conclusion"],
         "В работе есть заключительный вывод, что усиливает композицию."
         if ru else "Жұмыста қорытынды бар, бұл композицияны күшейтеді."),
        (True,
         "Работа написана по теме, позиция автора прослеживается."
         if ru else "Жұмыс тақырыпқа сай жазылған, автордың ұстанымы байқалады."),
        (True,
         "Текст читается связно и не содержит грубых смысловых ошибок."
         if ru else "Мәтін байланысты оқылады және мағыналық өрескел қателері жоқ."),
    ]
    return [t for ok, t in options if ok][:2]


def _criterion_quality(name: str, base: float, m: Dict[str, Any], counts: Dict[str, int], seed: str) -> float:
    low = name.lower()
    q = base
    if any(k in low for k in GRAMMAR_KEYS):
        q += 0.05 - 0.08 * counts.get("Грамматика", 0) - 0.06 * counts.get("Пунктуация", 0)
    elif any(k in low for k in ARGUMENT_KEYS):
        q += 0.10 * min(1.0, m["connectives"] / 3) - 0.10 - 0.08 * counts.get("Аргументация", 0)
    elif any(k in low for k in STYLE_KEYS):
        q += 0.15 * (m["diversity"] - 0.55) - 0.05 * counts.get("Стиль", 0)
    q += _jitter(seed + name, 0.05)
    return max(0.2, min(0.98, q))


def _detail(name: str, m: Dict[str, Any], counts: Dict[str, int], lang: str) -> str:
    """Короткое обоснование оценки по критерию на основе реальных метрик текста."""
    low = name.lower()
    ru = lang == "ru"
    pct = round(m["diversity"] * 100)
    avg = round(m["avg_len"], 1)
    if any(k in low for k in GRAMMAR_KEYS):
        n = counts.get("Грамматика", 0) + counts.get("Пунктуация", 0)
        if ru:
            return f"Замечаний по грамотности и пунктуации: {n}." if n else "Грубых нарушений грамотности не обнаружено."
        return f"Сауаттылық пен тыныс белгілері бойынша ескертулер: {n}." if n else "Сауаттылық бойынша өрескел қателер байқалмады."
    if any(k in low for k in ARGUMENT_KEYS):
        if ru:
            return f"Связующих элементов: {m['connectives']}; " + ("вывод присутствует." if m["conclusion"] else "вывод выражен слабо.")
        return f"Байланыстырушы элементтер: {m['connectives']}; " + ("қорытынды бар." if m["conclusion"] else "қорытынды әлсіз.")
    if any(k in low for k in STYLE_KEYS):
        if ru:
            return f"Лексическое разнообразие — {pct}%, средняя длина предложения — {avg} слов."
        return f"Лексикалық алуантүрлілік — {pct}%, сөйлемнің орташа ұзындығы — {avg} сөз."
    if ru:
        return f"Объём — {m['n']} слов, предложений — {m['sentences']}."
    return f"Көлемі — {m['n']} сөз, сөйлем саны — {m['sentences']}."


def _round_score(value: float, max_score: float) -> float:
    step = 0.5 if max_score <= 20 else 1.0
    score = round(value / step) * step
    return float(max(0.0, min(max_score, score)))


# --------------------------------------------------------------------------- #
# Публичная точка входа
# --------------------------------------------------------------------------- #
async def generate(text: str, language: str, rubric: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Имитирует ответ LLM. Структура словаря = контракт для ``evaluator``."""
    await asyncio.sleep(0.35)  # небольшая пауза: имитирует обращение к внешней модели

    lang = language if language in ("ru", "kk") else "ru"
    sentences = split_sentences(text)
    m = _metrics(text, sentences, lang)
    errors = _build_errors(text, sentences, lang)
    counts: Dict[str, int] = {}
    for e in errors:
        counts[e["category"]] = counts.get(e["category"], 0) + 1

    real_issues = sum(1 for c in _detect_issues(text, sentences, lang))
    base = (
        0.50
        + 0.20 * min(1.0, max(0.0, (m["diversity"] - 0.4) / 0.35))
        + 0.10 * min(1.0, m["connectives"] / 3)
        + 0.08 * min(1.0, m["n"] / 150)
        + (0.07 if 8 <= m["avg_len"] <= 22 else 0.0)
        - 0.06 * min(real_issues, 5)
        - (0.30 * (1 - m["n"] / 60) if m["n"] < 60 else 0.0)
    )
    base = max(0.35, min(0.96, base))
    seed = hashlib.md5(text.encode("utf-8")).hexdigest()[:12]

    scores = []
    for item in rubric:
        q = _criterion_quality(item["name"], base, m, counts, seed)
        comment_idx = 0 if q >= 0.85 else 1 if q >= 0.65 else 2 if q >= 0.45 else 3
        scores.append({
            "criterion": item["name"],
            "score": _round_score(q * item["max_score"], item["max_score"]),
            "max_score": item["max_score"],
            "comment": f"{COMMENTS[lang][comment_idx]}. {_detail(item['name'], m, counts, lang)}",
        })

    confidence = 62 + min(m["n"], 150) / 150 * 24
    confidence += 4 if m["sentences"] >= 5 else 0
    confidence -= 8 if m["n"] < 30 else 0
    confidence += _jitter(seed, 2.0) + 2.0
    confidence = int(max(40, min(96, round(confidence))))

    return {
        "model": MODEL_NAME,
        "confidence": confidence,
        "scores": scores,
        "strengths": _strengths(m, lang),
        "errors": errors,
    }
