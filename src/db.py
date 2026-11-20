"""DuckDB storage.

Tables:
  stocks        JPX listed-company master (data_j.xls). Bare codes in コード, e.g. '7203'.
  info          yfinance Ticker.info, one row per symbol ('7203.T'). Columns grow as new fields appear.
  stock_prices  Daily OHLCV per Code ('7203.T'). Date is the Tokyo trading day at 00:00.
"""

from datetime import datetime
from pathlib import Path

import duckdb
import pandas as pd
import pyarrow as pa

from src.tickers import format_ticker

DB_PATH = Path.cwd() / "database.duckdb"

PRICE_COLUMNS = ["Code", "Date", "Open", "High", "Low", "Close", "Volume", "Dividends", "StockSplits"]


def connect(path: Path | str = DB_PATH) -> duckdb.DuckDBPyConnection:
    con = duckdb.connect(str(path))
    con.execute("""
        CREATE TABLE IF NOT EXISTS stock_prices (
            Code        VARCHAR,
            Date        TIMESTAMP,
            Open        DOUBLE,
            High        DOUBLE,
            Low         DOUBLE,
            Close       DOUBLE,
            Volume      BIGINT,
            Dividends   DOUBLE,
            StockSplits DOUBLE,
            PRIMARY KEY (Date, Code)
        )
    """)
    return con


def import_stock_list(con: duckdb.DuckDBPyConnection, xls_path: Path) -> int:
    """Replace `stocks` with the JPX list from https://www.jpx.co.jp (data_j.xls). Returns row count."""
    df = pd.read_excel(xls_path, dtype={"コード": str})
    con.execute("CREATE OR REPLACE TABLE stocks AS SELECT * FROM df")
    return len(df)


def get_codes(con: duckdb.DuckDBPyConnection, etf: bool | None = None) -> list[str]:
    """Bare codes from `stocks`. etf=True keeps only ETF/ETN, False excludes them, None keeps all."""
    is_etf = "coalesce(\"市場・商品区分\", '') LIKE '%ETF%'"
    where = {None: "", True: f"WHERE {is_etf}", False: f"WHERE NOT {is_etf}"}[etf]
    return [row[0] for row in con.execute(f"SELECT コード FROM stocks {where} ORDER BY コード").fetchall()]


def get_stock(con: duckdb.DuckDBPyConnection, code: str) -> pd.DataFrame:
    bare = format_ticker(code).removesuffix(".T")
    return con.execute("SELECT * FROM stocks WHERE コード = ?", [bare]).df()


def latest_price_date(con: duckdb.DuckDBPyConnection) -> datetime | None:
    return con.execute("SELECT max(Date) FROM stock_prices").fetchone()[0]


def get_prices(
    con: duckdb.DuckDBPyConnection,
    codes: list[str],
    start: str | None = None,
    end: str | None = None,
) -> pd.DataFrame:
    """Price rows for `codes`, optionally limited to [start, end] (YYYY-MM-DD)."""
    return con.execute(
        """
        SELECT * FROM stock_prices
        WHERE Code IN (SELECT UNNEST(?))
          AND (? IS NULL OR Date >= CAST(? AS TIMESTAMP))
          AND (? IS NULL OR Date <= CAST(? AS TIMESTAMP))
        ORDER BY Code, Date
        """,
        [[format_ticker(c) for c in codes], start, start, end, end],
    ).df()


def insert_prices(con: duckdb.DuckDBPyConnection, df: pd.DataFrame) -> None:
    """Insert price rows (PRICE_COLUMNS). Rows already stored for (Date, Code) are kept as-is."""
    prices = df[PRICE_COLUMNS]
    con.execute("INSERT OR IGNORE INTO stock_prices BY NAME SELECT * FROM prices")


def insert_ticker_info(con: duckdb.DuckDBPyConnection, info: dict) -> None:
    """Upsert one ticker's info into `info`, keyed by symbol.

    yfinance returns a different field set per ticker, so the table is created from
    the first row and gains a column whenever a later row brings a new field.
    """
    row = pa.Table.from_pydict({k: [v] for k, v in info.items()})
    con.register("incoming_info", row)
    try:
        # An all-None field has Arrow type NULL, which can't be a column type.
        incoming = [
            (name, "VARCHAR" if dtype == "NULL" else dtype)
            for name, dtype, *_ in con.execute("DESCRIBE SELECT * FROM incoming_info").fetchall()
        ]
        tables = {r[0] for r in con.execute("SHOW TABLES").fetchall()}
        if "info" not in tables:
            col_defs = ", ".join(
                f'"{name}" {dtype}' + (" PRIMARY KEY" if name == "symbol" else "")
                for name, dtype in incoming
            )
            con.execute(f"CREATE TABLE info ({col_defs})")
        else:
            existing = {r[0] for r in con.execute("DESCRIBE info").fetchall()}
            for name, dtype in incoming:
                if name not in existing:
                    con.execute(f'ALTER TABLE info ADD COLUMN "{name}" {dtype}')

        cols = ", ".join(f'"{name}"' for name, _ in incoming)
        con.execute(f"INSERT OR REPLACE INTO info ({cols}) SELECT * FROM incoming_info")
    finally:
        con.unregister("incoming_info")
