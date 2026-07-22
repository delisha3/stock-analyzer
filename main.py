import time

from yfinance.domain import industry

from src.analyzers.get_price import get_price, get_prices
from src.analyzers.stock_analyzer import analyze_ticker
from src.database.connect import connect_db
from src.database.get_codes import get_codes
from src.database.get_stock_info import filter_df, get_ticker_df
from src.database.insert_to_db import insert_ticker_info
from src.fetcher.fetch_prices import fetch_all_ticker_prices
from src.fetcher.ticker_info import get_ticker_info
from src.graphs.generate_graph import (
    generate_graph,
    generate_graphs,
    generate_movement_comparison,
)
from src.analyzers.similarity_check import find_similar_tickers, get_windowed_ohlc
from src.utils.format_ticker import format_ticker


def fetch_all_ticker_info():
    is_etf = input("ETFのみ収集しますか？: (Y/n)").strip().lower()
    is_etf = True if is_etf == "y" else False

    df = get_ticker_df()
    tickers = filter_df(df, "コード", is_etf=is_etf)

    con = connect_db()
    try:
        for i, ticker in enumerate(tickers):
            print(f"Processing {ticker} ({i + 1}/{len(tickers)})...")
            symbol = f"{ticker}.T"  # Need .T suffix for Japanese stocks
            try:
                ticker_info = get_ticker_info(symbol)
                insert_ticker_info(
                    ticker_info, con=con, is_etf=is_etf
                )  # persist immediately
                print(f"saved {symbol}")
            except Exception as e:
                print(f"skipped {symbol}: {e}")
            time.sleep(1.5)
    finally:
        con.close()


def get_specific_codes(industry: str) -> list:
    con = connect_db()
    df = con.execute("""
        SELECT * FROM info
    """).df()
    df = df.loc[df["industryKey"] == industry]
    df = df["symbol"]

    return df.tolist()


def main():
    choices = int(
        input("Choose the mode\n1. Scraping Mode\n2. Analyzing Mode\n").strip().lower()
    )
    match choices:
        case 1:
            scraping_choices = int(
                input(
                    "1. Get Prices of All Codes\n2. Get All Ticker Info (One time for initializing database)\n"
                )
                .strip()
                .lower()
            )
            match scraping_choices:
                case 1:
                    period = (
                        input(
                            "Put period, valid periods: 1d,5d,1mo,3mo,6mo,1y,2y,5y,10y,ytd,max: "
                        )
                        .strip()
                        .lower()
                    )

                    all_codes = get_codes()
                    fetch_all_ticker_prices(all_codes)
                case 2:
                    ticker = int(
                        input("Input a Ticker Code to Look up: ").strip().lower()
                    )
                    if ticker:
                        get_ticker_info(ticker)
                    fetch_all_ticker_info()
        case 2:
            anayzing_choices = int(
                input(
                    "1. Get Information Tickers\n2. Get Prices Tickers\n3. Get PER Ranking\n4. Find closest changes"
                )
                .strip()
                .lower()
            )
            match anayzing_choices:
                case 1:
                    is_multiple = (
                        input("Process multiple tickers? (Y/n): ").strip().lower()
                    )
                    match is_multiple:
                        case "y":
                            codes = get_specific_codes("semiconductors")
                            print(codes)
                        case "n":
                            analyze_ticker("285A")
                case 2:
                    is_multiple = (
                        input("Process multiple tickers? (Y/n): ").strip().lower()
                    )
                    match is_multiple:
                        case "y":
                            codes = ["285A", "5803", "8316"]
                            df = get_prices(codes)

                            sort_type = int(
                                input(
                                    "1. Date start along with the shortest period of a ticker\n2. Manually put date range to show\n"
                                )
                                .strip()
                                .lower()
                            )
                            generate_graphs(df, sort_type=sort_type)
                        case "n":
                            df = get_price("285A")
                            generate_graph(df)

                case 3:
                    df = get_info_df()
                    "forwardPE"
                    "trailingPE"

                case 4:
                    ticker = input("Ticker?: ")
                    result = find_similar_tickers(ticker)
                    print(result.to_string(index=False))

                    codes = [format_ticker(ticker)] + result["Code"].tolist()
                    ohlc = get_windowed_ohlc(codes)
                    fig = generate_movement_comparison(ohlc)
                    fig.show()


if __name__ == "__main__":
    main()
