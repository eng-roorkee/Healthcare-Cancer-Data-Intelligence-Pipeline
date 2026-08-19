# File paths
OUTPUT_PATH = "/opt/airflow/data/output"

# TCIA API
TCIA_API_URL = "https://cancerimagingarchive.net/api/v2/collections/"
TCIA_PER_PAGE = 50

TCIA_FIELDS = [
    "id",
    "slug",
    "url",
    "collection_doi",
    "collection_title",
    "collection_short_title",
    "hide_from_browse_table",
    "collection_summary",
    "collection_abstract",
    "detailed_description",
    "collection_acknowledgements",
    "collection_funding",
    "cancer_types",
    "cancer_locations",
    "data_types",
    "species",
    "subjects",
    "version_number",
    "date_updated",
    "external_resources",
]

# AWS

