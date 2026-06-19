import pandas as pd
from database.connect import connect_db

def get_from_db(column: str):
    conn = connect_db()
    df = pd.read_sql('SELECT * FROM stocks', conn)
    all_tickers = df[column].tolist()

    return all_tickers