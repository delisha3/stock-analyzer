import pandas as pd
import time

from pprint import pprint


from src.analyzers.stock_analyzer import get_ticker_info
from database.insert_to_db import insert_ticker_info
from database.connect import connect_db
from database.get_stock_info import get_df, filter_df


def fetch_all_ticker_info():
    is_etf = input("ETFのみ収集しますか？: (Y/n)").strip().lower()
    is_etf = True if is_etf == "y" else False

    df = get_df()
    tickers = filter_df(df, "コード", is_etf=is_etf)

    con = connect_db()
    try:
        for i, ticker in enumerate(tickers):
            print(f"Processing {ticker} ({i+1}/{len(tickers)})...")
            symbol = f"{ticker}.T"  # Need .T suffix for Japanese stocks
            try:
                ticker_info = get_ticker_info(symbol)
                insert_ticker_info(ticker_info, con=con, is_etf=is_etf)  # persist immediately
                print(f"saved {symbol}")
            except Exception as e:
                print(f"skipped {symbol}: {e}")
            time.sleep(1.5)
    finally:
        con.close()


def main():
    # analyze_all_tickers()
    fetch_all_ticker_info()


if __name__ == "__main__":
    main()