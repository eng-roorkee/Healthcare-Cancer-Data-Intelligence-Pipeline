from etls.medallion_etl import write_medallion_outputs


def medallion_pipeline(raw_file_path: str, output_root: str) -> dict[str, str]:
    return write_medallion_outputs(raw_file_path, output_root)