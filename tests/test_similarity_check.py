import math

import duckdb
import pandas as pd
import pytest

from src.analyzers.similarity_check import find_similar_tickers

# format_ticker("TGT") -> "TGT.T", so synthetic Codes carry the ".T" suffix to match
# what find_similar_tickers queries for.
_DATES = pd.bdate_range("2024-01-01", periods=40)


def _prices_for(code: str, returns) -> pd.DataFrame:
    """Build a stock_prices frame for one ticker from a list of daily returns.

    `returns` has one fewer entry than the number of dates; the first day seeds the
    price at 100 (no return), then each return compounds the previous close.
    """
    closes = [100.0]
    for r in returns:
        closes.append(closes[-1] * (1 + r))
    return pd.DataFrame(
        {
            "Code": code,
            "Date": _DATES[: len(closes)],
            "Close": closes,
        }
    )


@pytest.fixture
def con():
    """In-memory DuckDB with a synthetic stock_prices table.

    Base ticker TGT.T has a fixed return series. SAME.T is identical (corr ~ +1),
    INV.T is the exact inverse (corr ~ -1), NOISE.T is an unrelated zig-zag.
    """
    base_returns = [0.01, -0.02, 0.03, -0.01, 0.02, -0.03, 0.015, -0.005] * 4  # 32 days
    base_returns = base_returns[: len(_DATES) - 1]

    inv_returns = [-r for r in base_returns]
    noise_returns = [0.02 if i % 2 == 0 else -0.02 for i in range(len(base_returns))]

    frames = [
        _prices_for("TGT.T", base_returns),
        _prices_for("SAME.T", base_returns),
        _prices_for("INV.T", inv_returns),
        _prices_for("NOISE.T", noise_returns),
        # ETFISH.T is an ETF that moves identically to the target, so if it ever
        # appears in results it would rank at the very top — an easy filter check.
        _prices_for("ETFISH.T", base_returns),
    ]
    prices = pd.concat(frames, ignore_index=True)

    # Minimal `stocks` master: bare コード + market column. Only ETFISH is an ETF.
    stocks = pd.DataFrame(
        {
            "コード": ["TGT", "SAME", "INV", "NOISE", "ETFISH"],
            "市場・商品区分": [
                "プライム（内国株式）",
                "プライム（内国株式）",
                "プライム（内国株式）",
                "プライム（内国株式）",
                "ETF・ETN",
            ],
        }
    )

    connection = duckdb.connect(":memory:")
    connection.register("prices_src", prices)
    connection.execute("CREATE TABLE stock_prices AS SELECT * FROM prices_src")
    connection.unregister("prices_src")
    connection.register("stocks_src", stocks)
    connection.execute("CREATE TABLE stocks AS SELECT * FROM stocks_src")
    connection.unregister("stocks_src")
    yield connection
    connection.close()


def test_identical_ticker_ranks_first(con):
    result = find_similar_tickers("TGT", con=con, min_overlap=10)

    assert list(result["Code"])[0] == "SAME.T"
    assert math.isclose(result.iloc[0]["correlation"], 1.0, abs_tol=1e-9)


def test_inverse_ticker_scores_negative(con):
    result = find_similar_tickers("TGT", con=con, min_overlap=10)

    inv = result.loc[result["Code"] == "INV.T"].iloc[0]
    assert math.isclose(inv["correlation"], -1.0, abs_tol=1e-9)


def test_target_excluded_from_results(con):
    result = find_similar_tickers("TGT", con=con, min_overlap=10)

    assert "TGT.T" not in set(result["Code"])


def test_min_overlap_filters_thin_candidates(con):
    # SHORT.T shares only a handful of dates with the target; a high min_overlap
    # should exclude it, a low one should keep it.
    short = _prices_for("SHORT.T", [0.01, -0.01, 0.01, -0.01, 0.01])  # 6 rows, 5 returns
    con.register("short_src", short)
    con.execute("INSERT INTO stock_prices SELECT * FROM short_src")
    con.unregister("short_src")

    kept = find_similar_tickers("TGT", con=con, min_overlap=3)
    assert "SHORT.T" in set(kept["Code"])

    dropped = find_similar_tickers("TGT", con=con, min_overlap=30)
    assert "SHORT.T" not in set(dropped["Code"])


def test_top_n_limits_rows(con):
    result = find_similar_tickers("TGT", con=con, top_n=2, min_overlap=10)

    assert len(result) == 2


def test_flatlined_ticker_excluded(con):
    # A ticker with a constant price has zero-variance returns; corr() would be NaN
    # and NaN sorts first under ORDER BY ... DESC. It must be filtered out entirely.
    flat = _prices_for("FLAT.T", [0.0] * (len(_DATES) - 1))
    con.register("flat_src", flat)
    con.execute("INSERT INTO stock_prices SELECT * FROM flat_src")
    con.unregister("flat_src")

    result = find_similar_tickers("TGT", con=con, min_overlap=10)

    assert "FLAT.T" not in set(result["Code"])
    assert not result["correlation"].isna().any()


def test_etf_excluded_by_default(con):
    # ETFISH.T is an ETF that moves identically to the target; it must not appear.
    result = find_similar_tickers("TGT", con=con, min_overlap=10)

    assert "ETFISH.T" not in set(result["Code"])


def test_etf_included_when_disabled(con):
    result = find_similar_tickers("TGT", con=con, min_overlap=10, exclude_etf=False)

    assert "ETFISH.T" in set(result["Code"])
