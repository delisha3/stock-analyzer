from datetime import date
from pathlib import Path

import duckdb

from src import db
from src.analysis import (
    find_similar_tickers,
    gap_profile,
    gap_rank_correlation,
    gaps,
    get_windowed_ohlc,
    per_ranking,
)
from src.fetch import fetch_all_ticker_info, fetch_all_ticker_prices, get_ticker_info
from src.graphs import compare_chart, gap_profile_chart, gap_split_chart, movement_comparison, price_chart
from src.tickers import format_ticker


def ask(prompt: str) -> str:
    return input(prompt).strip()


def ask_codes() -> list[str]:
    return ask("Ticker code(s), comma separated: ").replace(",", " ").split()


def scrape(con: duckdb.DuckDBPyConnection) -> None:
    choice = ask(
        "1. Import JPX stock list (data_j.xls)\n"
        "2. Fetch prices of all codes\n"
        "3. Fetch ticker info of all codes\n"
        "4. Show ticker info from Yahoo for one code\n"
    )
    match choice:
        case "1":
            path = Path(ask("Path to data_j.xls [data_j.xls]: ") or "data_j.xls")
            print(f"Imported {db.import_stock_list(con, path)} stocks")
        case "2":
            latest = db.latest_price_date(con)
            default = latest.date() if latest else date(2000, 1, 1)
            start = ask(f"Start date YYYY-MM-DD [{default}]: ")
            fetch_all_ticker_prices(con, db.get_codes(con), date.fromisoformat(start) if start else default)
        case "3":
            etf = ask("ETFs only? (y/N): ").lower() == "y"
            fetch_all_ticker_info(con, db.get_codes(con, etf=etf))
        case "4":
            for key, value in get_ticker_info(ask("Ticker code: ")).items():
                print(f"{key}: {value}")


def analyze(con: duckdb.DuckDBPyConnection) -> None:
    choice = ask(
        "1. Look up a ticker\n"
        "2. Price chart\n"
        "3. PER ranking\n"
        "4. Find tickers that move alike\n"
        "5. Gap up / gap down vs the rest of the day\n"
    )
    match choice:
        case "1":
            print(db.get_stock(con, ask("Ticker code: ")).T.to_string())
        case "2":
            codes = ask_codes()
            start = ask("Start date YYYY-MM-DD (blank for all): ") or None
            prices = db.get_prices(con, codes, start=start)
            if prices.empty:
                print("No price data for those codes")
            elif len(codes) == 1:
                price_chart(prices, format_ticker(codes[0])).show()
            else:
                compare_chart(prices).show()
        case "3":
            print(per_ranking(con).to_string(index=False))
        case "4":
            ticker = ask("Ticker code: ")
            similar = find_similar_tickers(con, ticker)
            print(similar.to_string(index=False))
            ohlc = get_windowed_ohlc(con, [ticker] + similar["Code"].tolist())
            movement_comparison(ohlc).show()
        case "5":
            since = ask("Since YYYY-MM-DD [2024-01-01]: ") or "2024-01-01"
            by = {"": None, "1": "liquidity", "2": "year"}.get(ask("Split by: [none] / 1. liquidity / 2. year: "))
            daily = gaps(con, since)
            print(f"{len(daily):,} stock-days, Spearman(gap, open to close) = {gap_rank_correlation(daily):+.3f}")
            if by == "liquidity":
                print("liquidity: 1 = least liquid fifth of stocks that day, 5 = most liquid")
            profile = gap_profile(daily, by=by)
            if by is None:
                print(profile.to_string(index=False, float_format=lambda v: f"{v:.4f}"))
                gap_profile_chart(profile).show()
            else:
                print(gap_rank_correlation(daily, by=by).to_string(float_format=lambda v: f"{v:+.3f}"))
                for col in ["days", "median_intraday", "up_rate", "fill_rate"]:
                    print(f"\n{col}")
                    print(profile.pivot(index=by, columns="gap", values=col).to_string(float_format=lambda v: f"{v:.4f}"))
                gap_split_chart(profile, by).show()

def main() -> None:
    con = db.connect()
    try:
        match ask("Choose the mode\n1. Scraping\n2. Analyzing\n"):
            case "1":
                scrape(con)
            case "2":
                analyze(con)
            case other:
                print(f"Unknown mode: {other!r}")
    finally:
        con.close()


if __name__ == "__main__":
    main()
