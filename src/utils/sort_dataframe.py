def sort_by_latest_date(df):
    start_date = df.groupby("Code")["Date"].min().max()
    df = df[df["Date"] >= start_date].copy()

    return df

def sort_by_specific_date(df, start_date, end_date, date_column):
    df = df[(df[date_column] >= start_date) & (df[date_column] <= end_date)]
    return df
