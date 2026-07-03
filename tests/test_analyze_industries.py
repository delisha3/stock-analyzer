import pandas as pd
from src.database.get_stock_info import get_info_df, get_ticker_df
from src.analyzers.get_price import get_price
from src.graphs.generate_graph import generate_graph, show_graphs_one_page, show_fig
from src.utils.sort_dataframe import sort_by_specific_date

pd.set_option('display.max_columns', None)
pd.set_option('display.max_rows', None)
pd.set_option('display.max_colwidth', None)

def test_analyze_industries():
    df = get_info_df()

    industries = get_industry_dict(df)

    for key, value in industries.items():
        print(key, value)

    price_df = get_price(ticker=None)
    price_df = sort_by_specific_date(price_df, start_date="2026-01-01", end_date="2026-07-03", date_column="Date")
    industry_dfs = {}
    figs = []
    for key, values in industries.items():
        matched = price_df[(price_df['Code'].isin(values))]
        avg_by_date = matched.groupby(['Date'])[['Open','High','Low','Close','Volume']].mean().reset_index()
        print(avg_by_date.head())
        industry_dfs[key] = avg_by_date

        fig = generate_graph(avg_by_date, str(key))
        figs.append(fig)

    show_graphs_one_page(figs)


def count_industries() -> pd.DataFrame:
    df = get_info_df()
    group = df.groupby("industry").size().reset_index()

    return group

def get_industry_dict(df: pd.DataFrame) -> dict:
    df['industry'] = df['industry'].dropna()
    industries = df.groupby('industry')['symbol'].apply(list).to_dict()

    return industries