"""Daryn Online — ИИ-проверка эссе (FastAPI).

Локальный запуск:  uvicorn main:app --reload
Vercel:            см. vercel.json (точка входа — main.py, переменная ``app``).
"""
from __future__ import annotations

import asyncio
import csv
import io
import json
from datetime import date
from pathlib import Path
from typing import Any, Dict, List, Literal, Optional

from fastapi import FastAPI, File, Form, Request, UploadFile
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field, TypeAdapter, ValidationError

from core import llm_client, samples
from core.batch_parser import MAX_FILE_BYTES, ParseError, parse_upload
from core.evaluator import (
    MAX_CRITERIA,
    MAX_WORDS,
    EvaluationError,
    evaluate_essay,
    normalize_rubric,
)

BASE_DIR = Path(__file__).resolve().parent
STATIC_DIR = BASE_DIR / "static"

MAX_BATCH_FILES = 10
MAX_BATCH_WORKS = 12
BATCH_CONCURRENCY = 4

app = FastAPI(
    title="Daryn Online — ИИ-проверка эссе",
    description="Оценка эссе на казахском и русском языках по рубрике: баллы, уверенность, точные цитаты ошибок.",
    version="1.0.0",
)


# --------------------------------------------------------------------------- #
# Схемы
# --------------------------------------------------------------------------- #
class RubricItem(BaseModel):
    name: str = Field(..., min_length=1, max_length=80, description="Название критерия")
    max_score: float = Field(..., gt=0, le=100, description="Максимальный балл")


class EvaluateRequest(BaseModel):
    text: str = Field(..., max_length=20000, description=f"Текст эссе (до {MAX_WORDS} слов)")
    language: Literal["kk", "ru"] = Field("ru", description="kk — казахский, ru — русский")
    rubric: List[RubricItem] = Field(
        default_factory=lambda: [RubricItem(**c) for c in samples.RUBRIC_TEMPLATES["ru"]["criteria"]],
        max_length=MAX_CRITERIA,
        description=f"Критерии оценивания (до {MAX_CRITERIA})",
    )
    title: Optional[str] = Field(None, max_length=120, description="Название работы / ФИО (необязательно)")


class CriterionScore(BaseModel):
    criterion: str
    score: float
    max_score: float
    comment: str


class ErrorItem(BaseModel):
    category: str
    exact_quote: str
    explanation: str
    suggestion: str
    start: int
    end: int
    verified: bool


class EvaluateResponse(BaseModel):
    work_id: str
    title: Optional[str] = None
    text: str
    language: str
    detected_language: str
    word_count: int
    total_score: float
    max_total: float
    percent: int
    confidence: int
    scores: List[CriterionScore]
    strengths: List[str]
    errors: List[ErrorItem]
    quotes_corrected: int
    warnings: List[str]
    needs_review: bool
    review_reasons: List[str]
    status: Literal["recommended", "manual_review"]
    engine: str
    model: str
    processing_ms: int


class SkippedItem(BaseModel):
    title: str
    reason: str


class BatchResponse(BaseModel):
    items: List[EvaluateResponse]
    skipped: List[SkippedItem]


class SampleBatchRequest(BaseModel):
    rubric: Optional[List[RubricItem]] = Field(None, max_length=MAX_CRITERIA)


class ExportCriterion(BaseModel):
    name: str = Field(..., max_length=120)
    ai: float
    final: float
    max: float


class ExportRow(BaseModel):
    work_id: str = Field(..., max_length=40)
    title: str = Field("", max_length=200)
    language: str = Field("", max_length=8)
    word_count: int = 0
    ai_total: float = 0
    final_total: float = 0
    max_total: float = 0
    percent: int = 0
    confidence: int = 0
    status: str = Field("", max_length=60)
    confirmed: bool = False
    processing_ms: int = 0
    errors_count: int = 0
    criteria: List[ExportCriterion] = Field(default_factory=list, max_length=MAX_CRITERIA)


class ExportRequest(BaseModel):
    rows: List[ExportRow] = Field(..., min_length=1, max_length=500)


# --------------------------------------------------------------------------- #
# Обработка ошибок (сообщения на русском)
# --------------------------------------------------------------------------- #
@app.exception_handler(EvaluationError)
async def evaluation_error_handler(_: Request, exc: EvaluationError) -> JSONResponse:
    return JSONResponse(status_code=exc.status_code, content={"detail": exc.message})


