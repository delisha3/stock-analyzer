import yfinance as yf
import pandas as pd
import time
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
