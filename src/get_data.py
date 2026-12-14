"""Download Online Retail II from UCI and load it into a local SQLite database.

Run once from the project root:
    python -m src.get_data
Creates data/raw/online_retail_ii.csv and data/retail.db (table: transactions_raw).
"""
import sqlite3
import urllib.request
import zipfile
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
DB_PATH = ROOT / "data" / "retail.db"
URL = "https://archive.ics.uci.edu/static/public/502/online+retail+ii.zip"


def download() -> Path:
    RAW.mkdir(parents=True, exist_ok=True)
    zip_path = RAW / "online_retail_ii.zip"
    if not zip_path.exists():
        print("Downloading from UCI (~45 MB)...")
        urllib.request.urlretrieve(URL, zip_path)
    with zipfile.ZipFile(zip_path) as z:
        z.extractall(RAW)
    return RAW / "online_retail_II.xlsx"


def to_csv(xlsx: Path) -> Path:
    csv = RAW / "online_retail_ii.csv"
    if not csv.exists():
        print("Converting Excel to CSV (takes about a minute)...")
        sheets = pd.read_excel(xlsx, sheet_name=None, dtype={"Invoice": str, "StockCode": str})
        pd.concat(sheets.values(), ignore_index=True).to_csv(csv, index=False)
    return csv


def load_sqlite(csv: Path) -> None:
    df = pd.read_csv(csv, dtype={"Invoice": str, "StockCode": str}, parse_dates=["InvoiceDate"])
    df = df.rename(columns={"Customer ID": "CustomerID"})
    df["InvoiceDate"] = df["InvoiceDate"].dt.strftime("%Y-%m-%d %H:%M:%S")
    with sqlite3.connect(DB_PATH) as con:
        df.to_sql("transactions_raw", con, if_exists="replace", index=False, chunksize=50_000)
        con.execute("CREATE INDEX IF NOT EXISTS ix_raw_customer ON transactions_raw (CustomerID)")
    print(f"Loaded {len(df):,} rows into {DB_PATH.relative_to(ROOT)}")


if __name__ == "__main__":
    load_sqlite(to_csv(download()))
