"""Daryn Online — демо ИИ-проверки эссе (FastAPI).

Локальный запуск:  uvicorn main:app --reload
Vercel:            см. vercel.json (точка входа — main.py, переменная ``app``).
"""
from __future__ import annotations

from pathlib import Path
from typing import List, Literal, Optional

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from core.evaluator import MAX_CRITERIA, MAX_WORDS, EvaluationError, evaluate_essay

BASE_DIR = Path(__file__).resolve().parent
STATIC_DIR = BASE_DIR / "static"

app = FastAPI(
    title="Daryn Online — ИИ-проверка эссе (MVP Demo)",
    description="Демо-версия: оценка эссе по рубрике с обратной связью и точными цитатами.",
    version="0.1.0",
)


# --------------------------------------------------------------------------- #
# Схемы
# --------------------------------------------------------------------------- #
class RubricItem(BaseModel):
    name: str = Field(..., min_length=1, max_length=80, description="Название критерия")
    max_score: float = Field(..., gt=0, le=100, description="Максимальный балл")


DEFAULT_RUBRIC = [
    RubricItem(name="Грамматика", max_score=10),
    RubricItem(name="Аргументация", max_score=10),
    RubricItem(name="Стиль", max_score=10),
]


class EvaluateRequest(BaseModel):
    text: str = Field(..., max_length=20000, description=f"Текст эссе (до {MAX_WORDS} слов)")
    language: Literal["kk", "ru"] = Field("ru", description="kk — казахский, ru — русский")
    rubric: List[RubricItem] = Field(
        default_factory=lambda: list(DEFAULT_RUBRIC),
        max_length=MAX_CRITERIA,
        description=f"Критерии оценивания (до {MAX_CRITERIA})",
    )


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
    text: str
    language: str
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
    model: str


# --------------------------------------------------------------------------- #
# Обработка ошибок (сообщения на русском)
# --------------------------------------------------------------------------- #
@app.exception_handler(EvaluationError)
async def evaluation_error_handler(_: Request, exc: EvaluationError) -> JSONResponse:
    return JSONResponse(status_code=exc.status_code, content={"detail": exc.message})


@app.exception_handler(RequestValidationError)
async def validation_error_handler(_: Request, exc: RequestValidationError) -> JSONResponse:
    err = exc.errors()[0] if exc.errors() else {}
    loc = [str(p) for p in err.get("loc", []) if p != "body"]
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
    else:
        msg = "Некорректный запрос" + (f" (поле «{field}»)." if field else ".")
    return JSONResponse(status_code=422, content={"detail": msg})


# --------------------------------------------------------------------------- #
# API
# --------------------------------------------------------------------------- #
@app.post("/api/evaluate", response_model=EvaluateResponse, summary="Оценить эссе")
async def api_evaluate(payload: EvaluateRequest) -> dict:
    return await evaluate_essay(
        text=payload.text,
        language=payload.language,
        rubric=[r.model_dump() for r in payload.rubric],
    )


@app.get("/api/health", summary="Проверка работоспособности")
async def api_health() -> dict:
    return {"status": "ok", "service": "daryn-online-essay-evaluator", "mode": "mock-llm"}


# --------------------------------------------------------------------------- #
# Статика и интерфейс преподавателя
# --------------------------------------------------------------------------- #
app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")


@app.get("/", include_in_schema=False)
async def index() -> FileResponse:
    return FileResponse(STATIC_DIR / "index.html")
