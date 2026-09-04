import os
import sys
from datetime import datetime, timedelta

from airflow import DAG
from airflow.operators.python import PythonOperator

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from pipelines.aws_s3_pipeline import upload_s3_pipeline
from pipelines.datacite_pipeline import datacite_pipeline
from pipelines.medallion_pipeline import medallion_pipeline
from utils.constants import OUTPUT_PATH

default_args = {
    'owner': 'Michael kinyunyu',
    'start_date': datetime(2023, 10, 22),
    'retries': 3,
    'retry_delay': timedelta(minutes=5),
}

dag = DAG(
    dag_id='etl_tcia_pipeline',
    default_args=default_args,
    schedule_interval='@daily',
    catchup=False,
    tags=['tcia', 'etl', 'pipeline']
)

extract = PythonOperator(
    task_id='tcia_extraction',
    python_callable=datacite_pipeline,
    op_kwargs={
        'file_name': 'tcia_{{ ds_nodash }}',
    },
    dag=dag
)

upload_s3 = PythonOperator(
    task_id='s3_upload',
    python_callable=upload_s3_pipeline,
    dag=dag
)

build_medallion = PythonOperator(
    task_id='build_medallion',
    python_callable=medallion_pipeline,
    op_kwargs={
        'raw_file_path': "{{ ti.xcom_pull(task_ids='tcia_extraction', key='return_value') }}",
        'output_root': OUTPUT_PATH,
    },
    dag=dag,
)

extract >> build_medallion >> upload_s3
