import duckdb
import pandas as pd
from pathlib import Path
from database.connect import connect_db
import pyarrow as pa

file_path = Path.cwd() / "database.duckdb"
csv_path = Path.cwd() / 'data_j.xls'


def _export_to_duckdb() -> bool:
    """ For a case where you need to convert an excel sheet to duckdb"""

    try:
        df = pd.read_excel(csv_path)
        con = connect_db()
        con.execute("""
            CREATE TABLE IF NOT EXISTS stocks AS
            SELECT * FROM df WHERE false
        """)

        con.close()

    except Exception as e:
        print(e)
        return False

    return True

def insert_ticker_info(ticker_info, pk: str = "symbol", con=None, is_etf: bool = False):
    """Upsert one ticker's info into the `info` table.

    Tolerant of yfinance returning different field sets per ticker: the table
    is created from the first row (with a PRIMARY KEY), and any new fields seen
    on later tickers are added as columns on the fly. Inserting by explicit
    column name means a row with fewer/more fields than the table no longer
    breaks (missing columns become NULL).
    """
    own_con = con is None
    if own_con:
        con = connect_db()

    table_name = "info_table"
    if is_etf:
        table_name = f"info_etf"

    try:
        info_table = pa.Table.from_pydict({k: [v] for k, v in ticker_info.items()})

        con.register(table_name, info_table)

        # (name, type) for the incoming row. Fall back to VARCHAR for an
        # all-None field, whose Arrow type is NULL and can't be a real column.
        incoming = [
            (name, dtype if dtype != "NULL" else "VARCHAR")
            for name, dtype, *_ in con.execute(f"DESCRIBE SELECT * FROM {table_name}").fetchall()
        ]

        tables = {r[0] for r in con.execute("SHOW TABLES").fetchall()}
        if "info" not in tables:
            col_defs = ", ".join(
                f'"{name}" {dtype}' + (" PRIMARY KEY" if name == pk else "")
                for name, dtype in incoming
            )
            con.execute(f"CREATE TABLE info ({col_defs})")
        else:
            have = {r[0] for r in con.execute("DESCRIBE info").fetchall()}
            for name, dtype in incoming:
                if name not in have:
                    con.execute(f'ALTER TABLE info ADD COLUMN "{name}" {dtype}')

        cols = ", ".join(f'"{name}"' for name, _ in incoming)
        con.execute(f"INSERT OR REPLACE INTO info ({cols}) SELECT * FROM {table_name}")

    except Exception as e:
        print(f"insert failed for {ticker_info.get(pk, '?')}: {e}")
    finally:
        con.unregister(table_name)
        if own_con:
            con.close()

def insert_price_info(df: pd.DataFrame):
    con = connect_db()

    try:
        con.execute("""
            CREATE TABLE IF NOT EXISTS stock_prices (
                Code    VARCHAR,
                Date    TIMESTAMP,
                Open    DOUBLE,
                High    DOUBLE,
                Low     DOUBLE,
                Close   DOUBLE,
                Volume  BIGINT,
                Dividends BIGINT,
                StockSplits BIGINT,
                PRIMARY KEY (Date, Code)
            )
        """)

        con.execute("""
            INSERT INTO stock_prices
            SELECT df.* FROM df
            LEFT JOIN stock_prices sp ON df.Date = sp.Date AND df.Code = sp.Code
            WHERE sp.Date IS NULL
        """)

    except Exception as e:
        print(f"insert failed for {df["Code"].str}: {e}")

