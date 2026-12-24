"""FastAPI app 與路由。"""

from dataclasses import asdict
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from app.advice import DISCLAIMER, build_advice
from app.allocation import allocate
from app.models import AssessRequest, AssessResponse, QuestionnaireOut
from app.overrides import apply_caps, cap_notice
from app.questionnaire import QUESTIONS
from app.scoring import InvalidAnswersError, risk_level, total_score

STATIC_DIR = Path(__file__).resolve().parent.parent / "static"

# 內建的 /docs 與 /redoc 會從 CDN 載入資源，與「完全離線」的要求衝突，因此關閉。
app = FastAPI(title="投資風險屬性評估", docs_url=None, redoc_url=None)
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


@app.exception_handler(InvalidAnswersError)
async def invalid_answers(request: Request, exc: InvalidAnswersError) -> JSONResponse:
    return JSONResponse({"detail": str(exc)}, status_code=422)


@app.exception_handler(RequestValidationError)
async def invalid_request(request: Request, exc: RequestValidationError) -> JSONResponse:
    # 預設 handler 會回傳原始輸入，遇到 NaN 等無法序列化的值會變成 500，所以只回位置與原因。
    problems = [f"{'.'.join(map(str, e['loc']))}: {e['msg']}" for e in exc.errors()]
    detail = "請求格式不正確：" + "；".join(problems)
    return JSONResponse(
        {"detail": detail.encode("utf-8", "backslashreplace").decode()}, status_code=422
    )


@app.get("/", include_in_schema=False)
def index() -> FileResponse:
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/api/questionnaire")
def questionnaire() -> QuestionnaireOut:
    return QuestionnaireOut.model_validate({"questions": [asdict(q) for q in QUESTIONS]})


@app.post("/api/assess")
def assess(request: AssessRequest) -> AssessResponse:
    score = total_score(request.answers)
    score_level = risk_level(score)
    capped = apply_caps(score_level, request.answers)
    allocation = allocate(capped.level.id, request.amount)
    return AssessResponse.model_validate(
        {
            "score": score,
            "score_level": asdict(score_level),
            "risk_level": asdict(capped.level),
            "cap_reasons": [asdict(r) for r in capped.reasons],
            "cap_notice": cap_notice(score, score_level, capped),
            "allocation": [asdict(r) for r in allocation],
            "advice": build_advice(capped.level, score, allocation, request.answers),
            "disclaimer": DISCLAIMER,
        }
    )
