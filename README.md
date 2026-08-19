# Healthcare Cancer Data Intelligence Pipeline


Automated ETL pipeline that ingests cancer imaging collection metadata from TCIA, transforms it with Pandas, and stages it to AWS S3 — orchestrated with Apache Airflow.

---

# Healthcare Cancer Data Intelligence Pipeline

## Background

* **Healthcare data ingestion:** The system collects cancer-related healthcare data from an external API, providing structured information on cancer types, patient-related profiles, locations, and medical modalities.
* **Cloud-native storage:** Extracted API data is automatically ingested and staged in Amazon S3, providing a centralized and scalable storage layer for downstream data processing.
* **Analytics objectives:** The platform is designed to transform raw healthcare data into reliable analytical datasets that support the analysis of cancer patterns, geographic distribution, cancer types, and medical treatment modalities.

## Problem Statement

* **Raw data quality & inconsistencies:** Healthcare API data can contain missing values, inconsistent formats, duplicated records, and fields that require standardization before they can be reliably analyzed.
* **Manual processing bottlenecks:** Without an automated workflow, repeatedly extracting API data, validating it, transforming it, and preparing analytical datasets would require significant manual effort.
* **Fragmented healthcare insights:** Raw API responses are not immediately suitable for analytical queries or dashboards, making it difficult to identify trends across cancer types, locations, and treatment modalities.
* **Sensitive healthcare data handling:** Healthcare datasets require controlled processing and careful handling of potentially sensitive information throughout the data pipeline.

## Solution Approach

* **Automated API-to-S3 pipeline:** Apache Airflow orchestrates the extraction workflow, retrieves healthcare cancer data from the external API, and ingests the raw responses into Amazon S3 for durable cloud storage.
* **Multi-layer data pipeline:** The architecture follows the **Raw → Cleaned → Curated → Warehouse → Dashboard** flow, separating ingestion, data quality, analytical transformation, and visualization responsibilities.
* **Automated data cleansing:** The processing layer validates schemas, handles missing or inconsistent values, standardizes fields, removes duplicates, and transforms raw API responses into structured analytical datasets.
* **Curated healthcare datasets:** Cleaned data is organized into analytical entities such as **cancer types, collections, locations, and modalities**, making the data easier to query and aggregate.
* **Analytics-ready warehouse:** Curated datasets are loaded into the analytical storage layer so that healthcare trends can be queried efficiently without repeatedly processing the raw API data.
* **Healthcare dashboard:** The final analytical layer provides dashboards for exploring cancer distributions, geographic patterns, cancer categories, and medical modalities, converting the engineered datasets into actionable healthcare insights.

### Data ingestion pipeline
![Pipeline Overview](docs/pipeline.png)

### pipeline 
![Pipeline Diagram](docs/image_f42a92a2.png)

---


### Capabilities

| Capability | Description |
|---|---|
| Automated Extraction | Paginated ingestion of TCIA collection metadata via REST API |
| Data Cleansing | Schema enforcement, null handling, and format standardization |
| Cloud Storage | Staging raw metadata into isolated Amazon S3 buckets |
| Orchestration | DAG-driven scheduling with retry logic, logging, and monitoring |
| Containerized Deploy | Fully Dockerized Airflow environment with CeleryExecutor |

---

## Architecture

```mermaid
flowchart TD
    subgraph External["External Data Sources"]
        TCIA["TCIA REST API\ncancerimagingarchive.net"]
    end

    subgraph Airflow["Apache Airflow — Docker"]
        DAG["DAG: etl_tcia_pipeline\nSchedule: @daily"]
        Task1["Task 1\ntcia_extraction"]
        Task2["Task 2\ns3_upload"]
    end

    subgraph ETL["ETL Layer"]
        EXTRACT["Extract\nPaginated API calls\nRecord parsing"]
        TRANSFORM["Transform\nDataFrame creation\nNull handling"]
        LOAD["Load\nCSV file generation"]
    end

    subgraph Storage["Cloud Storage"]
        S3[("AWS S3\nhealthcare-data55\n/raw/")]
    end

    subgraph Infra["Infrastructure"]
        PG[("PostgreSQL 12")]
        Redis[("Redis")]
    end

    TCIA -->|REST API| DAG
    DAG --> Task1
    Task1 --> EXTRACT
    EXTRACT --> TRANSFORM
    TRANSFORM --> LOAD
    LOAD -->|CSV file path| Task1
    Task1 -->|XCom| Task2
    Task2 --> S3

    PG -.->|Metadata DB| DAG
    Redis -.->|Celery Broker| DAG

    style External fill:#e8f4fd,stroke:#2196F3,stroke-width:2px
    style Airflow fill:#fff3e0,stroke:#FF9800,stroke-width:2px
    style ETL fill:#e8f5e9,stroke:#4CAF50,stroke-width:2px
    style Storage fill:#fce4ec,stroke:#E91E63,stroke-width:2px
    style Infra fill:#f3e5f5,stroke:#9C27B0,stroke-width:2px
```

### Infrastructure Components

