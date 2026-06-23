from src.analyzers.get_price import get_price
from src.graphs.generate_graph import generate_graph

def test_plots():
    df = get_price("285A")
    df = df.sort_values(by=["Date"])
    print(df)
    generate_graph(df)