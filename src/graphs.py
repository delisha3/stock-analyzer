import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots


def _style(fig: go.Figure, title: str) -> go.Figure:
    fig.update_layout(
        title=title,
        xaxis_title="Date",
        yaxis_title="Price",
        hovermode="x unified",
        template="plotly_white",
    )
    fig.update_xaxes(rangeslider_visible=True)
    fig.update_yaxes(tickformat=",.0f")
    return fig


def price_chart(df: pd.DataFrame, title: str) -> go.Figure:
    """Close price of one ticker with 20- and 75-day moving averages. Expects Date, Close."""
    df = df.sort_values("Date")
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=df["Date"], y=df["Close"], name="Price", mode="lines"))
    for days in (20, 75):
        fig.add_trace(
            go.Scatter(
                x=df["Date"],
                y=df["Close"].rolling(days).mean(),
                name=f"{days}-day SMA",
                mode="lines",
                line=dict(dash="dash"),
            )
        )
    return _style(fig, title)


def compare_chart(df: pd.DataFrame, title: str = "Stock Price") -> go.Figure:
    """Close prices of several tickers, cut to the period they all have data for. Expects Code, Date, Close."""
    common_start = df.groupby("Code")["Date"].min().max()
    df = df[df["Date"] >= common_start]
    fig = go.Figure()
    for code, group in df.groupby("Code"):
        fig.add_trace(go.Scatter(x=group["Date"], y=group["Close"], name=str(code), mode="lines"))
    return _style(fig, title)


def movement_comparison(df: pd.DataFrame, title: str = "Price movement comparison") -> go.Figure:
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
