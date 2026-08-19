import pandas as pd

from etls.datacite_etl import extract_all_pages, transform_data, load_data_to_csv
from utils.constants import TCIA_API_URL, OUTPUT_PATH


def datacite_pipeline(file_name: str):
    records = extract_all_pages(TCIA_API_URL)
    record_df = pd.DataFrame(records)
    record_df = transform_data(record_df)
    file_path = f'{OUTPUT_PATH}/{file_name}.csv'
    load_data_to_csv(record_df, file_path)

    return file_path
