import os
import json
import base64
import logging
from flask import Flask, request, jsonify

from src.gcs_helper import GCSHelper
from src.bq_helper import BQHelper
from src.processor import DocumentProcessor

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = Flask(__name__)

# Load config from environment variables
BQ_DATASET = os.getenv("BQ_DATASET", "document_processing")
BQ_TABLE = os.getenv("BQ_TABLE", "metadata")

# Initialize helpers
gcs_helper = GCSHelper()
bq_helper = BQHelper(BQ_DATASET, BQ_TABLE)
processor = DocumentProcessor()

# Proactively setup BigQuery dataset and table on startup
try:
    bq_helper.setup_resources()
except Exception as e:
    logger.error(f"Failed to setup BigQuery dataset/table on startup: {e}. Will retry on incoming requests.")

@app.route("/", methods=["POST"])
def handle_pubsub_message():
    """
    HTTP POST handler for Pub/Sub push subscription notifications.
    """
    # Defer BigQuery setup in case startup setup failed due to credentials delay
    try:
        bq_helper.setup_resources()
    except Exception as e:
        logger.warning(f"Deferred BigQuery setup failed: {e}")

    try:
        # Check if request is JSON
        if not request.is_json:
            logger.error("Request is not JSON.")
            return jsonify({"error": "Bad Request: Expected JSON payload"}), 400

        payload = request.get_json()
        logger.info(f"Received raw request payload: {payload}")

        bucket_name = None
        object_name = None

        # 1. Parse Pub/Sub wrapper structure
        if "message" in payload and isinstance(payload["message"], dict):
            msg = payload["message"]
            
            # Retrieve from attributes if present
            attrs = msg.get("attributes", {})
            bucket_name = attrs.get("bucketId")
            object_name = attrs.get("objectId")

            # Fallback/alternative: decode base64 'data' payload
            if (not bucket_name or not object_name) and "data" in msg:
                try:
                    data_bytes = base64.b64decode(msg["data"])
                    data_str = data_bytes.decode("utf-8")
                    data_json = json.loads(data_str)
                    
                    bucket_name = bucket_name or data_json.get("bucket")
                    object_name = object_name or data_json.get("name")
                except Exception as ex:
                    logger.error(f"Error decoding base64 message data: {ex}")

        # 2. Fallback: Parse direct JSON (useful for direct API testing)
        else:
            bucket_name = payload.get("bucket")
            object_name = payload.get("name")

        # Validate extraction
        if not bucket_name or not object_name:
            logger.error("Could not extract bucket_name or object_name from payload.")
            return jsonify({"error": "Bad Request: Missing bucket or object name"}), 400

        logger.info(f"Triggered processing for gs://{bucket_name}/{object_name}")

        # Step A: Download file content from GCS as text
        text_content = gcs_helper.read_file_as_text(bucket_name, object_name)

        # Step B: Perform local text processing & metadata extraction
        metadata = processor.process_document(object_name, text_content)

        # Step C: Stream metadata rows into BigQuery using insert_rows()
        bq_helper.insert_metadata(
            filename=metadata["filename"],
            processed_at=metadata["processed_at"],
            tags=metadata["tags"],
            word_count=metadata["word_count"]
        )

        return jsonify({"status": "success", "processed": metadata}), 200

    except Exception as e:
        logger.exception(f"Unhandled exception processing document: {e}")
        # Crucial Requirement: Return HTTP 500 on failure to trigger Pub/Sub retries.
        return jsonify({"status": "error", "message": str(e)}), 500

@app.route("/health", methods=["GET"])
def health_check():
    return jsonify({"status": "healthy"}), 200

if __name__ == "__main__":
    # Local development server
    port = int(os.getenv("PORT", 8080))
    app.run(host="0.0.0.0", port=port, debug=True)
