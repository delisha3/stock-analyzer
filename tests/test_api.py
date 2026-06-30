import datetime
import time

import pandas as pd
import yfinance as yf

from src.database.get_codes import get_codes
from src.database.get_latest_date import get_latest_date
from src.database.insert_to_db import insert_price_info
from src.fetcher.fetch_prices import fetch_multiple_prices, fetch_price
from src.utils.format_ticker import format_ticker


def test_fetch_all_tickers():
    codes = get_codes()
    tickers = [format_ticker(code) for code in codes]
    l_date = get_latest_date()
    print(l_date.strftime("%Y-%m-%d"))
    d_start = "2026-06-22"
    d_end = datetime.datetime.today().strftime("%Y-%m-%d")
    df = yf.download(tickers, start=d_start, end=d_end, group_by="ticker", actions=True)

    long_df = reshape_to_long(df, tickers)
    insert_price_info(long_df)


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

    return pd.concat(frames, ignore_index=True)
