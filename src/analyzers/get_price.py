import yfinance as yf
import pandas as pd
from typing import Optional

def get_price(code: str) -> pd.DataFrame | None:
    ticker = yf.Ticker(code)
    df = ticker.history(period="max")

    if df.empty:
        return None

    df = df.reset_index()

    # put code column to the first column
    df["Code"] = code
    df = df[["Code"] + [col for col in df.columns if col != "Code"]]

    df["Date"] = df["Date"].dt.tz_convert("UTC").dt.tz_localize(None)

    return df

def get_multiple_prices(codes: list[str]) -> pd.DataFrame:
    results = []
    for code in codes:
        try:
            df = get_price(f"{code}.T")
            if df is None:
                continue

            results.append(df)

        except Exception as e:
            print(f"[{code} failed: {e}")


    return pd.concat(results, ignore_index=True) if results else pd.DataFrame()
