import pandas as pd
from src.database.get_stock_info import get_info_df, get_ticker_df
from src.analyzers.get_price import get_price

pd.set_option('display.max_columns', None)
pd.set_option('display.max_rows', None)
pd.set_option('display.max_colwidth', None)

def test_analyze_industries():
    df = get_info_df()

    industries = get_industry_dict(df)

    for key, value in industries.items():
        print(key, value)

    vals = industries.get("Auto & Truck Dealerships")
    # print(vals)
    # price_df = get_price(ticker=None)
    # print(price_df["Code"])


def count_industries() -> pd.DataFrame:
    df = get_info_df()
    group = df.groupby("industry").size().reset_index()

    return group

def get_industry_dict(df: pd.DataFrame) -> dict:
    df['industry'] = df['industry'].dropna()
    industries = df.groupby('industry')['symbol'].apply(list).to_dict()

    return industries