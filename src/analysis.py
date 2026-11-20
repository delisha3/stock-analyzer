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
