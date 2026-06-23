from src.database.connect import connect_db
import pandas as pd
import yfinance as yf

pd.set_option('display.max_columns', None)
pd.set_option('display.max_rows', None)
pd.set_option('display.width', 1000)
pd.set_option('display.max_colwidth', None)


def analyze_all_tickers():
    con = connect_db()
    df = con.sql("SELECT * FROM stocks").df()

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

def analyze_ticker(ticker):
    con = connect_db()
    df = con.sql("SELECT * FROM stocks").df()

    result_df = df.loc[df["コード"] == ticker]
    print((result_df.head()))
    