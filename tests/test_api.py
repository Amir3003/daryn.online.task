import io
import json

import pytest
from docx import Document
from fastapi.testclient import TestClient

from core import llm_client, mock_llm, samples
from core.nlp_utils import detect_language_hint, resolve_quote
from main import app

client = TestClient(app)
RUBRIC_RU = samples.RUBRIC_TEMPLATES["ru"]["criteria"]


def evaluate(**kw):
    kw.setdefault("language", "ru")
    kw.setdefault("rubric", RUBRIC_RU)
    return client.post("/api/evaluate", json=kw)


def assert_quotes_real(d):
    assert len(d["errors"]) == 3 and len(d["strengths"]) == 2
    for e in d["errors"]:
        assert e["exact_quote"] in d["text"]
        assert d["text"][e["start"]:e["end"]] == e["exact_quote"]
        assert e["verified"] is True


@pytest.mark.parametrize("pid", [p["id"] for p in samples.presets()])
def test_presets_evaluate(pid):
    p = next(x for x in samples.presets() if x["id"] == pid)
    r = evaluate(text=p["text"], language=p["language"], rubric=samples.RUBRIC_TEMPLATES[p["template"]]["criteria"])
    assert r.status_code == 200, r.text
    d = r.json()
    assert_quotes_real(d)
    assert 0 <= d["total_score"] <= d["max_total"]
    assert d["processing_ms"] >= 0 and d["work_id"].startswith("W-")
    assert d["detected_language"] == p["language"]
    if pid == "ru-short":
        assert d["status"] == "manual_review" and d["needs_review"]
        assert any("коротк" in x.lower() for x in d["review_reasons"])
        assert d["percent"] < 70, "короткий ответ не должен получать высокий балл"
    if pid == "kk-abai":
        assert d["percent"] >= 70


def test_quality_ordering_high_beats_medium():
    hi = samples.presets()[0]
    me = samples.presets()[1]
    a = evaluate(text=hi["text"], language="kk", rubric=samples.RUBRIC_TEMPLATES["kk"]["criteria"]).json()
    b = evaluate(text=me["text"], language="kk", rubric=samples.RUBRIC_TEMPLATES["kk"]["criteria"]).json()
    assert a["percent"] > b["percent"]


@pytest.mark.parametrize("payload,fragment", [
    ({"text": "", "language": "ru"}, "пуст"),
    ({"text": "слово " * 501, "language": "ru"}, "слишком длинный"),
    ({"text": "мало слов", "language": "ru"}, "слишком короткий"),
    ({"text": "слово " * 10, "language": "en"}, "Язык"),
    ({"text": "слово " * 10, "language": "ru", "rubric": [{"name": f"c{i}", "max_score": 5} for i in range(7)]}, "не может быть больше 6"),
    ({"text": "слово " * 10, "language": "ru", "rubric": [{"name": "", "max_score": 5}]}, "критерий"),
    ({"text": "слово " * 10, "language": "ru", "rubric": []}, "хотя бы один"),
])
def test_validation_errors(payload, fragment):
    r = client.post("/api/evaluate", json=payload)
    assert r.status_code == 422
    assert fragment.lower() in r.json()["detail"].lower()


def test_language_mismatch_warning():
    r = evaluate(text=samples.KK_ABAI, language="ru").json()
    assert r["warnings"] and r["needs_review"]
    assert detect_language_hint(samples.KK_ABAI) == "kk"
    assert detect_language_hint(samples.RU_DAUGHTER) == "ru"


def test_fake_quotes_are_replaced(monkeypatch):
    real = mock_llm.generate

    async def fake(text, language, rubric):
        r = await real(text, language, rubric)
        for e in r["errors"]:
            e["exact_quote"] = "Выдуманная цитата которой нет в эссе вообще"
        return r

    monkeypatch.setattr(mock_llm, "generate", fake)
    d = evaluate(text=samples.RU_DAUGHTER).json()
    assert_quotes_real(d)
    assert d["quotes_corrected"] >= 3
    assert resolve_quote(samples.RU_DAUGHTER, "Этой фразы нет") is None


def test_llm_settings_validation():
    h = lambda **k: {f"X-LLM-{a}": b for a, b in k.items()}
    for headers in (h(Key="abcdefgh12345", **{"Base-URL": "http://api.example.com/v1"}),
                    h(Key="abcdefgh12345", **{"Base-URL": "https://user:pw@api.example.com/v1"}),
                    h(Key="short")):
        r = client.post("/api/evaluate", json={"text": samples.RU_DAUGHTER, "language": "ru"}, headers=headers)
        assert r.status_code == 422 and "LLM" in r.json()["detail"]


def test_llm_ssrf_blocked_and_fallback_to_builtin():
    r = client.post("/api/evaluate", json={"text": samples.RU_DAUGHTER, "language": "ru"},
                    headers={"X-LLM-Key": "sk-test-1234567890", "X-LLM-Base-URL": "https://localhost/v1"})
    d = r.json()
    assert r.status_code == 200 and d["engine"] == "builtin"
    assert any("Внешний LLM недоступен" in w for w in d["warnings"])
    assert_quotes_real(d)


