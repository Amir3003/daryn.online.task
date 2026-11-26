"""Разбор загружаемых файлов пакетной проверки: .txt, .docx, .csv.

Любой некорректный файл приводит к ``ParseError`` с понятным сообщением —
пакет при этом не падает целиком (см. main.py).
"""
from __future__ import annotations

import csv
import io
import re
import zipfile
from dataclasses import dataclass
from typing import List, Optional

MAX_FILE_BYTES = 2 * 1024 * 1024
MAX_DOCX_UNCOMPRESSED = 20 * 1024 * 1024
SUPPORTED = (".txt", ".docx", ".csv")

_TEXT_HEADERS = {"text", "essay", "текст", "эссе", "работа", "сочинение", "мәтін", "жұмыс", "шығарма"}
_TITLE_HEADERS = {"name", "student", "title", "id", "фио", "ученик", "имя", "название",
                  "оқушы", "аты", "аты-жөні"}
_LANG_HEADERS = {"language", "lang", "язык", "тіл"}


class ParseError(Exception):
    pass


@dataclass
class Work:
    title: str
    text: str
    language: Optional[str] = None


def _decode(data: bytes) -> str:
    if b"\x00" in data[:4096] and not data.startswith((b"\xff\xfe", b"\xfe\xff")):
        raise ParseError("файл похож на бинарный, а не на текст")
    for enc in ("utf-8-sig", "utf-16", "cp1251"):
        try:
            return data.decode(enc)
        except (UnicodeDecodeError, UnicodeError):
            continue
    raise ParseError("не удалось определить кодировку файла")


def _parse_txt(name: str, data: bytes) -> List[Work]:
    text = _decode(data).strip()
    if not text:
        raise ParseError("файл пуст")
    return [Work(title=name, text=text)]


def _parse_docx(name: str, data: bytes) -> List[Work]:
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as zf:
            if sum(i.file_size for i in zf.infolist()) > MAX_DOCX_UNCOMPRESSED:
                raise ParseError("слишком большой документ")
            if "word/document.xml" not in zf.namelist():
                raise ParseError("файл не является документом Word (.docx)")
    except zipfile.BadZipFile as exc:
        raise ParseError("файл повреждён или не является .docx") from exc
    try:
        from docx import Document  # python-docx
    except ImportError as exc:  # pragma: no cover
        raise ParseError("на сервере не установлен python-docx") from exc
    try:
        doc = Document(io.BytesIO(data))
        text = "\n".join(p.text for p in doc.paragraphs if p.text.strip()).strip()
    except Exception as exc:  # python-docx кидает разные исключения на битых файлах
        raise ParseError("не удалось прочитать .docx (файл повреждён)") from exc
    if not text:
        raise ParseError("в документе нет текста")
    return [Work(title=name, text=text)]


def _parse_csv(name: str, data: bytes) -> List[Work]:
    content = _decode(data)
    if not content.strip():
        raise ParseError("файл пуст")
    first_line = content.splitlines()[0] if content.splitlines() else ""
    delimiter = max((";", ",", "\t"), key=first_line.count)
    try:
        rows = [r for r in csv.reader(io.StringIO(content), delimiter=delimiter) if any(c.strip() for c in r)]
    except csv.Error as exc:
        raise ParseError(f"ошибка разбора CSV: {exc}") from exc
    if not rows:
        raise ParseError("в файле нет строк")

    header = [c.strip().lower() for c in rows[0]]
    text_idx = next((i for i, h in enumerate(header) if h in _TEXT_HEADERS), None)
    works: List[Work] = []
    if text_idx is not None:
        title_idx = next((i for i, h in enumerate(header) if h in _TITLE_HEADERS), None)
        lang_idx = next((i for i, h in enumerate(header) if h in _LANG_HEADERS), None)
        for n, row in enumerate(rows[1:], start=1):
            if text_idx >= len(row) or not row[text_idx].strip():
                continue
            who = row[title_idx].strip() if title_idx is not None and title_idx < len(row) else ""
            lang = row[lang_idx].strip().lower() if lang_idx is not None and lang_idx < len(row) else ""
            works.append(Work(
                title=f"{name} · {who or 'строка ' + str(n)}",
                text=row[text_idx].strip(),
                language=lang if lang in ("kk", "ru") else None,
            ))
    else:  # без заголовка: текст — самая длинная ячейка строки
        for n, row in enumerate(rows, start=1):
            cells = [c.strip() for c in row if c.strip()]
            text = max(cells, key=len)
            who = cells[0] if len(cells) > 1 and cells[0] != text else ""
            works.append(Work(title=f"{name} · {who or 'строка ' + str(n)}", text=text))
    if not works:
        raise ParseError("не найдено ни одной работы (нужна колонка text / текст / мәтін)")
    return works


def parse_upload(filename: str, data: bytes) -> List[Work]:
    safe = re.sub(r"[\r\n\t]+", " ", filename or "файл").strip()[-80:] or "файл"
    ext = "." + safe.rsplit(".", 1)[-1].lower() if "." in safe else ""
    if ext not in SUPPORTED:
        raise ParseError("неподдерживаемый формат (нужен .txt, .docx или .csv)")
    if len(data) > MAX_FILE_BYTES:
        raise ParseError("файл больше 2 МБ")
    if not data:
        raise ParseError("файл пуст")
    if ext == ".txt":
        return _parse_txt(safe, data)
    if ext == ".docx":
        return _parse_docx(safe, data)
    return _parse_csv(safe, data)
