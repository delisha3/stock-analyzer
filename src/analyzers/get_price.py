import pandas as pd
from src.database.connect import connect_db
from src.utils.format_ticker import format_ticker

def get_price(ticker: str) -> pd.DataFrame:
    con = connect_db()

    df = con.execute("""SELECT * FROM stock_prices""").df()
    df = df.loc[df["Code"] == format_ticker(ticker)]
    return df

def get_prices(tickers: list) -> pd.DataFrame:
    con = connect_db()

    df = con.execute("""SELECT * FROM stock_prices""").df()