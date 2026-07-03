import pandas as pd

pd.set_option('display.max_columns', None)
pd.set_option('display.max_rows', None)
pd.set_option('display.max_colwidth', None)

def get_per_ranking(df):
    df = df.dropna(subset=['forwardPE'])
    df['forwardPE'] = df['forwardPE'].astype(float)
    df = df[['symbol', 'forwardPE', 'trailingPE']].sort_values(by='trailingPE', ascending=False)

    df.to_csv('per_ranking.csv', index=False)