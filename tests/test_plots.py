from src.analyzers.get_price import get_price

def test_plots():
    df = get_price("285A")
    print(df)