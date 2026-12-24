"""純函式：風險等級 -> 資產配置區間。無 I/O。

!! 此處為待 Product Owner 確認的假設 !!
README 的風險屬性表只有文字描述，沒有任何配置比例；以下百分比是依描述擬定的
教學示意值，並非來自任何法規、研究或回測。
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class AssetRange:
    asset: str
    min_percent: int
    max_percent: int
    min_amount: int | None = None
    max_amount: int | None = None


CASH = "現金與定存"
BONDS = "投資等級債券"
STOCKS = "股票與股票型基金"

ALLOCATIONS: dict[str, tuple[AssetRange, ...]] = {
    "conservative": (
        AssetRange(CASH, 60, 80), AssetRange(BONDS, 20, 40), AssetRange(STOCKS, 0, 0),
    ),
    "stable": (
        AssetRange(CASH, 30, 50), AssetRange(BONDS, 35, 55), AssetRange(STOCKS, 10, 20),
    ),
    "moderate": (
        AssetRange(CASH, 10, 20), AssetRange(BONDS, 35, 50), AssetRange(STOCKS, 35, 50),
    ),
    "growth": (
        AssetRange(CASH, 5, 10), AssetRange(BONDS, 15, 35), AssetRange(STOCKS, 60, 75),
    ),
    "aggressive": (
        AssetRange(CASH, 5, 10), AssetRange(BONDS, 0, 15), AssetRange(STOCKS, 80, 95),
    ),
}


def allocate(level_id: str, amount: int | None = None) -> tuple[AssetRange, ...]:
    """回傳配置區間；有提供金額（元）時一併換算，捨去不足 1 元的部分。"""
    ranges = ALLOCATIONS[level_id]
    if amount is None:
        return ranges
    return tuple(
        AssetRange(
            r.asset,
            r.min_percent,
            r.max_percent,
            amount * r.min_percent // 100,
            amount * r.max_percent // 100,
        )
        for r in ranges
    )
