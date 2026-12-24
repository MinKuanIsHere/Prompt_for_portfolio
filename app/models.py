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


class CapReasonOut(BaseModel):
    question_id: str
    question: str
    option_id: str
    answer: str
    max_level: RiskLevelOut = Field(description="這項回答單獨的等級上限")
    decisive: bool = Field(description="這項的上限是否就是最終採用的等級；可能不只一項為 true")


class AssessResponse(BaseModel):
    score: int
    score_level: RiskLevelOut = Field(description="只依總分算出的原始等級")
    risk_level: RiskLevelOut = Field(description="套用否決條件後實際採用的等級")
    cap_reasons: list[CapReasonOut] = Field(description="降級時，所有觸發否決條件的回答；未降級時為空陣列")
    cap_notice: str | None = Field(description="可直接顯示的降級說明，可能含換行；未降級時為 null")
    allocation: list[AssetRangeOut]
    advice: str
    disclaimer: str
