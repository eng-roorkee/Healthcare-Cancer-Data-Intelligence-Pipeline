from etls.aws_etl import connect_to_s3, create_bucket_if_not_exist, upload_to_s3
from utils.constants import AWS_BUCKET_NAME


def upload_s3_pipeline(ti):
    raw_file_path = ti.xcom_pull(task_ids='tcia_extraction', key='return_value')
    medallion_paths = ti.xcom_pull(task_ids='build_medallion', key='return_value') or {}

    s3 = connect_to_s3()
    create_bucket_if_not_exist(s3, AWS_BUCKET_NAME)
    files_to_upload = {"raw": raw_file_path, **medallion_paths}
    for layer, file_path in files_to_upload.items():
        file_name = file_path.split('/')[-1]
        prefix = layer if layer in {"raw", "silver"} else f"gold/{layer}"
        upload_to_s3(s3, file_path, AWS_BUCKET_NAME, file_name, prefix=prefix)