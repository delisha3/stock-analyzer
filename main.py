import pandas as pd
import time
import yfinance as yf
from pprint import pprint


from src.analyzers.stock_analyzer import get_ticker_info
from src.analyzers.get_price import get_price
from src.database.insert_to_db import insert_ticker_info, insert_price_info
from src.database.connect import connect_db
from src.database.get_stock_info import get_df, filter_df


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

def get_codes() -> list:
    con = connect_db()
    df = con.execute("""
    SELECT コード FROM stocks
    """).df()

    return df.values.tolist()

def main():
    # analyze_all_tickers()
    # fetch_all_ticker_info()
    all_codes = get_codes()
    for i, code in enumerate(all_codes):
        print(f"{i+1} / {len(all_codes)} Getting the prices of: {code}")
        df = get_price(f"{code}.T")

    insert_price_info(df)

if __name__ == "__main__":
    main()