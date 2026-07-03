import pandas as pd
from src.database.connect import connect_db
from src.utils.format_ticker import format_ticker

def get_price(ticker: str | None) -> pd.DataFrame:
    """
    Get price data for given ticker or all tickers available in db
    :param ticker: A specific ticker in str or None
    :return: DataFrame from database
    """
    con = connect_db()

    df = con.execute("""SELECT * FROM stock_prices""").df()
    if ticker:
        df = df.loc[df["Code"] == format_ticker(ticker)]

    return df

def get_prices(tickers: list) -> pd.DataFrame:
    con = connect_db()

    formatted_tickers = [format_ticker(ticker) for ticker in tickers]
    df = con.execute("""SELECT * FROM stock_prices""").df()
    df = df.loc[df["Code"].isin(formatted_tickers)]

    return df