#!/bin/bash
set -e

# =====================================================================
# Configuration Variables
# =====================================================================
PROJECT_ID="${PROJECT_ID:-$(gcloud config get-value project 2>/dev/null)}"

if [ -z "$PROJECT_ID" ]; then
  echo "Error: No Google Cloud Project ID found. Please set PROJECT_ID or run 'gcloud config set project [PROJECT]'"
  exit 1
fi

REGION="us-central1"
BUCKET_NAME="$PROJECT_ID-document-ingestion"
TOPIC_NAME="document-ingestion-topic"
SUBSCRIPTION_NAME="document-processor-sub"
SERVICE_NAME="document-processor"
SERVICE_ACCOUNT_NAME="doc-processor-sa"
BQ_DATASET="document_processing"
BQ_TABLE="metadata"

echo "====================================================================="
echo "Starting Pub/Sub Triggered Pipeline Deployment"
echo "Project ID:      $PROJECT_ID"
echo "Region:          $REGION"
echo "Storage Bucket:  gs://$BUCKET_NAME"
echo "Pub/Sub Topic:   $TOPIC_NAME"
echo "Subscription:    $SUBSCRIPTION_NAME"
echo "Cloud Run:       $SERVICE_NAME"
echo "====================================================================="

# 1. Enable Required GCP APIs
echo "Enabling GCP APIs..."
gcloud services enable \
  run.googleapis.com \
  storage.googleapis.com \
  pubsub.googleapis.com \
  bigquery.googleapis.com \
  cloudbuild.googleapis.com

# 2. Create the Custom Service Account for Cloud Run
SA_EMAIL="$SERVICE_ACCOUNT_NAME@$PROJECT_ID.iam.gserviceaccount.com"
if ! gcloud iam service-accounts describe "$SA_EMAIL" &>/dev/null; then
  echo "Creating service account '$SERVICE_ACCOUNT_NAME'..."
  gcloud iam service-accounts create "$SERVICE_ACCOUNT_NAME" \
    --description="Service account for serverless document processor" \
    --display-name="Document Processor SA"
else
  echo "Service account '$SERVICE_ACCOUNT_NAME' already exists."
fi

# 3. Grant IAM Permissions to the Service Account
echo "Granting IAM roles to service account..."

# Grant BigQuery permissions
gcloud projects add-iam-policy-binding "$PROJECT_ID" \
  --member="serviceAccount:$SA_EMAIL" \
  --role="roles/bigquery.dataEditor" \
  --condition=None

gcloud projects add-iam-policy-binding "$PROJECT_ID" \
  --member="serviceAccount:$SA_EMAIL" \
  --role="roles/bigquery.user" \
  --condition=None

# Grant Storage permissions to download files
gcloud projects add-iam-policy-binding "$PROJECT_ID" \
  --member="serviceAccount:$SA_EMAIL" \
  --role="roles/storage.objectViewer" \
  --condition=None

# 4. Create Cloud Storage Bucket
if ! gcloud storage buckets describe "gs://$BUCKET_NAME" &>/dev/null; then
  echo "Creating storage bucket gs://$BUCKET_NAME..."
  gcloud storage buckets create "gs://$BUCKET_NAME" --location="$REGION"
else
  echo "Bucket gs://$BUCKET_NAME already exists."
fi

# 5. Create Pub/Sub Topic
if ! gcloud pubsub topics describe "$TOPIC_NAME" &>/dev/null; then
  echo "Creating Pub/Sub topic '$TOPIC_NAME'..."
  gcloud pubsub topics create "$TOPIC_NAME"
else
  echo "Pub/Sub topic '$TOPIC_NAME' already exists."
fi

# 6. Grant GCS Service Agent Permission to Publish to the Topic
echo "Granting Pub/Sub publisher permissions to GCS service agent..."
GCS_SERVICE_ACCOUNT=$(gsutil kms serviceaccount -p "$PROJECT_ID")

gcloud projects add-iam-policy-binding "$PROJECT_ID" \
  --member="serviceAccount:$GCS_SERVICE_ACCOUNT" \
  --role="roles/pubsub.publisher" \
  --condition=None

# 7. Create GCS Bucket Notification Configuration (linking bucket to topic)
echo "Checking GCS notifications for bucket..."
if ! gcloud storage buckets notifications list "gs://$BUCKET_NAME" 2>&1 | grep -q "$TOPIC_NAME"; then
  echo "Creating GCS notification config for topic '$TOPIC_NAME'..."
  gcloud storage buckets notifications create "gs://$BUCKET_NAME" \
    --topic="$TOPIC_NAME"
else
  echo "GCS notification config already exists."
fi

# 8. Deploy the Cloud Run Service (allowing unauthenticated invocations)
echo "Deploying Cloud Run service '$SERVICE_NAME'..."
gcloud run deploy "$SERVICE_NAME" \
  --source . \
  --region "$REGION" \
  --service-account "$SA_EMAIL" \
  --allow-unauthenticated \
  --set-env-vars="BQ_DATASET=$BQ_DATASET,BQ_TABLE=$BQ_TABLE"

# 9. Get Cloud Run Service URL
SERVICE_URL=$(gcloud run services describe "$SERVICE_NAME" \
  --region "$REGION" \
  --format="value(status.url)")

echo "Cloud Run Service URL: $SERVICE_URL"

# 10. Create Pub/Sub Push Subscription (pointing to Cloud Run URL)
if ! gcloud pubsub subscriptions describe "$SUBSCRIPTION_NAME" &>/dev/null; then
  echo "Creating Pub/Sub Push subscription '$SUBSCRIPTION_NAME'..."
  gcloud pubsub subscriptions create "$SUBSCRIPTION_NAME" \
    --topic="$TOPIC_NAME" \
    --push-endpoint="$SERVICE_URL"
else
  echo "Pub/Sub subscription '$SUBSCRIPTION_NAME' already exists. Updating endpoint..."
  gcloud pubsub subscriptions update "$SUBSCRIPTION_NAME" \
    --push-endpoint="$SERVICE_URL"
fi

echo "====================================================================="
echo "Deployment Completed Successfully!"
echo "Upload text files to: gs://$BUCKET_NAME"
echo "Logs tail command:    gcloud run services logs tail $SERVICE_NAME --region $REGION"
echo "====================================================================="
