"""Analyses over the stored data."""

import duckdb
import pandas as pd

from src.tickers import format_ticker

# Returns and pairwise correlations are computed in DuckDB over a trailing window,
# so the full stock_prices table is never loaded into pandas.
_SIMILARITY_SQL = """
WITH windowed AS (
    SELECT Code, Date, Close
    FROM stock_prices
    WHERE Date >= (SELECT MAX(Date) FROM stock_prices) - INTERVAL (?) DAY
),
returns AS (
    SELECT
        Code,
        Date,
        Close / lag(Close) OVER (PARTITION BY Code ORDER BY Date) - 1 AS ret
    FROM windowed
),
target AS (
    SELECT Date, ret FROM returns WHERE Code = ? AND ret IS NOT NULL
),
etf_codes AS (
    -- stocks.コード is the bare code (e.g. '1622'); Code carries the '.T' suffix.
    SELECT コード || '.T' AS Code FROM stocks WHERE "市場・商品区分" = 'ETF・ETN'
),
others AS (
    SELECT Code, Date, ret FROM returns
    WHERE Code <> ? AND ret IS NOT NULL
      AND (NOT ? OR Code NOT IN (SELECT Code FROM etf_codes))
)
SELECT
    others.Code AS Code,
    corr(others.ret, target.ret) AS correlation,
    count(*) AS overlap_days
FROM others
JOIN target USING (Date)
GROUP BY others.Code
HAVING count(*) >= ?
   AND stddev_samp(others.ret) > 0  -- drop flatlined/untraded tickers (corr would be NaN)
   AND stddev_samp(target.ret) > 0
ORDER BY correlation DESC
LIMIT ?
"""


def find_similar_tickers(
    con: duckdb.DuckDBPyConnection,
    ticker: str,
    top_n: int = 10,
    window_days: int = 90,
    min_overlap: int = 30,
    exclude_etf: bool = True,
) -> pd.DataFrame:
    """Tickers whose daily returns correlate most with `ticker` over the trailing `window_days`.

    Similarity is the Pearson correlation of close-to-close returns on the dates both
    tickers traded, with the window anchored to the latest date in the database.
    Candidates sharing fewer than `min_overlap` days are dropped, and ETF/ETNs (per
    `stocks`) are dropped unless `exclude_etf` is False.

    Returns columns Code, correlation, overlap_days, most similar first.
    """
    code = format_ticker(ticker)
    params = [window_days, code, code, exclude_etf, min_overlap, top_n]
    return con.execute(_SIMILARITY_SQL, params).df()


def get_windowed_ohlc(con: duckdb.DuckDBPyConnection, codes: list[str], window_days: int = 90) -> pd.DataFrame:
    """OHLC rows for `codes` over the trailing `window_days`, ordered by Code, Date."""
    return con.execute(
        """
        SELECT Code, Date, Open, High, Low, Close
        FROM stock_prices
        WHERE Date >= (SELECT MAX(Date) FROM stock_prices) - INTERVAL (?) DAY
          AND Code IN (SELECT UNNEST(?))
        ORDER BY Code, Date
        """,
        [window_days, [format_ticker(c) for c in codes]],
    ).df()


def per_ranking(con: duckdb.DuckDBPyConnection, limit: int = 50) -> pd.DataFrame:
    """Equities with a positive forward PER, cheapest first."""
    return con.execute(
        """
        SELECT symbol, shortName, industry, forwardPE, trailingPE
        FROM info
        WHERE quoteType = 'EQUITY' AND forwardPE > 0
        ORDER BY forwardPE
        LIMIT ?
        """,
        [limit],
    ).df()


