#!/bin/bash
set -e

# Configuration
PROJECT_ID="${PROJECT_ID:-$(gcloud config get-value project 2>/dev/null)}"
BUCKET_NAME="$PROJECT_ID-document-ingestion"
BQ_DATASET="document_processing"
BQ_TABLE="metadata"

echo "====================================================================="
echo "Cloud Pipeline Integration Test"
echo "Project ID:      $PROJECT_ID"
echo "Bucket Name:     gs://$BUCKET_NAME"
echo "BigQuery Table:  $PROJECT_ID.$BQ_DATASET.$BQ_TABLE"
echo "====================================================================="

# 1. Create a sample text file locally
TEST_FILE="gcp_test_doc.txt"
echo "Serverless computing on Google Cloud Platform makes it easy to build event-driven pipelines using Cloud Storage, Pub/Sub, and Cloud Run." > "$TEST_FILE"
echo "Created temporary text file: $TEST_FILE"

# 2. Upload file to GCS
echo "Uploading file to gs://$BUCKET_NAME/$TEST_FILE..."
gcloud storage cp "$TEST_FILE" "gs://$BUCKET_NAME/$TEST_FILE"

# Cleanup local temp file
rm "$TEST_FILE"

# 3. Wait for processing (give it 10 seconds for Cloud Run invocation and BigQuery streaming buffer)
echo "Waiting 10 seconds for processing and BQ streaming..."
sleep 10

# 4. Query BigQuery table for results
echo "Querying BigQuery table for '$TEST_FILE'..."
bq query --use_legacy_sql=false \
  "SELECT filename, processed_at, tags, word_count FROM \`$PROJECT_ID.$BQ_DATASET.$BQ_TABLE\` WHERE filename = '$TEST_FILE' LIMIT 1"
