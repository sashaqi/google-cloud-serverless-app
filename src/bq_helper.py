import logging
from google.cloud import bigquery
from google.api_core.exceptions import NotFound

logger = logging.getLogger(__name__)

class BQHelper:
    def __init__(self, dataset_id, table_id):
        self.client = bigquery.Client()
        self.dataset_id = dataset_id
        self.table_id = table_id

    def setup_resources(self):
        """
        Creates the BigQuery dataset and table if they do not exist.
        """
        # 1. Setup Dataset
        dataset_ref = bigquery.DatasetReference(self.client.project, self.dataset_id)
        try:
            self.client.get_dataset(dataset_ref)
            logger.info(f"Dataset '{self.dataset_id}' found.")
        except NotFound:
            logger.info(f"Dataset '{self.dataset_id}' not found. Creating...")
            dataset = bigquery.Dataset(dataset_ref)
            dataset.location = "US"
            self.client.create_dataset(dataset, timeout=30)
            logger.info(f"Dataset '{self.dataset_id}' created successfully.")

        # 2. Setup Table
        schema = [
            bigquery.SchemaField("filename", "STRING", mode="REQUIRED"),
            bigquery.SchemaField("processed_at", "TIMESTAMP", mode="REQUIRED"),
            bigquery.SchemaField("tags", "STRING", mode="REPEATED"),
            bigquery.SchemaField("word_count", "INTEGER", mode="REQUIRED"),
        ]
        
        table_ref = dataset_ref.table(self.table_id)
        try:
            self.client.get_table(table_ref)
            logger.info(f"Table '{self.table_id}' found.")
        except NotFound:
            logger.info(f"Table '{self.table_id}' not found. Creating...")
            table = bigquery.Table(table_ref, schema=schema)
            self.client.create_table(table, timeout=30)
            logger.info(f"Table '{self.table_id}' created successfully.")

    def insert_metadata(self, filename, processed_at, tags, word_count):
        """
        Inserts a single row of metadata into BigQuery using bq_client.insert_rows().
        """
        dataset_ref = bigquery.DatasetReference(self.client.project, self.dataset_id)
        table_ref = dataset_ref.table(self.table_id)
        table = self.client.get_table(table_ref)

        # Represent the row as a dictionary matching the schema fields
        row = {
            "filename": filename,
            "processed_at": processed_at,
            "tags": tags,
            "word_count": word_count
        }

        logger.info(f"Streaming insert into BigQuery table '{self.table_id}' using insert_rows(): {row}")
        
        errors = self.client.insert_rows(table, [row])
        if errors:
            logger.error(f"Failed to insert row via insert_rows(): {errors}")
            raise RuntimeError(f"BigQuery insertion failure: {errors}")
        logger.info("Successfully inserted metadata via insert_rows().")
