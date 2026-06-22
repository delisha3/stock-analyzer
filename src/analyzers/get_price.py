import yfinance as yf

def get_price(code):


    df = df.reset_index()

    # put code column to the first column
    df["Code"] = code
    df = df[["Code"] + [col for col in df.columns if col != "Code"]]

    df["Date"] = df["Date"].dt.tz_convert("UTC").dt.tz_localize(None)

    return df

def get_multiple_prices(codes):
    formatted_codes = [f"{code}.T" for code in codes]

    tickers = yf.Tickers(formatted_codes)
    df = tickers.history(period="max")

    df = df.stack(level=1)
    df.index.names = ["Date", "Code"]
    df = df.reset_index()

    df["Date"] = df["Date"].dt.tz_localize(None)

    print(df.head())
    return df
