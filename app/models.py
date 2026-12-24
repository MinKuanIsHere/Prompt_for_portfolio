"""API 的 request / response schema。"""

from pydantic import BaseModel, ConfigDict, Field


class OptionOut(BaseModel):
    id: str
    label: str


class QuestionOut(BaseModel):
    id: str
    text: str
    options: list[OptionOut]


class QuestionnaireOut(BaseModel):
    questions: list[QuestionOut]


class AssessRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    answers: dict[str, str] = Field(description="{題目 id: 選項 id}，每題必答")
    amount: int | None = Field(
        default=None,
        strict=True,
        gt=0,
        le=1_000_000_000_000,
        description="選填的投資金額（元），只用來換算配置金額，不影響評分",
    )


class RiskLevelOut(BaseModel):
    id: str
    name: str
    min_score: int
    max_score: int


class AssetRangeOut(BaseModel):
    asset: str
    min_percent: int
    max_percent: int
    min_amount: int | None
    max_amount: int | None


class AssessResponse(BaseModel):
    score: int
    risk_level: RiskLevelOut
    allocation: list[AssetRangeOut]
    advice: str
    disclaimer: str
