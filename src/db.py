"""Small helpers to run the project's .sql files against data/retail.db."""
import re
import sqlite3
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DB_PATH = ROOT / "data" / "retail.db"
SQL_DIR = ROOT / "sql"


def connect() -> sqlite3.Connection:
    return sqlite3.connect(DB_PATH)


def run_script(name: str) -> None:
    """Execute a whole .sql file (CREATE VIEW / TABLE statements)."""
    with connect() as con:
        con.executescript((SQL_DIR / name).read_text())


def named_queries(name: str) -> dict[str, str]:
    """Split a .sql file into queries headed by '-- name: <query_name>' comments."""
    text = (SQL_DIR / name).read_text()
    parts = re.split(r"^--\s*name:\s*(\w+)\s*$", text, flags=re.M)
    return {parts[i]: parts[i + 1].strip() for i in range(1, len(parts), 2)}


def query(sql: str) -> pd.DataFrame:
    with connect() as con:
        return pd.read_sql_query(sql, con)
