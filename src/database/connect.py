import duckdb
from pathlib import Path

def connect_db() -> duckdb.DuckDBPyConnection:
    return duckdb.connect(_find_db())

def _find_db() -> Path:
    return Path.cwd().joinpath("database.duckdb")