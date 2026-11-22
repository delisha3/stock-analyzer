import math

import pandas as pd
import pytest

from src import db
from src.analysis import gap_profile, gap_rank_correlation, gaps


def _row(date, open_, high, low, close, volume=1000):
    return {"Code": "AAA.T", "Date": pd.Timestamp(date), "Open": open_, "High": high, "Low": low,
            "Close": close, "Volume": volume, "Dividends": 0.0, "StockSplits": 0.0}


@pytest.fixture
def con():
    connection = db.connect(":memory:")
    prices = pd.DataFrame([
        _row("2026-07-01", 99, 101, 98, 100),
        _row("2026-07-02", 103, 105, 101, 104),    # GU +3%, low stays above 100: not filled
        _row("2026-07-03", 101, 105, 100, 102),    # GD from 104, high reaches 104: filled
        _row("2026-07-06", 102, 102, 102, 102, volume=0),  # holiday filler: ignored
        _row("2026-07-07", 102, 103, 101, 101),    # previous traded close is 102: no gap
        _row("2026-07-27", 120, 121, 119, 120),    # 20-day hole: not an overnight gap
    ])
    db.insert_prices(connection, prices)
    yield connection
    connection.close()


def test_gaps_measures_open_against_previous_traded_close(con):
    daily = gaps(con, since="2026-07-02").set_index("Date").sort_index()

    assert list(daily.index) == list(pd.to_datetime(["2026-07-02", "2026-07-03", "2026-07-07"]))
    assert math.isclose(daily.loc["2026-07-02", "gap"], 0.03)
    assert math.isclose(daily.loc["2026-07-02", "intraday"], 104 / 103 - 1)
    assert daily.loc["2026-07-02", "filled"] == False  # noqa: E712
    assert math.isclose(daily.loc["2026-07-03", "gap"], 101 / 104 - 1)
    assert daily.loc["2026-07-03", "filled"] == True  # noqa: E712
    assert daily.loc["2026-07-07", "gap"] == 0
    assert pd.isna(daily.loc["2026-07-07", "filled"])


def test_gap_profile_buckets_and_rates():
    daily = pd.DataFrame({
        "gap":      [-0.06, -0.02, 0.0, 0.02, 0.02, 0.04],
        "intraday": [0.01, 0.02, 0.0, -0.01, -0.03, 0.01],
        "filled":   [False, True, None, True, False, False],
    })

    profile = gap_profile(daily, edges=(-0.01, 0.01, 0.03)).set_index("gap")

    assert list(profile.index) == ["< -1%", "-1% to +1%", "+1% to +3%", ">= +3%"]
    assert list(profile["days"]) == [2, 1, 2, 1]
    assert math.isclose(profile.loc["+1% to +3%", "mean_intraday"], -0.02)
    assert profile.loc["+1% to +3%", "up_rate"] == 0
    assert profile.loc["+1% to +3%", "fill_rate"] == 0.5
    assert profile.loc["< -1%", "fill_rate"] == 0.5


def test_rank_correlation_ignores_outlier_magnitude():
    daily = pd.DataFrame({"gap": [-0.02, -0.01, 0.01, 0.02, 0.5], "intraday": [0.02, 0.01, -0.01, -0.02, -0.9]})

    assert gap_rank_correlation(daily) == pytest.approx(-1.0)


def test_liquidity_ranks_stocks_by_prior_turnover_within_each_day():
    connection = db.connect(":memory:")
    dates = pd.bdate_range("2026-06-01", periods=25)
    rows = [
        {"Code": f"S{v}.T", "Date": d, "Open": 100.0, "High": 100.0, "Low": 100.0, "Close": 100.0,
         # S1 trades least and S5 most, except on the last day, which must not affect its own rank.
         "Volume": 10_000_000 if d == dates[-1] and v == 1 else v * 1000,
         "Dividends": 0.0, "StockSplits": 0.0}
        for v in range(1, 6) for d in dates
    ]
    db.insert_prices(connection, pd.DataFrame(rows))

    daily = gaps(connection, since="2026-06-01")
    connection.close()

    first = daily[daily["Date"] == dates[0]]
    assert first.empty  # no previous close yet, so no gap
    last = daily[daily["Date"] == dates[-1]].set_index("Code")["liquidity"]
    assert last.to_dict() == {f"S{v}.T": v for v in range(1, 6)}
    assert set(daily["year"]) == {2026}


def test_gap_profile_and_correlation_split_by_group():
    daily = pd.DataFrame({
        "year":     [2024, 2024, 2024, 2025, 2025, 2025],
        "gap":      [-0.02, 0.0, 0.02, -0.02, 0.0, 0.02],
        "intraday": [0.01, 0.0, -0.01, -0.01, 0.0, 0.01],
        "filled":   [True, None, False, False, None, True],
    })

    profile = gap_profile(daily, edges=(-0.01, 0.01), by="year")
    correlation = gap_rank_correlation(daily, by="year")

    assert len(profile) == 6
    assert profile.set_index(["year", "gap"]).loc[(2025, ">= +1%"), "fill_rate"] == 1.0
    assert correlation.to_dict() == pytest.approx({2024: -1.0, 2025: 1.0})
