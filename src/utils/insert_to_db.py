import duckdb
import pandas as pd
from pathlib import Path
from src.utils.connect import connect_db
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
            SELECT * FROM df
        """)

        con.close()

    except Exception as e:
        print(e)
        return False

    return True

def insert_ticker_info(ticker_info):
    table = pa.Table.from_pydict(ticker_info)

    try:
        con = connect_db()
        con.execute("""
            CREATE TABLE IF NOT EXISTS info SELECT * FROM table
            """)

        con.execute("""
            INSERT INTO info SELECT * FROM table
        """)
        con.close()


    except Exception as e:
        print(e)