```mermaid
flowchart LR
    subgraph Docker["Docker Compose"]
        direction TB
        WS["Webserver\n:8080"]
        SCH["Scheduler"]
        WK["Celery Worker"]
        INIT["airflow-init"]
    end

    subgraph Services["Supporting Services"]
        direction TB
        PG[("PostgreSQL 12\n:5432")]
        RED[("Redis\n:6379")]
    end

    subgraph Stores["Data Stores"]
        direction TB
        CSV["Local CSV\n/data/output/"]
        S3[("S3 Bucket\n/raw/")]
    end

    Docker --- Services
    Docker -.-> Stores

    style Docker fill:#fff8e1,stroke:#FFC107,stroke-width:2px
    style Services fill:#e3f2fd,stroke:#2196F3,stroke-width:2px
    style Stores fill:#e8f5e9,stroke:#4CAF50,stroke-width:2px
```

---




### 1. Clone the Repository

```bash
git clone https://github.com/your-username/healthcare-imaging-pipeline.git
cd healthcare-imaging-pipeline
```

### 2. Configure Environment Variables

Update the environment file:

```env
AIRFLOW__CORE__EXECUTOR=CeleryExecutor
AIRFLOW__CELERY__BROKER_URL=redis://redis:6379/0
AIRFLOW__CELERY__RESULT_BACKEND=db+postgresql://postgres:postgres@postgres:5432/airflow_reddit
AIRFLOW__DATABASE__SQL_ALCHEMY_CONN=postgresql+psycopg2://postgres:postgres@postgres:5432/airflow_reddit
AIRFLOW__CORE__FERNET_KEY=<generate-new-key>
AIRFLOW__CORE__LOGGING_LEVEL=INFO
AIRFLOW__CORE__LOAD_EXAMPLES=False
```

### 3. Set AWS Credentials

Update `utils/constants.py` with your AWS credentials:

```python
AWS_ACCESS_KEY_ID = "your-access-key-id"
AWS_ACCESS_KEY = "your-secret-access-key"
AWS_REGION = "us-east-1"
AWS_BUCKET_NAME = "your-bucket-name"
```

> For production use, prefer environment variables or AWS Secrets Manager over hardcoded values.

### 4. Build and Launch

```bash
docker-compose build
docker-compose up airflow-init    # Initialize DB and create admin user
docker-compose up -d              # Start all services
```

### 5. Access the Airflow UI

Open [http://localhost:8080](http://localhost:8080):

- **Username:** `admin`
- **Password:** `admin`

Enable the `etl_tcia_pipeline` DAG from the Dags tab.

---

## Configuration

### Constants (`utils/constants.py`)

| Constant | Description | Default |
|---|---|---|
| `OUTPUT_PATH` | Local CSV output directory | `/opt/airflow/data/output` |
| `TCIA_API_URL` | TCIA collections endpoint | `https://cancerimagingarchive.net/api/v2/collections/` |
| `TCIA_PER_PAGE` | Records per API page | `50` |
| `AWS_BUCKET_NAME` | Target S3 bucket | `healthcare-data50` |
| `AWS_REGION` | AWS region | `us-east-1` |

### TCIA Fields Extracted

| Field | Description |
|---|---|
| `id` | Unique collection identifier |
| `slug` | URL-friendly collection name |
| `url` | TCIA collection URL |
| `collection_doi` | Digital Object Identifier |
| `collection_title` | Full collection title |
| `collection_short_title` | Abbreviated title |
| `collection_summary` | Brief summary |
| `collection_abstract` | Detailed abstract |
| `cancer_types` | Associated cancer types |
| `cancer_locations` | Body locations |
| `data_types` | Available data types |
| `subjects` | Number of subjects |
| `date_updated` | Last update timestamp |
| `external_resources` | Linked external resources |

---

## Data Flow

```mermaid
flowchart TD
    A["TCIA REST API\n(Paginated)"] -->|JSON| B["Pandas DataFrame"]
    B -->|Fill nulls,\nstandardize types| C["Cleaned DataFrame"]
    C -->|Write to CSV| D["/data/output/\ntcia_YYYYMMDD.csv"]
    D -->|XCom path| E["S3 Upload\nraw/tcia_YYYYMMDD.csv"]
    E --> F[("AWS S3 Bucket\nhealthcare-data50/raw/")]

    style A fill:#e8f4fd,stroke:#2196F3,stroke-width:2px
    style B fill:#fff3e0,stroke:#FF9800,stroke-width:2px
    style C fill:#e8f5e9,stroke:#4CAF50,stroke-width:2px
    style D fill:#f3e5f5,stroke:#9C27B0,stroke-width:2px
    style E fill:#e3f2fd,stroke:#2196F3,stroke-width:2px
    style F fill:#fce4ec,stroke:#E91E63,stroke-width:2px
```

---

## Security

- **Credentials:** Do not commit AWS keys to version control. Use `.env` files or a secrets manager.
- **PHI/De-identification:** The pipeline processes de-identified metadata only. No raw DICOM images or patient PHI are transmitted.
- **Network:** All S3 connections use authenticated HTTPS.
- **Access Control:** Airflow UI is protected with role-based authentication.

---


## License

This project is for educational and research purposes. See `LICENSE` for details.