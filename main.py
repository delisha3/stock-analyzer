import pandas as pd
import time
import yfinance as yf
from pprint import pprint

from src.analyzers.get_price import get_multiple_prices
from src.analyzers.stock_analyzer import analyze_all_tickers, analyze_ticker
from src.analyzers.ticker_info import get_ticker_info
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
            print(f"Processing {ticker} ({i + 1}/{len(tickers)})...")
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

    return df.values.flatten().tolist()


def main():

    choices = input("Choose the mode\n1. Scraping Mode\n2. Analyzing Mode").strip().lower()
    match choices:
        case "1":
            scraping_choices = input(
                "1. Get Prices of All Codes\n2. Get All Ticker Info (One time for initializing database)\n").strip().lower()
            match scraping_choices:
                case 1:
                    period = input("Put period, valid periods: 1d,5d,1mo,3mo,6mo,1y,2y,5y,10y,ytd,max: ").strip().lower()
                    all_codes = get_codes()
                    get_multiple_prices(all_codes, period)
                case 2:
                    ticker = input("Input a Ticker Code to Look up: ").strip().lower()
                    if ticker:
                        get_ticker_info(ticker)
                    fetch_all_ticker_info()
        case "2":
            anayzing_choices = input("1. Get Information of a Ticker\n").strip().lower()
            match anayzing_choices:
                case "1":
                    analyze_ticker("285A")


if __name__ == "__main__":
    main()
