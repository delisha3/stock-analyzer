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

def insert_ticker_info(ticker_info, pk: str = "symbol"):
    info_table = pa.Table.from_pydict({k: [v] for k, v in ticker_info.items()})

    try:
        con = connect_db()
        con.register("info_table", info_table)

        # Build an explicit column list from the Arrow schema so we can attach
        # a PRIMARY KEY (CTAS can't declare constraints, and DuckDB can't add a
        # PK via ALTER TABLE afterward).
        columns = con.execute("DESCRIBE SELECT * FROM info_table").fetchall()
        col_defs = ", ".join(
            f'"{name}" {dtype}' + (" PRIMARY KEY" if name == pk else "")
            for name, dtype, *_ in columns
        )
        con.execute(f"CREATE TABLE IF NOT EXISTS info ({col_defs})")

        # Upsert so re-running on the same ticker replaces instead of erroring
        # on a duplicate primary key.
        con.execute("INSERT OR REPLACE INTO info SELECT * FROM info_table")
        con.close()


    except Exception as e:
        print(e)

def drop_table():
    con = duckdb.connect('database.duckdb');
    con.execute('DROP TABLE IF EXISTS info')

