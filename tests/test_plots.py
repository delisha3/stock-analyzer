from src.analyzers.get_price import get_prices
from src.graphs.generate_graph import (
    generate_candlesticks,
    generate_graphs,
)


def test_plots():
    df = get_prices(["285A", "5803", "6976"])
    df = df.sort_values(by=["Date"])
    print(df)
    generate_graphs(df)
