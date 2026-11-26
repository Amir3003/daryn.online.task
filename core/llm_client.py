"""Необязательное подключение внешней LLM (OpenAI-совместимый Chat Completions API).

По умолчанию проверку выполняет встроенный анализатор. Если заказчик ввёл
ключ в «Настройках LLM API», запрос уходит к его провайдеру (OpenAI, Qwen,
KazLLM и др. с OpenAI-совместимым интерфейсом). Ключ приходит в заголовках
запроса, нигде не сохраняется и не логируется.

Защита от SSRF: только https, только публичные IP-адреса, без редиректов.
"""
from __future__ import annotations

import asyncio
import ipaddress
import json
import re
import socket
import urllib.error
import urllib.request
from dataclasses import dataclass
from typing import Any, Dict, List, Optional
from urllib.parse import urlparse

DEFAULT_BASE_URL = "https://api.openai.com/v1"
DEFAULT_MODEL = "gpt-4o-mini"
TIMEOUT_SECONDS = 25
MAX_RESPONSE_BYTES = 1_000_000


class LLMError(Exception):
    """Внешняя модель недоступна или вернула непригодный ответ."""


class LLMSettingsError(ValueError):
    """Некорректные пользовательские настройки (ключ / Base URL / модель)."""


@dataclass(frozen=True)
class LLMSettings:
    api_key: str
    base_url: str
    model: str

    @property
    def label(self) -> str:
        return self.model


def build_settings(api_key: str, base_url: str = "", model: str = "") -> Optional[LLMSettings]:
    key = (api_key or "").strip()
    if not key:
        return None
    if not re.fullmatch(r"[\x21-\x7e]{8,400}", key):
        raise LLMSettingsError("API-ключ должен состоять из 8–400 печатных ASCII-символов.")
    url = (base_url or DEFAULT_BASE_URL).strip().rstrip("/")
    parsed = urlparse(url)
    if parsed.scheme != "https" or not parsed.hostname:
        raise LLMSettingsError("Base URL должен начинаться с https://")
    if parsed.username or parsed.password:
        raise LLMSettingsError("Base URL не должен содержать логин и пароль.")
    if parsed.port not in (None, 443):
        raise LLMSettingsError("Base URL: допустим только стандартный порт 443.")
    mdl = (model or DEFAULT_MODEL).strip()
    if not re.fullmatch(r"[\w.\-:/]{1,80}", mdl):
        raise LLMSettingsError("Некорректное имя модели.")
    return LLMSettings(api_key=key, base_url=url, model=mdl)


def _assert_public_host(host: str) -> None:
    try:
        infos = socket.getaddrinfo(host, 443, proto=socket.IPPROTO_TCP)
    except OSError as exc:
        raise LLMError("не удалось определить адрес сервера LLM") from exc
    for info in infos:
        ip = ipaddress.ip_address(info[4][0])
        if not ip.is_global:
            raise LLMError("Base URL указывает на непубличный адрес")


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args: Any, **kwargs: Any) -> None:  # type: ignore[override]
        return None


def _post_json(url: str, api_key: str, payload: Dict[str, Any]) -> Dict[str, Any]:
    parsed = urlparse(url)
    _assert_public_host(parsed.hostname or "")
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        method="POST",
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
            "Accept": "application/json",
            "User-Agent": "daryn-online/1.0",
        },
    )
    opener = urllib.request.build_opener(_NoRedirect)
    try:
        with opener.open(req, timeout=TIMEOUT_SECONDS) as resp:
            raw = resp.read(MAX_RESPONSE_BYTES)
    except urllib.error.HTTPError as exc:
        raise LLMError(f"провайдер вернул HTTP {exc.code}") from exc
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        raise LLMError("нет соединения с провайдером LLM") from exc
    try:
        return json.loads(raw.decode("utf-8"))
    except (ValueError, UnicodeDecodeError) as exc:
        raise LLMError("провайдер вернул не JSON") from exc


def _build_messages(text: str, language: str, rubric: List[Dict[str, Any]]) -> List[Dict[str, str]]:
    lang_name = "русском" if language == "ru" else "казахском"
    criteria = "\n".join(f"- {c['name']} (максимум {c['max_score']:g})" for c in rubric)
    system = (
        "Ты — строгий и объективный проверяющий школьных эссе. Оцени работу по рубрике и верни ТОЛЬКО JSON "
        'вида {"scores":[{"criterion":str,"score":number,"comment":str}],"confidence":number(0-100),'
        '"strengths":[str,str],"errors":[{"category":str,"exact_quote":str,"explanation":str,"suggestion":str}]}. '
        "Ровно 2 сильные стороны и ровно 3 ошибки. Поле exact_quote ОБЯЗАТЕЛЬНО должно быть дословной "
        "подстрокой эссе без изменений. Баллы не превышают максимум критерия. "
        f"Пиши комментарии и пояснения на {lang_name} языке."
    )
    user = f"Критерии:\n{criteria}\n\nЭссе:\n\"\"\"\n{text}\n\"\"\""
    return [{"role": "system", "content": system}, {"role": "user", "content": user}]


def _extract_json(content: str) -> Dict[str, Any]:
    start, end = content.find("{"), content.rfind("}")
    if start < 0 or end <= start:
        raise LLMError("ответ модели не содержит JSON")
    try:
        data = json.loads(content[start:end + 1])
    except ValueError as exc:
        raise LLMError("ответ модели не удалось разобрать") from exc
    if not isinstance(data, dict):
        raise LLMError("ответ модели имеет неверный формат")
    return data


def normalize(data: Dict[str, Any]) -> Dict[str, Any]:
    """Приводит ответ модели к контракту evaluator; мусорные поля отбрасываются."""
    scores = []
    for s in data.get("scores") or []:
        if isinstance(s, dict) and isinstance(s.get("criterion"), str):
            try:
                value = float(s.get("score"))
            except (TypeError, ValueError):
                continue
            scores.append({"criterion": s["criterion"].strip(), "score": value,
                           "comment": str(s.get("comment", ""))[:400]})
    errors = []
    for e in data.get("errors") or []:
        if isinstance(e, dict) and isinstance(e.get("exact_quote"), str):
            errors.append({k: str(e.get(k, ""))[:600] for k in
                           ("category", "exact_quote", "explanation", "suggestion")})
    strengths = [str(s)[:400] for s in (data.get("strengths") or []) if isinstance(s, str) and s.strip()]
    confidence: Optional[int] = None
    try:
        confidence = int(round(float(data.get("confidence"))))
    except (TypeError, ValueError):
        pass
    return {"scores": scores, "errors": errors, "strengths": strengths, "confidence": confidence}


async def analyze(settings: LLMSettings, text: str, language: str, rubric: List[Dict[str, Any]]) -> Dict[str, Any]:
    url = f"{settings.base_url}/chat/completions"
    payload: Dict[str, Any] = {
        "model": settings.model,
        "messages": _build_messages(text, language, rubric),
        "temperature": 0.2,
        "response_format": {"type": "json_object"},
    }
    try:
        body = await asyncio.to_thread(_post_json, url, settings.api_key, payload)
    except LLMError as exc:
        if "HTTP 400" in str(exc) or "HTTP 422" in str(exc):
            payload.pop("response_format", None)  # не все провайдеры поддерживают JSON mode
            body = await asyncio.to_thread(_post_json, url, settings.api_key, payload)
        else:
            raise
    try:
        content = body["choices"][0]["message"]["content"]
    except (KeyError, IndexError, TypeError) as exc:
        raise LLMError("неожиданная структура ответа провайдера") from exc
    return normalize(_extract_json(str(content)))
