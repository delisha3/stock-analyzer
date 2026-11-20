"""Scraping from Yahoo Finance via yfinance."""

import time
from datetime import date, timedelta

import duckdb
import pandas as pd
import yfinance as yf

from src.db import PRICE_COLUMNS, insert_prices, insert_ticker_info
from src.tickers import format_ticker

# Fields in Ticker.info that are Yahoo internals, live-quote duplicates, or noise.
DROPPED_INFO_FIELDS = {
    "maxAge", "sourceInterval", "exchangeDataDelayedBy", "priceHint",
    "gmtOffSetMilliseconds", "firstTradeDateMilliseconds",
    "messageBoardId", "quoteSourceName", "customPriceAlertConfidence",
    "triggerable", "tradeable", "cryptoTradeable", "esgPopulated",
    "hasPrePostMarketData", "marketState", "region", "language",
    "regularMarketPrice", "regularMarketOpen", "regularMarketDayHigh",
    "regularMarketDayLow", "regularMarketVolume", "regularMarketChange",
    "regularMarketChangePercent", "regularMarketPreviousClose",
    "regularMarketDayRange", "fiftyTwoWeekRange",
    "averageVolume", "averageVolume10days",
    "earningsTimestamp", "earningsTimestampStart", "earningsTimestampEnd",
    "compensationAsOfEpochDate", "lastFiscalYearEnd", "nextFiscalYearEnd",
    "mostRecentQuarter",
    "payoutRatio", "trailingAnnualDividendRate", "trailingAnnualDividendYield",
    "nonDilutedMarketCap", "market",
    "impliedSharesOutstanding", "corporateActions", "executiveTeam",
    "companyOfficers", "address1", "address2", "country",
}


def get_ticker_info(code: str) -> dict:
    raw = yf.Ticker(format_ticker(code)).info
    return {k: v for k, v in raw.items() if k not in DROPPED_INFO_FIELDS}


def fetch_all_ticker_info(con: duckdb.DuckDBPyConnection, codes: list[str], delay: float = 1.5) -> None:
    """Fetch and store info for each code, one by one, persisting as it goes."""
    for i, code in enumerate(codes, 1):
        symbol = format_ticker(code)
        try:
            insert_ticker_info(con, get_ticker_info(symbol))
            print(f"[{i}/{len(codes)}] saved {symbol}")
        except Exception as e:  # one bad ticker must not stop a multi-hour run
            print(f"[{i}/{len(codes)}] skipped {symbol}: {e}")
        time.sleep(delay)


def fetch_all_ticker_prices(
    con: duckdb.DuckDBPyConnection,
    codes: list[str],
    start: date,
    end: date | None = None,
    batch_size: int = 200,
) -> None:
    """Download daily prices for `codes` from `start` through `end` (default today) and store them.

    yf.download starts one thread per ticker, so ~4500 tickers at once exhausts the OS
    thread limit. Batches bound that, and each batch is stored as soon as it arrives.
    """
    tickers = [format_ticker(c) for c in codes]
    end_exclusive = (end or date.today()) + timedelta(days=1)
    n_batches = -(-len(tickers) // batch_size)

    for n, i in enumerate(range(0, len(tickers), batch_size), 1):
        batch = tickers[i : i + batch_size]
        print(f"Fetching batch {n}/{n_batches} ({len(batch)} tickers)...")
        try:
            data = yf.download(
                batch, start=start, end=end_exclusive, group_by="ticker", actions=True, progress=False
            )
            insert_prices(con, reshape_to_long(data, batch))
        except Exception as e:  # keep the batches already stored
            print(f"batch {n} failed: {e}")
        time.sleep(2)  # ease off Yahoo's rate limit


def reshape_to_long(data: pd.DataFrame, tickers: list[str]) -> pd.DataFrame:
    """Turn yf.download's (ticker, field) wide frame into one PRICE_COLUMNS row per ticker per day."""
    frames = []
    for code in tickers:
        if code not in data.columns.get_level_values(0):
            continue
        df = data[code].reset_index().rename(columns={"Stock Splits": "StockSplits"})
        # yf.download pads every ticker to the batch's union of dates; drop days it didn't trade.
        df = df.dropna(subset=["Close"])
        if df["Date"].dt.tz is not None:
            df["Date"] = df["Date"].dt.tz_convert("Asia/Tokyo").dt.tz_localize(None)
        df["Code"] = code
        for col in ["Dividends", "StockSplits"]:
            if col not in df.columns:
                df[col] = 0.0
        frames.append(df[PRICE_COLUMNS])

    return pd.concat(frames, ignore_index=True) if frames else pd.DataFrame(columns=PRICE_COLUMNS)
