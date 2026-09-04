import ast
from pathlib import Path
from typing import Dict, List

import pandas as pd


LIST_COLUMNS = [
    "cancer_types",
    "cancer_locations",
    "data_types",
    "external_resources",
]


def parse_list_value(value: object) -> List[str]:
    """Convert API list values stored as CSV text into clean strings."""
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return []
    if isinstance(value, list):
        values = value
    else:
        text = str(value).strip()
        if not text or text.lower() in {"false", "none", "nan"}:
            return []
        try:
            values = ast.literal_eval(text)
        except (SyntaxError, ValueError):
            values = [text]
    return sorted({str(item).strip() for item in values if str(item).strip()})


def build_silver_table(raw_path: str) -> pd.DataFrame:
    """Create one validated, one-row-per-collection silver table."""
    silver = pd.read_csv(raw_path)
    required_columns = {"id", "slug", "collection_title"}
    missing_columns = required_columns - set(silver.columns)
    if missing_columns:
        raise ValueError(f"Missing required columns: {sorted(missing_columns)}")

    silver = silver.drop_duplicates(subset=["id"]).copy()
    silver["id"] = pd.to_numeric(silver["id"], errors="raise").astype("int64")
    silver["subjects"] = pd.to_numeric(silver["subjects"], errors="coerce").fillna(0).astype("int64")
    silver["version_number"] = pd.to_numeric(
        silver["version_number"], errors="coerce"
    ).fillna(0).astype("int64")
    silver["date_updated"] = pd.to_datetime(silver["date_updated"], errors="coerce").dt.strftime("%Y-%m-%d")

    for column in LIST_COLUMNS:
        if column in silver:
            silver[column] = silver[column].apply(parse_list_value)

    return silver


def build_gold_tables(silver: pd.DataFrame) -> Dict[str, pd.DataFrame]:
    """Build analytics tables from the normalized silver collection table."""
    collection_columns = [
        "id",
        "slug",
        "collection_title",
        "collection_short_title",
        "collection_doi",
        "subjects",
        "version_number",
        "date_updated",
    ]
    collections = silver[[column for column in collection_columns if column in silver]].copy()

    tables: Dict[str, pd.DataFrame] = {"dim_collection": collections}
    for source_column, table_name, value_name in [
        ("cancer_types", "bridge_collection_cancer_type", "cancer_type"),
        ("cancer_locations", "bridge_collection_location", "location"),
        ("data_types", "bridge_collection_modality", "modality"),
        ("external_resources", "bridge_collection_resource", "resource"),
    ]:
        rows = []
        if source_column in silver:
            for collection_id, values in silver[["id", source_column]].itertuples(index=False):
                rows.extend({"collection_id": collection_id, value_name: value} for value in values)
        tables[table_name] = pd.DataFrame(rows, columns=["collection_id", value_name])

    return tables


def write_medallion_outputs(raw_path: str, output_root: str) -> Dict[str, str]:
    """Write silver and gold CSV outputs and return their paths."""
    root = Path(output_root)
    silver_path = root / "silver" / "collections.csv"
    gold_root = root / "gold"
    silver_path.parent.mkdir(parents=True, exist_ok=True)
    gold_root.mkdir(parents=True, exist_ok=True)

    silver = build_silver_table(raw_path)
    silver.to_csv(silver_path, index=False)
    output_paths = {"silver": str(silver_path)}
    for table_name, table in build_gold_tables(silver).items():
        table_path = gold_root / f"{table_name}.csv"
        table.to_csv(table_path, index=False)
        output_paths[table_name] = str(table_path)
    return output_paths