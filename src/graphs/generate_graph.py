import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import datetime

from dateutil.tz import datetime_exists

from src.utils.sort_dataframe import sort_by_latest_date, sort_by_specific_date


def generate_graph(df, label):
    df = df.sort_values(by=["Date"])

    df["SMA_20"] = df["Close"].rolling(20).mean()
    df["SMA_75"] = df["Close"].rolling(75).mean()

    fig = go.Figure()
    fig.add_trace(go.Scatter(x=df["Date"], y=df["Close"], name="Price", mode="lines"))
    fig.add_trace(
        go.Scatter(
            x=df["Date"],
            y=df["SMA_20"],
            name="20-day SMA",
            mode="lines",
            line=dict(dash="dash"),
        )
    )
    fig.add_trace(
        go.Scatter(
            x=df["Date"],
            y=df["SMA_75"],
            name="75-day SMA",
            mode="lines",
            line=dict(dash="dash"),
        )
    )

    fig.update_layout(
        title=label,
        xaxis_title="Date",
        yaxis_title="Price",
        hovermode="x unified",
        template="plotly_white",
    )
    fig.update_xaxes(rangeslider_visible=True)
    fig.update_yaxes(tickformat=",.0f")

    return fig
    # show_fig(fig, label, "Date", "Price")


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
    build_fig_per_code(df, fig)
    show_fig(fig, "Stock Price", "Date", "Price")


def build_fig_per_code(df, fig):
    for code, group in df.groupby("Code"):
        group = group.drop_duplicates("Date")  # safety: one row per date
        fig.add_trace(
            go.Scatter(
                x=group["Date"],
                y=group["Close"],
                name=str(code),
                mode="lines",
                connectgaps=False,  # don't interpolate missing dates
            )
        )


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


def generate_candlesticks(df):
    df["Date"] = df["Date"].dt.strftime("%y/%m/%d")

    fig = go.Figure(
        data=[
            go.Candlestick(
                x=df["Date"],
                open=df["Open"],
                high=df["High"],
                low=df["Low"],
                close=df["Close"],
            )
        ]
    )
    fig.update_xaxes(type="category", nticks=10)
    fig.update_layout(
        title="ローソク足テスト",
        yaxis_title="株価(JPY)",
        xaxis_rangeslider_visible=False,
    )

    fig.show()

def generate_movement_comparison(df, title="Price movement comparison"):
    """Overlay per-ticker price movement as lines to compare how tickers sync.

    Price level is removed two ways, in stacked subplots:
      * Top: cumulative % return from the window start (each ticker rebased to 0%),
        showing overall drift.
      * Bottom: daily % change vs the prior close, the direct 'moving together today'
        view where synced tickers spike up and down in unison regardless of price.

    A line per ticker, colour-matched across both subplots (one legend entry each).
    Expects columns: Code, Date, Close (e.g. from get_windowed_ohlc).
    """
    fig = make_subplots(
        rows=2,
        cols=1,
        shared_xaxes=True,
        vertical_spacing=0.08,
        subplot_titles=("Cumulative % return", "Daily % change"),
    )

    palette = go.Figure().layout.template.layout.colorway or []

    for i, (code, group) in enumerate(df.groupby("Code")):
        group = group.sort_values("Date").drop_duplicates("Date")
        base = group["Close"].iloc[0]
        if base == 0 or pd.isna(base):
            continue  # can't rebase a ticker with no valid starting price

        cumulative = (group["Close"] / base - 1) * 100
        daily = group["Close"].pct_change() * 100

        color = palette[i % len(palette)] if palette else None
        fig.add_trace(
            go.Scatter(
                x=group["Date"],
                y=cumulative,
                name=str(code),
                mode="lines",
                legendgroup=str(code),
                line=dict(color=color),
            ),
            row=1,
            col=1,
        )
        fig.add_trace(
            go.Scatter(
                x=group["Date"],
                y=daily,
                name=str(code),
                mode="lines",
                legendgroup=str(code),
                showlegend=False,  # one legend entry per ticker, shared across rows
                line=dict(color=color),
            ),
            row=2,
            col=1,
        )

    fig.update_yaxes(title_text="Return since start (%)", row=1, col=1)
    fig.update_yaxes(title_text="Daily change (%)", row=2, col=1)
    fig.update_xaxes(title_text="Date", row=2, col=1)
    fig.update_layout(
        title=title,
        template="plotly_white",
        hovermode="x unified",
    )
    return fig


def show_graphs_one_page(figs):
    divs = []
    for fig in figs:
        divs.append(f"<div>{fig.to_html(full_html=False ,include_plotlyjs='cdn')}<div>")

    html_content = f"""
    <!DOCTYPE html>
    <html>
    <head><title>Multi-Chart Dashboard</title></head>
    <body>
        <div style="display: flex; flex-direction: row;">
            {"\n".join(divs)}
        </div>
    </body>
    </html>
    """

    with open("dashboard.html", "w") as f:
        f.write(html_content)