def test_llm_overlay_with_verification(monkeypatch):
    async def fake_analyze(settings, text, language, rubric):
        return {
            "scores": [{"criterion": RUBRIC_RU[0]["name"], "score": 7, "comment": "LLM-комментарий"}],
            "strengths": ["Сильная сторона от LLM"],
            "errors": [
                {"category": "Стиль", "exact_quote": "Эта мысль проходит через весь сюжет.", "explanation": "a", "suggestion": "b"},
                {"category": "Стиль", "exact_quote": "Не существует в тексте", "explanation": "c", "suggestion": "d"},
            ],
            "confidence": 93,
        }

    monkeypatch.setattr(llm_client, "analyze", fake_analyze)
    r = client.post("/api/evaluate", json={"text": samples.RU_DAUGHTER, "language": "ru", "rubric": RUBRIC_RU},
                    headers={"X-LLM-Key": "sk-test-1234567890"})
    d = r.json()
    assert d["engine"].startswith("llm:") and d["scores"][0]["score"] == 7
    assert d["strengths"][0] == "Сильная сторона от LLM"
    assert_quotes_real(d)
    assert any(e["explanation"] == "a" for e in d["errors"])
    assert not any(e["explanation"] == "c" for e in d["errors"])


def make_docx(text):
    doc = Document()
    for line in text.split("\n"):
        doc.add_paragraph(line)
    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()


def test_batch_upload_mixed_files():
    csv_data = ("name;text;language\nАлия;" + samples.RU_DAUGHTER + ";ru\nБауыржан;" + samples.KK_ECO + ";kk\n").encode("utf-8")
    files = [
        ("files", ("a.txt", samples.KK_ABAI.encode("utf-8"), "text/plain")),
        ("files", ("b.docx", make_docx(samples.RU_DAUGHTER), "application/octet-stream")),
        ("files", ("c.csv", csv_data, "text/csv")),
        ("files", ("bad.docx", b"this is not a zip", "application/octet-stream")),
        ("files", ("empty.txt", b"", "text/plain")),
        ("files", ("x.pdf", b"%PDF", "application/pdf")),
        ("files", ("bin.txt", b"\x00\x01\x02\x03" * 10, "text/plain")),
    ]
    r = client.post("/api/evaluate/batch", files=files, data={"language": "auto"})
    assert r.status_code == 200, r.text
    d = r.json()
    assert len(d["items"]) == 4
    langs = sorted(i["language"] for i in d["items"])
    assert langs == ["kk", "kk", "ru", "ru"]
    for it in d["items"]:
        assert_quotes_real(it)
    # kk-работы получают шаблон 20 б., ru — 25 б.
    assert {i["max_total"] for i in d["items"]} == {20.0, 25.0}
    titles = {s["title"] for s in d["skipped"]}
    assert {"bad.docx", "empty.txt", "x.pdf", "bin.txt"} <= titles


def test_batch_with_fixed_rubric_and_limits():
    rub = json.dumps([{"name": "Грамотность", "max_score": 10}])
    r = client.post("/api/evaluate/batch", files=[("files", ("a.txt", samples.RU_DAUGHTER.encode(), "text/plain"))],
                    data={"rubric": rub, "language": "ru"})
    assert r.json()["items"][0]["max_total"] == 10
    r = client.post("/api/evaluate/batch", files=[("files", ("a.txt", ("слово " * 600).encode(), "text/plain"))])
    d = r.json()
    assert d["items"] == [] and "длинный" in d["skipped"][0]["reason"]
    r = client.post("/api/evaluate/batch", files=[("files", (f"{i}.txt", b"x", "text/plain")) for i in range(11)])
    assert r.status_code == 422
    assert client.post("/api/evaluate/batch").status_code == 422


def test_sample_batch():
    r = client.post("/api/evaluate/batch/sample")
    assert r.status_code == 200
    d = r.json()
    assert len(d["items"]) == 4 and d["skipped"] == []
    assert sum(1 for i in d["items"] if i["status"] == "manual_review") >= 1
    r = client.post("/api/evaluate/batch/sample", json={"rubric": [{"name": "X", "max_score": 4}]})
    assert {i["max_total"] for i in r.json()["items"]} == {4.0}


def test_export_csv_with_formula_protection():
    row = {"work_id": "W-1", "title": "=HYPERLINK(\"http://x\")", "language": "kk", "word_count": 120,
           "ai_total": 17, "final_total": 18.5, "max_total": 20, "percent": 93, "confidence": 91,
           "status": "Утверждено", "confirmed": True, "processing_ms": 400, "errors_count": 3,
           "criteria": [{"name": "Грамотность", "ai": 4, "final": 5, "max": 5}]}
    r = client.post("/api/export/csv", json={"rows": [row]})
    assert r.status_code == 200
    assert r.headers["content-type"].startswith("text/csv")
    assert "attachment" in r.headers["content-disposition"]
    body = r.content.decode("utf-8-sig")
    assert body.startswith("ID работы;")
    assert "'=HYPERLINK" in body and "18,5" in body and "Грамотность — итог" in body
    assert client.post("/api/export/csv", json={"rows": []}).status_code == 422


def test_misc_endpoints():
    p = client.get("/api/presets").json()
    assert len(p["presets"]) == 4 and set(p["rubric_templates"]) == {"kk", "ru"}
    assert sum(c["max_score"] for c in p["rubric_templates"]["kk"]["criteria"]) == 20
    assert sum(c["max_score"] for c in p["rubric_templates"]["ru"]["criteria"]) == 25
    m = client.get("/api/metrics").json()
    assert [x["id"] for x in m["metrics"]] == ["qwk", "within1", "qwk_gap", "citations", "time_saved"]
    assert client.get("/api/health").json()["status"] == "ok"
    for path in ("/", "/static/js/app.js", "/static/css/style.css"):
        assert client.get(path).status_code == 200
