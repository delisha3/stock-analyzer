import pandas as pd

pd.set_option('display.max_columns', None)
pd.set_option('display.max_rows', None)
pd.set_option('display.max_colwidth', None)

def get_per_ranking(df):
    df = df.dropna(subset=['forwardPE'])
    df['forwardPE'] = df['forwardPE'].astype(float)
    df = df.sort_values(by='forwardPE', ascending=False)
    print(df)
