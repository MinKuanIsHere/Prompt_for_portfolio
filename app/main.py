"""FastAPI app 與路由。

/api/* 用查詢參數 lang（en 或 zh-TW）選擇回傳文字的語言，沒有指定或無法辨識時用英文。
"""

from dataclasses import asdict
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from app.advice import build_advice
from app.allocation import allocate
from app.models import AssessRequest, AssessResponse, QuestionnaireOut
from app.overrides import apply_caps, cap_notice
from app.questionnaire import QUESTIONS
from app.scoring import InvalidAnswersError, RiskLevel, risk_level, total_score
from app.texts import DEFAULT_LANG, TEXTS, resolve_lang

ROOT_DIR = Path(__file__).resolve().parent.parent

# 內建的 /docs 與 /redoc 會從 CDN 載入資源，與「完全離線」的要求衝突，因此關閉。
app = FastAPI(title=TEXTS[DEFAULT_LANG]["boot"]["title"], docs_url=None, redoc_url=None)
app.mount("/static", StaticFiles(directory=ROOT_DIR / "static"), name="static")


@app.exception_handler(InvalidAnswersError)
async def invalid_answers(request: Request, exc: InvalidAnswersError) -> JSONResponse:
    return JSONResponse({"detail": str(exc)}, status_code=422)


@app.exception_handler(RequestValidationError)
async def invalid_request(request: Request, exc: RequestValidationError) -> JSONResponse:
    # 預設 handler 會回傳原始輸入，遇到 NaN 等無法序列化的值會變成 500，所以只回位置與原因。
    problems = [f"{'.'.join(map(str, e['loc']))}: {e['msg']}" for e in exc.errors()]
    errors = TEXTS[resolve_lang(request.query_params.get("lang"))]["errors"]
    detail = errors["invalid_request"].format(problems=errors["problem_separator"].join(problems))
    return JSONResponse(
        {"detail": detail.encode("utf-8", "backslashreplace").decode()}, status_code=422
    )


@app.get("/", include_in_schema=False)
def index() -> FileResponse:
    return FileResponse(ROOT_DIR / "index.html")


@app.get("/api/questionnaire")
def questionnaire(lang: str = DEFAULT_LANG) -> QuestionnaireOut:
    texts = TEXTS[resolve_lang(lang)]["questions"]
    questions = [
        {
            "id": q.id,
            "text": texts[q.id]["text"],
            "options": [{"id": o.id, "label": texts[q.id]["options"][o.id]} for o in q.options],
        }
        for q in QUESTIONS
    ]
    return QuestionnaireOut.model_validate({"questions": questions})


@app.post("/api/assess")
def assess(request: AssessRequest, lang: str = DEFAULT_LANG) -> AssessResponse:
    lang = resolve_lang(lang)
    texts = TEXTS[lang]

    def level_out(level: RiskLevel) -> dict:
        return asdict(level) | {"name": texts["risk_levels"][level.id]["name"]}

    score = total_score(request.answers, lang)
    score_level = risk_level(score)
    capped = apply_caps(score_level, request.answers)
    allocation = allocate(capped.level.id, request.amount)
    return AssessResponse.model_validate(
        {
            "score": score,
            "score_level": level_out(score_level),
            "risk_level": level_out(capped.level),
            "cap_reasons": [
                {
                    "question_id": r.question_id,
                    "question": texts["questions"][r.question_id]["text"],
                    "option_id": r.option_id,
                    "answer": texts["questions"][r.question_id]["options"][r.option_id],
                    "max_level": level_out(r.max_level),
                    "decisive": r.decisive,
                }
                for r in capped.reasons
            ],
            "cap_notice": cap_notice(score, score_level, capped, lang),
            "allocation": [asdict(r) | {"asset": texts["assets"][r.asset]} for r in allocation],
            "advice": build_advice(capped.level, score, allocation, request.answers, lang),
            "disclaimer": texts["disclaimer"],
        }
    )
