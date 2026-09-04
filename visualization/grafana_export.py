"""Create CSV summaries that Grafana can read through the Infinity datasource."""

import argparse
import ast
from pathlib import Path

import pandas as pd


def parse_list(value: object) -> list[str]:
    if isinstance(value, list):
        return [str(item).strip() for item in value if str(item).strip()]
    if pd.isna(value):
        return []
    try:
        parsed = ast.literal_eval(str(value))
        if isinstance(parsed, list):
            return [str(item).strip() for item in parsed if str(item).strip()]
    except (SyntaxError, ValueError):
        pass
    return [str(value).strip()] if str(value).strip() else []


def summary(data: pd.DataFrame, column: str, label: str) -> pd.DataFrame:
    values = data[["id", column]].copy()
    values[column] = values[column].apply(parse_list)
    return (
        values.explode(column)
        .dropna(subset=[column])
        .groupby(column, as_index=False)["id"]
        .nunique()
        .rename(columns={column: label, "id": "collections"})
        .sort_values("collections", ascending=False)
    )


def export_summaries(input_path: str, output_dir: str) -> None:
    data = pd.read_parquet(input_path) if input_path.endswith(".parquet") else pd.read_csv(input_path)
    output = Path(output_dir)
    output.mkdir(parents=True, exist_ok=True)
    data[["id", "collection_title", "subjects"]].to_csv(output / "collections.csv", index=False)
    summary(data, "cancer_types", "cancer_type").to_csv(output / "cancer_types.csv", index=False)
    summary(data, "cancer_locations", "location").to_csv(output / "locations.csv", index=False)
    summary(data, "data_types", "modality").to_csv(output / "modalities.csv", index=False)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("input_path")
    parser.add_argument("output_dir", nargs="?", default="data/output/grafana")
    args = parser.parse_args()
    export_summaries(args.input_path, args.output_dir)