@app.exception_handler(RequestValidationError)
async def validation_error_handler(_: Request, exc: RequestValidationError) -> JSONResponse:
    err = exc.errors()[0] if exc.errors() else {}
    loc = [str(p) for p in err.get("loc", []) if p not in ("body", "query")]
    field = ".".join(loc)
    kind = err.get("type", "")
    if loc and loc[0] == "text":
        msg = "Текст эссе слишком длинный." if "too_long" in kind else "Передайте текст эссе в поле «text»."
    elif loc and loc[0] == "language":
        msg = "Язык должен быть «kk» (казахский) или «ru» (русский)."
    elif loc and loc[0] == "rubric" and "too_long" in kind and len(loc) == 1:
        msg = f"Критериев не может быть больше {MAX_CRITERIA}."
    elif loc and loc[0] == "rubric":
        msg = "Некорректный критерий: нужны название и максимальный балл (от 0 до 100)."
    elif loc and loc[0] == "files":
        msg = "Выберите хотя бы один файл (.txt, .docx или .csv)."
    elif loc and loc[0] == "rows":
        msg = "Нет данных для экспорта."
    else:
        msg = "Некорректный запрос" + (f" (поле «{field}»)." if field else ".")
    return JSONResponse(status_code=422, content={"detail": msg})


# --------------------------------------------------------------------------- #
# Вспомогательное
# --------------------------------------------------------------------------- #
def llm_from_request(request: Request) -> Optional[llm_client.LLMSettings]:
    """Настройки внешней LLM из заголовков запроса (ключ нигде не сохраняется)."""
    try:
        return llm_client.build_settings(
            request.headers.get("x-llm-key", ""),
            request.headers.get("x-llm-base-url", ""),
            request.headers.get("x-llm-model", ""),
        )
    except llm_client.LLMSettingsError as exc:
        raise EvaluationError(f"Настройки LLM API: {exc}") from exc


