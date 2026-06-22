import pandas as pd
from src.database.connect import connect_db


def get_df():
    con = connect_db()
    df = pd.read_sql('SELECT * FROM stocks', con)

    return df


def filter_df(df: pd.DataFrame, column: str, is_etf: bool):
    mask = df["市場・商品区分"].str.contains("ETF", na=False)
    if not is_etf:
        mask = ~mask
    all_tickers = df.loc[mask, column].tolist()

    return all_tickers
