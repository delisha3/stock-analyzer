import datetime
import time

import pandas as pd
import yfinance as yf

from src.database.get_codes import get_codes
from src.database.get_latest_date import get_latest_date
from src.database.insert_to_db import insert_price_info
from src.utils.format_ticker import format_ticker


def fetch_price(code, period: str) -> pd.DataFrame | None:
    ticker = yf.Ticker(code)
    df = ticker.history(period=period)

    if df.empty:
        return None

    df = df.reset_index()
    df = df.drop(columns=["Capital Gains"], errors="ignore")

    # put code column to the first column
    df["Code"] = code
    df = df[["Code"] + [col for col in df.columns if col != "Code"]]

    df["Date"] = df["Date"].dt.tz_convert("UTC").dt.tz_localize(None)

    return df


def fetch_multiple_prices(codes: list[str], period) -> pd.DataFrame:
    results = []

    for i, code in enumerate(codes):
        try:
            print(f"Getting price for: {code} ({i + 1}/{len(codes)})")
            df = fetch_price(format_ticker(code), period)
            if df is None:
                continue

            print(df.head())
            results.append(df)

            insert_price_info(df)
            # to avoid rate limit
            time.sleep(2)

        except Exception as e:
            print(f"[{code}] failed: {e}")

    return pd.concat(results, ignore_index=True) if results else pd.DataFrame()


def fetch_all_ticker_prices(codes: list[str], batch_size: int = 200):
    """Fetch prices for all `codes`, in batches to bound thread usage.

    `yf.download` spawns one OS thread per ticker in the list, so passing all
    ~4500 tickers at once exhausts the OS thread limit ("can't start new thread").
    Downloading in batches of `batch_size` keeps concurrent threads bounded and
    inserts each batch as it completes, so a failure part-way through keeps the
    batches already fetched.
    """
    tickers = [format_ticker(code) for code in codes]
    l_date = get_latest_date()
    print(l_date)
    d_start = l_date.strftime("%Y-%m-%d")
    d_start = input("Put the start date in %Y-%m-%d format: ")
    d_end = datetime.datetime.today().strftime("%Y-%m-%d")

    for start in range(0, len(tickers), batch_size):
        batch = tickers[start : start + batch_size]
        print(
            f"Fetching batch {start // batch_size + 1}"
            f"/{-(-len(tickers) // batch_size)} ({len(batch)} tickers)..."
        )
        try:
            df = yf.download(
                batch, start=d_start, end=d_end, group_by="ticker", actions=True
            )
            long_df = reshape_to_long(df, batch)
            if not long_df.empty:
                insert_price_info(long_df)
        except Exception as e:
            print(f"batch starting at {start} failed: {e}")

        time.sleep(2)  # ease off Yahoo's rate limit between batches


def reshape_to_long(data: pd.DataFrame, tickers: list[str]) -> pd.DataFrame:
    frames = []
    for code in tickers:
        if code not in data.columns.get_level_values(0):
            continue

        df = data[code].copy()
        df = df.reset_index()
        df["Code"] = code

        df = df.rename(columns={"Stock Splits": "StockSplits"})

        for col in ["Dividends", "StockSplits"]:
            if col not in df.columns:
                df[col] = 0

        df = df[
            [
                "Code",
                "Date",
                "Open",
                "High",
                "Low",
                "Close",
                "Volume",
                "Dividends",
                "StockSplits",
            ]
        ]

        frames.append(df)

    if not frames:
        return pd.DataFrame()

    return pd.concat(frames, ignore_index=True)
