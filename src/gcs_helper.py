import logging
from google.cloud import storage

logger = logging.getLogger(__name__)

class GCSHelper:
    def __init__(self):
        # The client automatically uses Default Application Credentials (ADC)
        self.client = storage.Client()

    def read_file_as_text(self, bucket_name, object_name):
        """
        Reads content of a text file from Google Cloud Storage.
        """
        try:
            logger.info(f"Downloading file gs://{bucket_name}/{object_name}")
            bucket = self.client.bucket(bucket_name)
            blob = bucket.blob(object_name)
            return blob.download_as_text()
        except Exception as e:
            logger.error(f"Error reading file gs://{bucket_name}/{object_name} from GCS: {e}")
            raise
