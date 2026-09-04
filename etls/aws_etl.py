import logging

import s3fs
from utils.constants import AWS_ACCESS_KEY_ID, AWS_ACCESS_KEY, AWS_REGION

logger = logging.getLogger(__name__)


def connect_to_s3() -> s3fs.S3FileSystem:
    return s3fs.S3FileSystem(
        anon=False,
        key=AWS_ACCESS_KEY_ID,
        secret=AWS_ACCESS_KEY,
        client_kwargs={"region_name": AWS_REGION},
    )


def create_bucket_if_not_exist(s3: s3fs.S3FileSystem, bucket: str) -> None:
    if not bucket:
        raise ValueError("AWS_BUCKET_NAME must be configured")
    if not s3.exists(bucket):
        s3.mkdir(bucket)
        logger.info("Created S3 bucket %s", bucket)
    else:
        logger.info("S3 bucket %s already exists", bucket)


def upload_to_s3(
    s3: s3fs.S3FileSystem,
    file_path: str,
    bucket: str,
    s3_file_name: str,
    prefix: str = "raw",
) -> str:
    destination = f"{bucket}/{prefix}/{s3_file_name}"
    s3.put(file_path, destination)
    logger.info("Uploaded %s to %s", file_path, destination)
    return destination