import duckdb
import pandas as pd
from pathlib import Path

file_path = Path.cwd() / "database.duckdb"
csv_path = Path.cwd() / 'data.xls'

def save_to_duckdb():
    df = pd.read_excel(csv_path)
    con = duckdb.connect(file_path)
    result = con.sql("SELECT * from df").df()

    con.close()
