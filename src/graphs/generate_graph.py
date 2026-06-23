import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import mplcursors

def generate_graph(df):
    df = df.sort_values(by=["Date"])

    df["SMA_20"] = df["Close"].rolling(20).mean()
    df["SMA_75"] = df["Close"].rolling(75).mean()

    plt.figure(figsize=(12,6))
    plt.gca().yaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f"{x:,.0f}"))
    plt.plot(df["Date"], df["Close"], label="Price")
    plt.plot(df["Date"], df["SMA_20"], label="20-day SMA", linestyle="--")
    plt.plot(df["Date"], df["SMA_75"], label="75-day SMA", linestyle="--")

    mplcursors.cursor(hover=True)
    show_plt("Stock Price", "Date", "Price")

def show_plt(title, xlabel, ylabel):
    plt.title(title)
    plt.xlabel(xlabel)
    plt.ylabel(ylabel)
    plt.legend()
    plt.grid(True)
    plt.xticks(rotation=45)
    plt.tight_layout()
    plt.show()

def make_pulldown(df):
    names = df[""]
    
