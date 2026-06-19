import pandas as pd
import time

from pprint import pprint


from src.analyzers.stock_analyzer import get_ticker_info
from database.insert_to_db import insert_ticker_info
from database.connect import connect_db
from database.get_stock_info import get_from_db


def fetch_all_ticker_info():
    tickers = get_from_db("コード")

    all_info = []
    for ticker in tickers:
        ticker_info = get_ticker_info(f"{ticker}.T") # Need .T suffix for Japanese stocks
        all_info.append(ticker_info)
        time.sleep(1.5)
        pprint(ticker_info)

    return pd.DataFrame(all_info)


def main():
    # analyze_all_tickers()
    fetch_all_ticker_info()
    ticker = "285A.T"
    ticker_info = get_ticker_info(ticker)
    pprint(ticker_info)

    insert_ticker_info(ticker_info)


if __name__ == "__main__":
    main()