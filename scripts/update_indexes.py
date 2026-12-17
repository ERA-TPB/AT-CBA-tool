"""Update the repository's ABS index CSV files.

Run locally or from GitHub Actions.  The ABS workbook links are discovered
from the latest-release pages, then series are extracted by their ABS Series
IDs.  Existing observations are retained and revised values replace old ones.
"""

from __future__ import annotations

import io
import os
import re
import sys
from pathlib import Path
from urllib.parse import urljoin

import pandas as pd
import requests


ROOT = Path(__file__).resolve().parents[1]
INDEX_DIR = ROOT / "index"

HEADERS = {
    "User-Agent": "AT-CBA index updater (GitHub Actions)",
    "Accept": "text/html,application/xhtml+xml,application/octet-stream",
}

INDEXES = {
    "CPI Health.csv": {
        "page": "https://www.abs.gov.au/statistics/economy/price-indexes-and-inflation/consumer-price-index-australia/latest-release",
        "workbook_pattern": r"/6401018\.xlsx$",
        "series_id": "A2331111C",
        "date_style": "quarter",
    },
    "CPI Medical and hospital services.csv": {
        "page": "https://www.abs.gov.au/statistics/economy/price-indexes-and-inflation/consumer-price-index-australia/latest-release",
        "workbook_pattern": r"/6401018\.xlsx$",
        "series_id": "A3604388C",
        "date_style": "quarter",
    },
    "PPI road and bridge.csv": {
        "page": "https://www.abs.gov.au/statistics/economy/price-indexes-and-inflation/producer-price-indexes-australia/latest-release",
        "workbook_pattern": r"/6427017\.xlsx$",
        "series_id": "A2333664R",
        "date_style": "quarter",
    },
    "AWOTE.csv": {
        "page": "https://www.abs.gov.au/statistics/labour/earnings-and-working-conditions/average-weekly-earnings-australia/latest-release",
        "workbook_pattern": r"/6302002\.xlsx$",
        "series_id": "A84998729F",
        "date_style": "semiannual",
    },
}


def get_latest_workbook_url(page_url: str, pattern: str) -> str:
    response = requests.get(page_url, headers=HEADERS, timeout=60)
    response.raise_for_status()

    matches = []
    for href in re.findall(r'href=["\']([^"\']+\.xlsx[^"\']*)', response.text, re.IGNORECASE):
        absolute = urljoin(page_url, href)
        if re.search(pattern, absolute, re.IGNORECASE):
            matches.append(absolute)

    if not matches:
        raise RuntimeError(f"Could not find workbook matching {pattern} on {page_url}")

    # Remove duplicate encodings and prefer the first link listed on the page.
    return list(dict.fromkeys(matches))[0]


def format_date(date: pd.Timestamp, date_style: str) -> str:
    date = pd.Timestamp(date)
    if date_style == "semiannual" and date.month in (5, 11):
        day = 15
    else:
        day = 1
    return f"{day}/{date.month:02d}/{date.year}"


def extract_series(workbook: bytes, series_id: str, date_style: str) -> pd.DataFrame:
    with pd.ExcelFile(io.BytesIO(workbook), engine="openpyxl") as excel:
        sheet_name = next((name for name in excel.sheet_names if name.lower() == "data1"), None)
        if sheet_name is None:
            raise RuntimeError("ABS workbook does not contain a Data1 sheet")
        table = pd.read_excel(excel, sheet_name=sheet_name, header=None)

    series_row = table.apply(
        lambda column: column.astype(str).str.strip().eq(series_id).any()
    )
    series_columns = [column for column, found in series_row.items() if found]
    if not series_columns:
        raise RuntimeError(f"Series ID {series_id} was not found in Data1")

    series_column = series_columns[0]
    id_row = table.loc[table.iloc[:, series_column].astype(str).str.strip().eq(series_id)].index
    if len(id_row) != 1:
        raise RuntimeError(f"Could not uniquely locate Series ID {series_id}")

    start_row = int(id_row[0]) + 1
    rows = table.iloc[start_row:, [0, series_column]].copy()
    rows.columns = ["Date", "Value"]

    rows["Date"] = pd.to_datetime(rows["Date"], errors="coerce")
    rows["Value"] = pd.to_numeric(rows["Value"], errors="coerce")
    rows = rows.dropna(subset=["Date", "Value"])

    if rows.empty:
        raise RuntimeError(f"No observations found for Series ID {series_id}")

    rows = rows.drop_duplicates(subset="Date", keep="last").sort_values("Date")
    rows["Date"] = rows["Date"].map(lambda date: format_date(date, date_style))
    return rows.reset_index(drop=True)


def read_existing_csv(path: Path) -> pd.DataFrame:
    if not path.exists():
        return pd.DataFrame(columns=["Date", "Value"])

    frame = pd.read_csv(path)
    if list(frame.columns) != ["Date", "Value"]:
        raise RuntimeError(f"Unexpected CSV columns in {path}: {list(frame.columns)}")

    frame["Date"] = pd.to_datetime(frame["Date"], format="mixed", dayfirst=True, errors="coerce")
    frame["Value"] = pd.to_numeric(frame["Value"], errors="coerce")
    return frame.dropna(subset=["Date", "Value"])


def merge_and_write(existing_path: Path, downloaded: pd.DataFrame, date_style: str) -> bool:
    existing = read_existing_csv(existing_path)

    downloaded_for_merge = downloaded.copy()
    downloaded_for_merge["Date"] = pd.to_datetime(
        downloaded_for_merge["Date"], format="mixed", dayfirst=True
    )

    combined = pd.concat([existing, downloaded_for_merge], ignore_index=True)
    combined = combined.drop_duplicates(subset="Date", keep="last").sort_values("Date")
    combined["Date"] = combined["Date"].map(lambda date: format_date(date, date_style))

    old_bytes = existing_path.read_bytes() if existing_path.exists() else None
    combined.to_csv(existing_path, index=False)
    new_bytes = existing_path.read_bytes()
    return old_bytes != new_bytes


def update_all() -> dict[str, bool]:
    INDEX_DIR.mkdir(parents=True, exist_ok=True)
    changes = {}

    for filename, config in INDEXES.items():
        workbook_url = get_latest_workbook_url(config["page"], config["workbook_pattern"])
        response = requests.get(workbook_url, headers=HEADERS, timeout=120)
        response.raise_for_status()
        downloaded = extract_series(response.content, config["series_id"], config["date_style"])

        existing_path = INDEX_DIR / filename
        changes[filename] = merge_and_write(
            existing_path, downloaded, config["date_style"]
        )
        print(f"Updated {filename}: {'changed' if changes[filename] else 'unchanged'}")

    all_dates = []
    for filename in INDEXES:
        frame = read_existing_csv(INDEX_DIR / filename)
        if not frame.empty:
            all_dates.append(frame["Date"].max())

    if not all_dates:
        raise RuntimeError("No index observations were available")

    latest = max(all_dates)
    latest_marker = latest.strftime("%Y-%m-%d")
    marker_path = INDEX_DIR / "latest_index_date.txt"
    old_marker = marker_path.read_text().strip() if marker_path.exists() else None
    marker_path.write_text(latest_marker, encoding="utf-8")
    if old_marker != latest_marker:
        changes["latest_index_date.txt"] = True

    print(f"Latest index date: {latest_marker}")
    return changes


if __name__ == "__main__":
    try:
        result = update_all()
        changed = any(result.values())
        print("CHANGES=" + ("1" if changed else "0"))
    except Exception as error:
        print(f"Index update failed: {error}", file=sys.stderr)
        sys.exit(1)
