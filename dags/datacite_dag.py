import os
import sys
from datetime import datetime

from airflow import DAG
from airflow.operators.python import PythonOperator

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from pipelines.aws_s3_pipeline import upload_s3_pipeline
from pipelines.datacite_pipeline import datacite_pipeline

default_args = {
    'owner': 'Michael kinyunyu',
    'start_date': datetime(2023, 10, 22)
}

file_postfix = datetime.now().strftime("%Y%m%d")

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
        'file_name': f'tcia_{file_postfix}',
    },
    dag=dag
)

upload_s3 = PythonOperator(
    task_id='s3_upload',
    python_callable=upload_s3_pipeline,
    dag=dag
)

extract >> upload_s3
