import pytest
from fastapi.testclient import TestClient

from app.advice import DISCLAIMER
from app.main import app
from app.questionnaire import QUESTIONS

client = TestClient(app)
ALL_A = {q.id: "a" for q in QUESTIONS}


def test_index_and_static_files():
    assert "<form" in client.get("/").text
    assert client.get("/static/app.js").status_code == 200
    assert client.get("/static/style.css").status_code == 200


def test_questionnaire():
    response = client.get("/api/questionnaire")
    assert response.status_code == 200
    questions = response.json()["questions"]
    assert [q["id"] for q in questions] == [q.id for q in QUESTIONS]
    assert questions[0]["options"][0] == {"id": "a", "label": "65 歲以上"}


@pytest.mark.parametrize(
    "option, score, name",
    [("a", 7, "保守型"), ("b", 14, "安穩型"), ("c", 21, "穩健型"), ("d", 28, "成長型"), ("e", 35, "積極型")],
)
def test_assess(option, score, name):
    response = client.post("/api/assess", json={"answers": {q.id: option for q in QUESTIONS}})
    assert response.status_code == 200
    body = response.json()
    assert body["score"] == score
    assert body["risk_level"]["name"] == name
    assert len(body["allocation"]) == 3
    assert name in body["advice"]
    assert body["disclaimer"] == DISCLAIMER


def test_assess_uses_the_exact_amount_given():
    body = client.post("/api/assess", json={"answers": ALL_A, "amount": 1_000_000}).json()
    assert body["allocation"][0]["min_amount"] == 600_000
    assert "600,000–800,000 元" in body["advice"]


@pytest.mark.parametrize(
    "payload, message",
    [
        ({"answers": {}}, "尚未作答"),
        ({"answers": ALL_A | {"age": "z"}}, "沒有 'z' 這個選項"),
        ({"answers": ALL_A | {"extra": "a"}}, "未知的題目"),
        ({"answers": ALL_A | {"age": 1}}, "請求格式不正確"),
        ({}, "請求格式不正確"),
        ({"answers": ALL_A, "amount": 0}, "請求格式不正確"),
        ({"answers": ALL_A, "amount": "100"}, "請求格式不正確"),
        ({"answers": ALL_A, "amuont": 100}, "請求格式不正確"),
    ],
)
def test_invalid_input(payload, message):
    response = client.post("/api/assess", json=payload)
    assert response.status_code == 422
    assert message in response.json()["detail"]


@pytest.mark.parametrize(
    "body",
    [
        b"not json",
        b"\xff",
        b'{"answers": {}, "amount": NaN}',
        b'{"answers": {"\\ud800": "a"}}',
        b'{"answers": {"age": "\\ud800"}}',
    ],
)
def test_malformed_body_is_a_client_error(body):
    response = client.post(
        "/api/assess", content=body, headers={"Content-Type": "application/json"}
    )
    assert 400 <= response.status_code < 500
    assert response.json()["detail"]
