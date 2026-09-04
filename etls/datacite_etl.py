import logging
from typing import Any, Optional

import pandas as pd
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

from utils.constants import TCIA_FIELDS, TCIA_PER_PAGE

logger = logging.getLogger(__name__)


def create_http_session() -> requests.Session:
    retry_policy = Retry(
        total=3,
        backoff_factor=1,
        status_forcelist=(429, 500, 502, 503, 504),
        allowed_methods=frozenset({"GET"}),
        respect_retry_after_header=True,
    )
    adapter = HTTPAdapter(max_retries=retry_policy)
    session = requests.Session()
    session.mount("https://", adapter)
    session.mount("http://", adapter)
    return session


def connect_tcia(
    api_url: str,
    page: int = 1,
    per_page: int = TCIA_PER_PAGE,
    session: Optional[requests.Session] = None,
) -> dict[str, Any]:
    params = {"page": page, "per_page": per_page}
    http_session = session or create_http_session()
    response = http_session.get(api_url, params=params, timeout=30)
    response.raise_for_status()
    logger.info("Fetched TCIA page %s", page)
    return response.json()


def extract_all_pages(
    api_url: str,
    session: Optional[requests.Session] = None,
) -> list[dict[str, Any]]:
    all_records: list[dict[str, Any]] = []
    page = 1
    total_pages = 1

    while page <= total_pages:
        data = connect_tcia(api_url, page, TCIA_PER_PAGE, session=session)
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

        logger.info("Processed TCIA page %s/%s with %s records", page, total_pages, len(results))
        page += 1

    return all_records


def transform_data(record_df: pd.DataFrame) -> pd.DataFrame:
    record_df = record_df.copy()
    for col in record_df.columns:
        if record_df[col].dtype == "object":
            record_df[col] = record_df[col].fillna("")
    return record_df.drop_duplicates(subset=["id"]) if "id" in record_df else record_df


def load_data_to_csv(data: pd.DataFrame, path: str) -> None:
    data.to_csv(path, index=False)
