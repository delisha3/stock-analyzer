import duckdb
import pandas as pd
from pathlib import Path

def _export_to_duckdb() -> bool:
    """ For a case where you need to convert an excel sheet to duckdb"""

    file_path = Path.cwd() / "database.duckdb"
    csv_path = Path.cwd() / 'data_j.xls'

    try:
        df = pd.read_excel(csv_path)
        con = duckdb.connect(file_path)
        con.execute("""
            CREATE TABLE IF NOT EXISTS stocks AS
            SELECT * FROM df
        """)

        con.close()

    except Exception as e:
        print(e)
        return False

    return True