_GAPS_SQL = """
WITH p AS (
    SELECT Code, Date, Open, High, Low, Close, Volume,
           lag(Close) OVER w AS prev_close,
           lag(Date) OVER w AS prev_date,
           avg(Close * Volume) OVER (w ROWS BETWEEN 20 PRECEDING AND 1 PRECEDING) AS turnover
    FROM stock_prices
    -- Zero-volume rows are untraded days or Yahoo holiday filler: Open just repeats the last close.
    -- 45 calendar days of lead-in covers the 20 trading days the turnover window needs.
    WHERE Volume > 0 AND Date >= CAST(? AS TIMESTAMP) - INTERVAL 45 DAY
    WINDOW w AS (PARTITION BY Code ORDER BY Date)
)
SELECT Code, Date, year(Date) AS year, prev_close, Open, High, Low, Close, Volume, turnover,
       Open / prev_close - 1 AS gap,
       Close / Open - 1 AS intraday,
       CASE WHEN Open > prev_close THEN Low <= prev_close
            WHEN Open < prev_close THEN High >= prev_close
       END AS filled,
       -- Partitioning on "turnover IS NULL" keeps stocks without history out of the quintiles.
       CASE WHEN turnover IS NOT NULL
            THEN ntile(5) OVER (PARTITION BY Date, turnover IS NULL ORDER BY turnover)
       END AS liquidity
FROM p
WHERE Date >= CAST(? AS TIMESTAMP)
  AND prev_close > 0 AND Open > 0
  -- A longer hole means a halt or missing data, not an overnight gap.
  AND Date - prev_date <= INTERVAL 5 DAY
"""

GAP_EDGES = (-0.05, -0.03, -0.01, 0.01, 0.03, 0.05)


def gaps(con: duckdb.DuckDBPyConnection, since: str) -> pd.DataFrame:
    """One row per traded stock-day since `since` (YYYY-MM-DD).

    gap       Open / previous Close - 1 (GU > 0, GD < 0)
    intraday  Close / Open - 1, the rest of the day after the gap
    filled    price got back to the previous Close during the day (NULL when gap is 0)
    turnover  average Close * Volume (yen) over the 20 prior trading days
    liquidity that day's turnover quintile, 1 = least liquid .. 5 = most (NULL without history)
    """
    return con.execute(_GAPS_SQL, [since, since]).df()


def gap_profile(
    gaps_df: pd.DataFrame, edges: tuple[float, ...] = GAP_EDGES, by: str | None = None
) -> pd.DataFrame:
    """Summarize what happens after the open, per gap-size bucket (and per `by` group if given).

    Returns one row per bucket: days, mean and median intraday return, up_rate
    (share of days closing above the open) and fill_rate.
    """
    bins = [-float("inf"), *edges, float("inf")]
    labels = [_bucket_label(lo, hi) for lo, hi in zip(bins, bins[1:])]
    bucket = pd.cut(gaps_df["gap"], bins=bins, labels=labels, right=False).rename("gap")
    keys = [bucket] if by is None else [gaps_df[by], bucket]
    grouped = gaps_df.assign(up=gaps_df["intraday"] > 0).groupby(keys, observed=False)
    return pd.DataFrame(
        {
            "days": grouped.size(),
            "mean_intraday": grouped["intraday"].mean(),
            "median_intraday": grouped["intraday"].median(),
            "up_rate": grouped["up"].mean(),
            "fill_rate": grouped["filled"].mean(),
        }
    ).reset_index()


def gap_rank_correlation(gaps_df: pd.DataFrame, by: str | None = None) -> float | pd.Series:
    """Spearman correlation of gap vs intraday; robust to the extreme days that swamp Pearson.

    With `by`, returns one correlation per group.
    """
    if by is not None:
        return gaps_df.groupby(by).apply(gap_rank_correlation).rename("spearman")
    return gaps_df["gap"].rank().corr(gaps_df["intraday"].rank())


def _bucket_label(lo: float, hi: float) -> str:
    if lo == -float("inf"):
        return f"< {hi:+.0%}"
    if hi == float("inf"):
        return f">= {lo:+.0%}"
    return f"{lo:+.0%} to {hi:+.0%}"