async def _evaluate_many(
    works: List[Dict[str, Any]],
    rubric_for: Any,
    llm: Optional[llm_client.LLMSettings],
) -> BatchResponse:
    sem = asyncio.Semaphore(BATCH_CONCURRENCY)
    skipped: List[SkippedItem] = []

    async def one(work: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        async with sem:
            try:
                language = work.get("language") or "auto"
                rubric = rubric_for(work["text"], language)
                return await evaluate_essay(work["text"], language, rubric, llm=llm, title=work["title"])
            except EvaluationError as exc:
                skipped.append(SkippedItem(title=work["title"], reason=exc.message))
            except Exception:
                skipped.append(SkippedItem(title=work["title"], reason="Внутренняя ошибка обработки работы."))
            return None

    results = await asyncio.gather(*(one(w) for w in works))
    return BatchResponse(items=[r for r in results if r], skipped=skipped)  # type: ignore[arg-type]


def _template_rubric_for(text: str, language: str) -> List[Dict[str, Any]]:
    from core.nlp_utils import detect_language_hint

    lang = language if language in ("kk", "ru") else (detect_language_hint(text) or "ru")
    return [dict(c) for c in samples.RUBRIC_TEMPLATES[lang]["criteria"]]


# --------------------------------------------------------------------------- #
# API
# --------------------------------------------------------------------------- #
@app.post("/api/evaluate", response_model=EvaluateResponse, summary="Оценить эссе")
async def api_evaluate(payload: EvaluateRequest, request: Request) -> dict:
    return await evaluate_essay(
        text=payload.text,
        language=payload.language,
        rubric=[r.model_dump() for r in payload.rubric],
        llm=llm_from_request(request),
        title=payload.title,
    )


@app.post("/api/evaluate/batch", response_model=BatchResponse, summary="Пакетная проверка файлов")
async def api_evaluate_batch(
    request: Request,
    files: List[UploadFile] = File(..., description=".txt, .docx или .csv"),
    rubric: str = Form("", description="JSON-список критериев; пусто — шаблон по языку работы"),
    language: str = Form("auto", description="auto, kk или ru"),
) -> BatchResponse:
    if len(files) > MAX_BATCH_FILES:
        raise EvaluationError(f"Файлов в пакете не больше {MAX_BATCH_FILES}.")
    if language not in ("auto", "kk", "ru"):
        raise EvaluationError("Язык должен быть «auto», «kk» или «ru».")

    fixed_rubric: Optional[List[Dict[str, Any]]] = None
    if rubric.strip():
        try:
            items = TypeAdapter(List[RubricItem]).validate_json(rubric)
        except ValidationError:
            raise EvaluationError("Некорректный критерий: нужны название и максимальный балл (от 0 до 100).")
        fixed_rubric = normalize_rubric([i.model_dump() for i in items])

    llm = llm_from_request(request)
    works: List[Dict[str, Any]] = []
    skipped: List[SkippedItem] = []

    for f in files:
        name = (f.filename or "файл")[-80:]
        data = await f.read(MAX_FILE_BYTES + 1)
        try:
            for w in parse_upload(name, data):
                if len(works) >= MAX_BATCH_WORKS:
                    skipped.append(SkippedItem(title=w.title, reason=f"Превышен лимит {MAX_BATCH_WORKS} работ в пакете."))
                else:
                    works.append({"title": w.title, "text": w.text,
                                  "language": w.language or (language if language != "auto" else None)})
        except ParseError as exc:
            skipped.append(SkippedItem(title=name, reason=str(exc).capitalize() + "."))

    if not works and skipped:
        return BatchResponse(items=[], skipped=skipped)

    rubric_for = (lambda _t, _l: fixed_rubric) if fixed_rubric else _template_rubric_for
    result = await _evaluate_many(works, rubric_for, llm)
    result.skipped = skipped + result.skipped
    return result


@app.post("/api/evaluate/batch/sample", response_model=BatchResponse, summary="Тестовый пакет из 4 работ")
async def api_evaluate_sample_batch(request: Request, payload: Optional[SampleBatchRequest] = None) -> BatchResponse:
    fixed = None
    if payload and payload.rubric:
        fixed = normalize_rubric([r.model_dump() for r in payload.rubric])
    rubric_for = (lambda _t, _l: fixed) if fixed else _template_rubric_for
    return await _evaluate_many([dict(w) for w in samples.SAMPLE_BATCH], rubric_for, llm_from_request(request))


def _csv_cell(value: Any) -> str:
    """Экранирует ячейку от формульной инъекции в Excel/Sheets."""
    s = str(value)
    return "'" + s if s[:1] in ("=", "+", "-", "@", "\t", "\r") else s


def _num(x: float) -> str:
    return (f"{round(float(x), 2):g}").replace(".", ",")


@app.post("/api/export/csv", summary="Экспорт ведомости в CSV")
async def api_export_csv(payload: ExportRequest) -> Response:
    crit_names: List[str] = []
    for row in payload.rows:
        for c in row.criteria:
            if c.name not in crit_names:
                crit_names.append(c.name)

    header = ["ID работы", "Работа", "Язык", "Слов", "Балл ИИ", "Итоговый балл", "Макс. балл", "%",
              "Уверенность ИИ, %", "Статус", "Утверждено преподавателем", "Ошибок найдено", "Время обработки, мс"]
    for n in crit_names:
        header += [f"{n} — ИИ", f"{n} — итог"]

    buf = io.StringIO()
    writer = csv.writer(buf, delimiter=";", lineterminator="\r\n")
    writer.writerow([_csv_cell(h) for h in header])
    for r in payload.rows:
        by_name = {c.name: c for c in r.criteria}
        line: List[Any] = [
            r.work_id, r.title, "KK" if r.language == "kk" else "RU" if r.language == "ru" else r.language,
            r.word_count, _num(r.ai_total), _num(r.final_total), _num(r.max_total), r.percent,
            r.confidence, r.status, "да" if r.confirmed else "нет", r.errors_count, r.processing_ms,
        ]
        for n in crit_names:
            c = by_name.get(n)
            line += [_num(c.ai), _num(c.final)] if c else ["", ""]
        writer.writerow([_csv_cell(v) for v in line])

    body = ("﻿" + buf.getvalue()).encode("utf-8")  # BOM — чтобы Excel открыл кириллицу
    filename = f"daryn-vedomost-{date.today().isoformat()}.csv"
    return Response(
        content=body,
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@app.get("/api/presets", summary="Пресеты работ и шаблоны рубрик")
async def api_presets() -> dict:
    return {"presets": samples.presets(), "rubric_templates": samples.RUBRIC_TEMPLATES}


@app.get("/api/metrics", summary="Целевые метрики качества (раздел 9 ТЗ)")
async def api_metrics() -> dict:
    return samples.REFERENCE_METRICS


@app.get("/api/health", summary="Проверка работоспособности")
async def api_health() -> dict:
    return {"status": "ok", "service": "daryn-online-essay-evaluator", "version": app.version}


# --------------------------------------------------------------------------- #
# Статика и интерфейс преподавателя
# --------------------------------------------------------------------------- #
app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")


@app.get("/", include_in_schema=False)
async def index() -> FileResponse:
    return FileResponse(STATIC_DIR / "index.html")
