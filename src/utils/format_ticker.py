def format_ticker(ticker: str) -> str:
    if ticker.endswith("A"):
        ticker = ticker.upper()

    return f"{ticker}.T"