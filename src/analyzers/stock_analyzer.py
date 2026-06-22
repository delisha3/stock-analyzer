from src.database.connect import connect_db
import pandas as pd
import yfinance as yf

pd.set_option('display.max_columns', None)
pd.set_option('display.max_rows', None)
pd.set_option('display.width', 1000)
pd.set_option('display.max_colwidth', None)


def analyze_all_tickers():
    conn = connect_db()
    df = conn.sql("SELECT * FROM stocks").df()

    print(df.head())
    main_categories = df["33業種区分"].unique()
    df["17業種区分"] = pd.Categorical(df["17業種区分"])
    df["33業種区分"] = pd.Categorical(df["33業種区分"])

    grouped = df.groupby('17業種区分', observed=True).size().sort_values(ascending=False)
    print(grouped)
    grouped = df.groupby(['17業種区分', '33業種区分'], observed=True).size()
    print(grouped)
    df_indexed = df.set_index(['17業種区分', '33業種区分', 'コード', '銘柄名'])
    print(df_indexed)
    df_specified = df_indexed.loc[('電機・精密', '電気機器')]
    print(df_specified)

    summary = (
        df.groupby(['17業種区分', '33業種区分'], observed=True)
        .agg(銘柄数=('コード', 'count'))
        .reset_index()
    )

    print(summary)


def get_ticker_info(ticker):
    return clean_ticker_info(yf.Ticker(ticker).info)


def clean_ticker_info(raw: dict) -> dict:
    drop_fields = {
        # Yahoo Finance internal mechanics
        'maxAge', 'sourceInterval', 'exchangeDataDelayedBy', 'priceHint',
        'gmtOffSetMilliseconds', 'firstTradeDateMilliseconds',
        'messageBoardId', 'quoteSourceName', 'customPriceAlertConfidence',
        'triggerable', 'tradeable', 'cryptoTradeable', 'esgPopulated',
        'hasPrePostMarketData', 'marketState', 'region', 'language',

        # Redundant price/volume fields
        'regularMarketPrice', 'regularMarketOpen', 'regularMarketDayHigh',
        'regularMarketDayLow', 'regularMarketVolume', 'regularMarketChange',
        'regularMarketChangePercent', 'regularMarketPreviousClose',
        'regularMarketDayRange', 'fiftyTwoWeekRange',
        'averageVolume', 'averageVolume10days',

        # Timestamps (store separately if needed)
        'earningsTimestamp', 'earningsTimestampStart', 'earningsTimestampEnd',
        'compensationAsOfEpochDate', 'lastFiscalYearEnd', 'nextFiscalYearEnd',
        'mostRecentQuarter',

        # Noise / near-duplicates
        'payoutRatio', 'trailingAnnualDividendRate', 'trailingAnnualDividendYield',
        'nonDilutedMarketCap', 'market',
        'impliedSharesOutstanding', 'corporateActions', 'executiveTeam',
        'companyOfficers', 'address1', 'address2', 'country',
    }

    return {k: v for k, v in raw.items() if k not in drop_fields}
