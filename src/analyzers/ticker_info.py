import yfinance as yf

def get_ticker_info(ticker):
    return clean_ticker_info(yf.Ticker(_format_ticker(ticker)).info)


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

def _format_ticker(ticker: str) -> str:
    return f"{ticker}.T"