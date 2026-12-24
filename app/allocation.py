"""純函式：風險等級 -> 資產配置區間。無 I/O。

以下百分比是示意值（illustrative），非實務投資建議，沒有法規、研究或回測依據。
README 原表只提供風險等級、分數區間與描述，配置比例是依描述另外擬定的。
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class AssetRange:
    asset: str
    min_percent: int
    max_percent: int
    min_amount: int | None = None
    max_amount: int | None = None


# 資產類別的 id，顯示名稱在 app/texts/ 的 assets。
CASH = "cash"
BONDS = "bonds"
STOCKS = "stocks"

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
