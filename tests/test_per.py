from src.database.get_stock_info import get_info_df
from src.analyzers.get_per_ranking import get_per_ranking

def test_per():
    df = get_info_df()
    get_per_ranking(df)