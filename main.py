import yfinance
from pathlib import Path
import duckdb

from pprint import pprint

from src.analyzers.stock_analyzer import analyze_all_tickers, get_ticker_info
from src.utils.insert_to_db import insert_ticker_info


def main():
    # analyze_all_tickers()
    ticker = "285A.T"
    ticker_info = get_ticker_info(ticker)
    pprint(ticker_info)

    insert_ticker_info(ticker_info)


if __name__ == "__main__":
    main()