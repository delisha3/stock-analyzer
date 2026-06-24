import pandas as pd
import plotly.graph_objects as go
from src.utils.sort_dataframe import sort_by_latest_date, sort_by_specific_date

def generate_graph(df):
    df = df.sort_values(by=["Date"])

    df["SMA_20"] = df["Close"].rolling(20).mean()
    df["SMA_75"] = df["Close"].rolling(75).mean()

    fig = go.Figure()
    fig.add_trace(go.Scatter(x=df["Date"], y=df["Close"], name="Price", mode="lines"))
    fig.add_trace(go.Scatter(x=df["Date"], y=df["SMA_20"], name="20-day SMA",
                             mode="lines", line=dict(dash="dash")))
    fig.add_trace(go.Scatter(x=df["Date"], y=df["SMA_75"], name="75-day SMA",
                             mode="lines", line=dict(dash="dash")))

    show_fig(fig, "Stock Price", "Date", "Price")

def generate_graphs(df, sort_type=None):
    df = df.sort_values(by=["Date"])

    match sort_type:
        case 1:
            df = sort_by_latest_date(df)
        case 2:
            start_date = int(input("Enter start date: "))
            end_date = int(input("Enter end date: "))
            df = sort_by_specific_date(df, start_date, end_date)

        case _:
            df = sort_by_latest_date(df)

    fig = go.Figure()
    for code, group in df.groupby("Code"):
        group = group.drop_duplicates("Date")  # safety: one row per date
        fig.add_trace(go.Scatter(
            x=group["Date"],
            y=group["Close"],
            name=str(code),
            mode="lines",
            connectgaps=False,  # don't interpolate missing dates
        ))

    show_fig(fig, "Stock Price", "Date", "Price")

def show_fig(fig, title, xlabel, ylabel):
    fig.update_layout(
        title=title,
        xaxis_title=xlabel,
        yaxis_title=ylabel,
        hovermode="x unified",
        template="plotly_white",
    )
    fig.update_xaxes(rangeslider_visible=True)
    fig.update_yaxes(tickformat=",.0f")
    fig.show()

def make_pulldown(df):
    names = df[""]
