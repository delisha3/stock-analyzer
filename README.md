# stock-analyzer

Collects Tokyo Stock Exchange data from Yahoo Finance into a local DuckDB file (`database.duckdb`) and analyzes it.

## Setup

    python -m venv .venv && source .venv/bin/activate
    pip install -r requirements.txt

## Usage

    python main.py

First run, in Scraping mode:

1. Download `data_j.xls` (the listed-company list) from JPX and import it.
2. Fetch prices. The start date defaults to the latest date already stored.
3. Fetch ticker info (fundamentals such as PER and industry).

Analyzing mode looks up tickers, draws price charts, ranks by forward PER, and finds tickers whose daily returns move alike.

## Layout

- `src/db.py` holds the DuckDB schema, inserts, and queries.
- `src/fetch.py` scrapes prices and ticker info via yfinance.
- `src/analysis.py` has the similarity search and PER ranking.
- `src/graphs.py` has the Plotly charts.
- `src/tickers.py` normalizes codes such as `7203` to `7203.T`.

## Tests

    python -m pytest
