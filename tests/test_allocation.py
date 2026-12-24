import pytest

from app.allocation import ALLOCATIONS, STOCKS, allocate
from app.scoring import RISK_LEVELS

LEVEL_IDS = [level.id for level in RISK_LEVELS]


def test_every_level_has_an_allocation():
    assert list(ALLOCATIONS) == LEVEL_IDS


@pytest.mark.parametrize("level_id", LEVEL_IDS)
def test_every_range_endpoint_can_be_part_of_a_100_percent_portfolio(level_id):
    ranges = allocate(level_id)
    for r in ranges:
        others = [o for o in ranges if o is not r]
        assert 0 <= r.min_percent <= r.max_percent <= 100
        assert r.min_percent + sum(o.max_percent for o in others) >= 100
        assert r.max_percent + sum(o.min_percent for o in others) <= 100


def test_stock_share_rises_with_risk_level():
    stocks = [next(r for r in allocate(i) if r.asset == STOCKS) for i in LEVEL_IDS]
    for lower, higher in zip(stocks, stocks[1:]):
        assert lower.max_percent < higher.min_percent


def test_amounts():
    cash, bonds, stocks = allocate("conservative", 1_000_001)
    assert (cash.min_amount, cash.max_amount) == (600_000, 800_000)
    assert (bonds.min_amount, bonds.max_amount) == (200_000, 400_000)
    assert (stocks.min_amount, stocks.max_amount) == (0, 0)


def test_amounts_are_omitted_when_not_given():
    assert all(r.min_amount is None and r.max_amount is None for r in allocate("growth"))
