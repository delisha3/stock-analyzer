import pandas as pd
from src.database.connect import connect_db


def get_info_df() -> pd.DataFrame:
    con = connect_db()
    df = con.execute("""SELECT * FROM info""").df()

    return df


def get_ticker_df() -> pd.DataFrame:
    con = connect_db()
    df = con.execute("""SELECT * FROM stocks""").df()

    return df


def filter_df(df: pd.DataFrame, column: str, is_etf: bool) -> list:
    mask = df["市場・商品区分"].str.contains("ETF", na=False)
    if not is_etf:
        mask = ~mask
    all_tickers = df.loc[mask, column].tolist()

    return all_tickers
