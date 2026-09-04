"""Create an interactive HTML dashboard from the cleaned TCIA Parquet dataset."""

import argparse
import ast
from pathlib import Path

import pandas as pd
import plotly.express as px
from plotly.subplots import make_subplots
import plotly.graph_objects as go


DEFAULT_DATASET_URL = (
    "https://healthcare-data50.s3.us-east-1.amazonaws.com/cleaned/"
    "tcia/run_date%3D2026-08-18/run_id%3D002/"
    "part-00000-26f6d683-6c27-4ad7-942a-bbb60625e536-c000.snappy.parquet"
)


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


def read_dataset(source: str) -> pd.DataFrame:
    """Read a local or authenticated/public Parquet source."""
    return pd.read_parquet(source)


def explode_counts(data: pd.DataFrame, column: str, label: str) -> pd.DataFrame:
    values = data[["id", column]].copy()
    values[column] = values[column].apply(parse_list)
    values = values.explode(column).dropna(subset=[column])
    return values[column].value_counts().rename_axis(label).reset_index(name="collections")


def build_dashboard(data: pd.DataFrame, output_path: str) -> None:
    data = data.copy()
    data["subjects"] = pd.to_numeric(data.get("subjects", 0), errors="coerce").fillna(0)

    cancer_types = explode_counts(data, "cancer_types", "cancer_type").head(15)
    modalities = explode_counts(data, "data_types", "modality").head(15)
    locations = explode_counts(data, "cancer_locations", "location").head(15)
    top_subjects = data.nlargest(15, "subjects").sort_values("subjects")

    figure = make_subplots(
        rows=2,
        cols=2,
        subplot_titles=("Collections by cancer type", "Imaging modalities", "Collection locations", "Largest collections by subjects"),
        vertical_spacing=0.16,
    )
    figure.add_trace(go.Bar(x=cancer_types["collections"], y=cancer_types["cancer_type"], orientation="h", marker_color="#d95f59"), row=1, col=1)
    figure.add_trace(go.Bar(x=modalities["collections"], y=modalities["modality"], orientation="h", marker_color="#2a9d8f"), row=1, col=2)
    figure.add_trace(go.Bar(x=locations["collections"], y=locations["location"], orientation="h", marker_color="#e9c46a"), row=2, col=1)
    figure.add_trace(go.Bar(x=top_subjects["subjects"], y=top_subjects["collection_title"], orientation="h", marker_color="#264653"), row=2, col=2)
    figure.update_layout(
        title="TCIA Cancer Imaging Collection Overview",
        template="plotly_white",
        height=950,
        showlegend=False,
        margin=dict(l=40, r=40, t=90, b=40),
    )
    figure.update_xaxes(title_text="Collections", row=1, col=1)
    figure.update_xaxes(title_text="Collections", row=1, col=2)
    figure.update_xaxes(title_text="Collections", row=2, col=1)
    figure.update_xaxes(title_text="Subjects", row=2, col=2)
    figure.write_html(output_path, include_plotlyjs="cdn")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", default=DEFAULT_DATASET_URL, help="Local Parquet path or public/presigned S3 URL")
    parser.add_argument("--output", default="data/output/tcia_dashboard.html")
    args = parser.parse_args()

    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    build_dashboard(read_dataset(args.input), str(output_path))
    print(f"Dashboard written to {output_path}")


if __name__ == "__main__":
    main()