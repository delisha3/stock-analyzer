import pandas as pd
from database.connect import connect_db

def get_df():
    con = connect_db()
    df = pd.read_sql('SELECT * FROM stocks', con)

    return df

def filter_df(df: pd.DataFrame, column, is_etf: bool):
    if is_etf:
        df[column] = df[df["市場・商品区分"].str.contains("ETF", na=False)]
    else:
        df[column] = df[~df["市場・商品区分"].str.contains("ETF", na=False)]
    all_tickers = df[column].tolist()

    return all_tickers

