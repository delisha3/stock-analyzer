import pandas as pd
import pytest

from src import db
from src.fetch import reshape_to_long
from src.tickers import format_ticker


@pytest.fixture
def con():
    connection = db.connect(":memory:")
    yield connection
    connection.close()


@pytest.mark.parametrize(
    "raw, expected",
    [("7203", "7203.T"), (7203, "7203.T"), ("285a", "285A.T"), (" 7203.T ", "7203.T"), ("130A.T", "130A.T")],
)
def test_format_ticker(raw, expected):
    assert format_ticker(raw) == expected


def _download_frame(dates: pd.DatetimeIndex) -> pd.DataFrame:
    """Shape of yf.download(group_by='ticker', actions=True): (ticker, field) columns, Date index."""
    fields = ["Open", "High", "Low", "Close", "Volume", "Dividends", "Stock Splits"]
    columns = pd.MultiIndex.from_product([["AAA.T", "BBB.T"], fields])
    data = pd.DataFrame(1.0, index=pd.Index(dates, name="Date"), columns=columns)
    data.loc[dates[1], ("BBB.T", slice(None))] = float("nan")  # BBB.T did not trade on day 2
    return data


def test_reshape_to_long_drops_padding_rows():
    data = _download_frame(pd.to_datetime(["2026-07-01", "2026-07-02"]))

    long = reshape_to_long(data, ["AAA.T", "BBB.T", "MISSING.T"])

    assert list(long.columns) == db.PRICE_COLUMNS
    assert long.groupby("Code").size().to_dict() == {"AAA.T": 2, "BBB.T": 1}


def test_reshape_to_long_keeps_tokyo_trading_day():
    dates = pd.to_datetime(["2026-07-01", "2026-07-02"]).tz_localize("Asia/Tokyo")

    long = reshape_to_long(_download_frame(dates), ["AAA.T"])

    assert list(long["Date"]) == list(pd.to_datetime(["2026-07-01", "2026-07-02"]))


def test_insert_prices_is_idempotent(con):
    long = reshape_to_long(_download_frame(pd.to_datetime(["2026-07-01", "2026-07-02"])), ["AAA.T", "BBB.T"])

    db.insert_prices(con, long)
    db.insert_prices(con, long)

    assert con.execute("SELECT count(*) FROM stock_prices").fetchone()[0] == 3
    assert db.latest_price_date(con) == pd.Timestamp("2026-07-02")
    assert len(db.get_prices(con, ["AAA"], start="2026-07-02")) == 1


def test_insert_ticker_info_upserts_and_adds_new_fields(con):
    db.insert_ticker_info(con, {"symbol": "AAA.T", "forwardPE": 10.0, "sector": None})
    db.insert_ticker_info(con, {"symbol": "AAA.T", "forwardPE": 12.0, "industryKey": "steel"})

    rows = con.execute('SELECT symbol, forwardPE, "industryKey" FROM info').fetchall()
    assert rows == [("AAA.T", 12.0, "steel")]


def test_get_codes_filters_etf(con):
    stocks = pd.DataFrame({"コード": ["1301", "1306", "285A"], "市場・商品区分": ["プライム（内国株式）", "ETF・ETN", None]})
    con.execute("CREATE TABLE stocks AS SELECT * FROM stocks")

    assert db.get_codes(con) == ["1301", "1306", "285A"]
    assert db.get_codes(con, etf=True) == ["1306"]
    assert db.get_codes(con, etf=False) == ["1301", "285A"]
