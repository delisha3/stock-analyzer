import pandas as pd

from src.database.connect import connect_db
from src.utils.format_ticker import format_ticker

# All work is pushed into DuckDB: the daily returns and the pairwise correlation
# are computed in SQL over a recent date window, so we never materialize the
# (~1.6 GB) stock_prices table in pandas. Only the final top-N rows come back.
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
    ticker: str,
    top_n: int = 10,
    window_days: int = 90,
    min_overlap: int = 30,
    exclude_etf: bool = True,
    con=None,
) -> pd.DataFrame:
    """Find tickers whose recent daily returns correlate most with `ticker`.

    Similarity is the Pearson correlation of Close-to-Close daily returns over the
    trailing `window_days` (anchored to the latest date in the database). Only dates
    the two tickers share are compared, so differing trading histories are handled
    automatically. Candidates with fewer than `min_overlap` shared days are dropped.

    :param ticker: target ticker code (e.g. "7203"); `.T` suffix is added internally.
    :param top_n: number of most-similar tickers to return.
    :param window_days: size of the trailing window, in calendar days.
    :param min_overlap: minimum shared trading days required to score a candidate.
    :param exclude_etf: when True (default), ETF/ETN tickers (per the `stocks`
        market column `市場・商品区分` = `ETF・ETN`) are excluded from results.
    :param con: optional DuckDB connection (for testing); a new one is opened if None.
    :return: DataFrame with columns Code, correlation, overlap_days, ordered by
        correlation descending. Empty if the target has no data in the window.
    """
    own_con = con is None
    if own_con:
        con = connect_db()

    try:
        formatted = format_ticker(ticker)
        params = [window_days, formatted, formatted, exclude_etf, min_overlap, top_n]
        return con.execute(_SIMILARITY_SQL, params).df()
    finally:
        if own_con:
            con.close()


def get_windowed_ohlc(codes: list, window_days: int = 90, con=None) -> pd.DataFrame:
    """Fetch OHLC rows for `codes` over the trailing `window_days`.

    Only the requested tickers and window are read (no full-table load). `codes`
    are already-formatted `.T` codes (as returned by find_similar_tickers). Returns
    columns Code, Date, Open, High, Low, Close ordered by Code, Date.
    """
    own_con = con is None
    if own_con:
        con = connect_db()

    try:
        return con.execute(
            """
            SELECT Code, Date, Open, High, Low, Close
            FROM stock_prices
            WHERE Date >= (SELECT MAX(Date) FROM stock_prices) - INTERVAL (?) DAY
              AND Code IN (SELECT UNNEST(?))
            ORDER BY Code, Date
            """,
            [window_days, codes],
        ).df()
    finally:
        if own_con:
            con.close()
