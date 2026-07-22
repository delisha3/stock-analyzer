from src.database.get_codes import get_codes
from src.fetcher.fetch_prices import fetch_all_ticker_prices


def test_fetch_all_tickers():
    # Exercise the batched fetch on a small slice of codes: passing all ~4451
    # tickers to a single yf.download crashes with "can't start new thread"
    # (one OS thread per ticker), which fetch_all_ticker_prices now avoids by
    # batching. A slice keeps the live download small and off Yahoo's rate limit.
    codes = get_codes()[:10]
    fetch_all_ticker_prices(codes, batch_size=5)
