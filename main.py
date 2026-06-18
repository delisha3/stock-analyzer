import yfinance
from pathlib import Path
import duckdb


from src.analyzers.stock_analyzer import analyze_all_tickers, get_ticker_info


def main():
    # analyze_all_tickers()
    ticker = "285A.T"
    print(get_ticker_info(ticker))


if __name__ == "__main__":
    main()