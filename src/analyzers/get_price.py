import yfinance as yf

def get_price(code):
    ticker = yf.Ticker(code)
    df = ticker.history(period="max")

    df = df.reset_index()

    # put code column to the first column
    df["Code"] = code
    df = df[["Code"] + [col for col in df.columns if col != "Code"]]

    df["Date"] = df["Date"].dt.tz_convert("UTC").dt.tz_localize(None)

    return df