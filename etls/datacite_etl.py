import sys

import pandas as pd
import requests

from utils.constants import TCIA_API_URL, TCIA_PER_PAGE, TCIA_FIELDS


def connect_tcia(api_url, page=1, per_page=50):
    params = {"page": page, "per_page": per_page}
    try:
        response = requests.get(api_url, params=params, timeout=30)
        response.raise_for_status()
        print(f"Connected to TCIA API (page {page})")
        return response.json()
    except Exception as e:
        print(f"Error connecting to TCIA API: {e}")
        sys.exit(1)


def extract_all_pages(api_url):
    all_records = []
    page = 1
    total_pages = 1

    while page <= total_pages:
        data = connect_tcia(api_url, page, TCIA_PER_PAGE)
        total_pages = data.get("total_pages", 1)
        results = data.get("results", [])

        for item in results:
            record = {}
            for field in TCIA_FIELDS:
                value = item.get(field)
                if isinstance(value, list):
                    value = str(value)
                elif isinstance(value, dict):
                    value = str(value)
                record[field] = value
            all_records.append(record)

        print(f"Page {page}/{total_pages} - {len(results)} records")
        page += 1

    return all_records


def transform_data(record_df: pd.DataFrame):
    for col in record_df.columns:
        if record_df[col].dtype == "object":
            record_df[col] = record_df[col].fillna("")
    return record_df


def load_data_to_csv(data: pd.DataFrame, path: str):
    data.to_csv(path, index=False)
