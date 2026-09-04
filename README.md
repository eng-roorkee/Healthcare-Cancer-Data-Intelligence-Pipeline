# Healthcare Cancer Data Intelligence Pipeline

An Airflow pipeline that turns TCIA cancer imaging collection metadata into a clean, reusable dataset and lands each daily run in Amazon S3.

The project demonstrates a practical data engineering workflow: API ingestion, medallion-style processing, dimensional modeling, orchestration, retries, and cloud storage.

![Pipeline overview](docs/pipeline.png)

## Pipeline Flow

```mermaid
flowchart LR
    API[TCIA Collections API] --> RAW[Raw CSV]
    RAW --> SILVER[Silver collections table]
    SILVER --> GOLD[Gold analytical tables]
    RAW --> S3R[(S3 raw/)]
    SILVER --> S3S[(S3 silver/)]
    GOLD --> S3G[(S3 gold/)]
    A[Airflow] --> API
    A --> SILVER
    A --> GOLD
```

## What Happens on Each Run

1. Airflow requests all pages from the TCIA Collections API.
2. The raw response is written as a date-stamped CSV.
3. Silver processing validates required columns, normalizes numeric and date fields, parses list-valued columns, and removes duplicate collections.
4. Gold processing creates a collection dimension and bridge tables for cancer types, locations, modalities, and external resources.
5. Raw, silver, and gold outputs are uploaded to separate S3 prefixes.

## S3 Data Layout

```text
s3://<bucket>/raw/tcia_<run_date>.csv
s3://<bucket>/silver/collections.csv
s3://<bucket>/gold/dim_collection/collections.csv
s3://<bucket>/gold/bridge_collection_cancer_type/collections.csv
s3://<bucket>/gold/bridge_collection_location/collections.csv
s3://<bucket>/gold/bridge_collection_modality/collections.csv
s3://<bucket>/gold/bridge_collection_resource/collections.csv
```

The gold model is intentionally simple and query-friendly:

- `dim_collection`: one row per TCIA collection.
- `bridge_collection_cancer_type`: one row per collection and cancer type.
- `bridge_collection_location`: one row per collection and body location.
- `bridge_collection_modality`: one row per collection and data modality.
- `bridge_collection_resource`: one row per collection and external resource.

This is the local Python implementation of the medallion logic. The same transformations can later be migrated to AWS Glue, Spark, or Athena CTAS jobs while preserving the contracts and S3 layout.

## Components

| Component | Responsibility |
| --- | --- |
| Apache Airflow | Schedules and orchestrates the pipeline |
| TCIA REST API | Supplies paginated collection metadata |
| Pandas | Performs local silver and gold transformations |
| Amazon S3 | Stores raw, silver, and gold datasets |
| PostgreSQL and Redis | Support Airflow metadata and Celery execution |

## Run Locally

### Prerequisites

- Docker and Docker Compose
- An AWS account with permission to create and write to the target bucket

### Configure AWS

Keep credentials outside the repository:

```bash
export AWS_ACCESS_KEY_ID="your-access-key-id"
export AWS_SECRET_ACCESS_KEY="your-secret-access-key"
export AWS_REGION="us-east-1"
export AWS_BUCKET_NAME="your-bucket-name"
```

For shared environments, prefer an IAM role, Airflow connection, or AWS Secrets Manager over long-lived access keys.

### Start Airflow

```bash
docker compose build
docker compose up airflow-init
docker compose up -d
```

Open [http://localhost:8080](http://localhost:8080), enable `etl_tcia_pipeline`, and trigger it manually. The local compose setup creates `admin` / `admin`; change those credentials outside local development.

### Validate the transformation locally

```bash
python -m py_compile dags/datacite_dag.py etls/*.py pipelines/*.py utils/*.py
python -c "from etls.medallion_etl import write_medallion_outputs; print(write_medallion_outputs('data/output/tcia_20260818.csv', '/tmp/tcia_medallion'))"
```

## Data Quality and Reliability

- API calls use timeouts and retry transient HTTP failures such as `429`, `500`, `502`, `503`, and `504`.
- Exceptions propagate to Airflow so task retries and alerts work correctly.
- Airflow retries failed extraction tasks three times with a five-minute delay.
- Output names use the Airflow logical run date, making reruns deterministic.
- Duplicate collections are removed by `id`.
- AWS settings are loaded from environment variables.
- The pipeline handles de-identified collection metadata only; it does not download medical images or process patient PHI.

## Repository Layout

```text
.
├── dags/                 
├── etls/                  
├── pipelines/             
├── utils/                 
├── data/output/          
├── docs/                 
├── Dockerfile             
├── docker-compose.yml   
└── requirements.txt       
```

## Dataset Coverage

The source dataset includes collection identity, title and description, cancer types, body locations, data modalities, species, subject counts, version numbers, update dates, and external resources.

## Grafana Visualization

Grafana is included in the Docker Compose stack and opens at [http://localhost:3000](http://localhost:3000). The provisioned dashboard is named **TCIA Cancer Imaging Overview** and displays collection totals, cancer types, imaging modalities, and collection locations.

Grafana reads small summary CSVs through the Infinity datasource. Generate them from the final cleaned Parquet file with:

```bash
python visualization/grafana_export.py /path/to/cleaned.parquet data/output/grafana
docker compose up -d data-server grafana
```


```bash
aws s3 cp 's3://healthcare-data50/cleaned/tcia/run_date=2026-08-18/run_id=002/part-00000-26f6d683-6c27-4ad7-942a-bbb60625e536-c000.snappy.parquet' /tmp/tcia-cleaned.parquet
python visualization/grafana_export.py /tmp/tcia-cleaned.parquet data/output/grafana
docker compose up -d data-server grafana
```

Login is `admin` / `admin` for local demonstration only. Change the credentials before sharing the dashboard.

The current demo serves CSV summaries locally. The production version should point Grafana at Athena, PostgreSQL, or another governed query layer rather than exposing S3 files through a development web server.

## Next Engineering Steps

The next production improvements are mocked unit tests for API and S3 boundaries, schema validation, partitioned Parquet output, AWS Glue Catalog tables, Athena queries, and CI checks for every pull request.

## Security

Never commit AWS credentials or production Fernet keys. Rotate any credential that has been exposed and restrict the S3 bucket policy to the minimum required actions.

## License

This project is for educational and research purposes. See [LICENSE](LICENSE) for details.
