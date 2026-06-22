# Event-Driven Document Processing Pipeline on GCP

This project implements a serverless, event-driven document processing pipeline on Google Cloud Platform. 

```
google-cloud-serverless-app/
├── src/
│   ├── __init__.py
│   ├── app.py              # Flask app entrypoint and routes
│   ├── processor.py        # Simulated OCR and metadata extraction engine
│   ├── gcs_helper.py       # Helper functions to read files from Cloud Storage
│   ├── bq_helper.py        # Helper functions to write metadata to BigQuery
│   └── dashboard.py        # Flask BigQuery Dashboard App
├── templates/
│   └── dashboard.html      # Interactive HTML/CSS/JS frontend
├── requirements.txt         # Python dependencies
├── Dockerfile              # Docker configuration for Cloud Run
├── deploy.sh               # gcloud CLI provisioning and deployment script
├── test_local.sh           # Script to test the Flask app locally with mock Pub/Sub events
├── test_cloud.sh           # Script to upload a real file to GCS and query BigQuery
└── README.md               # Setup and execution guide
```

---

## How It Works
1. **File Ingestion:** A user uploads a document (e.g., text file) to a Cloud Storage (GCS) bucket.
2. **Event Trigger:** Uploading the file generates a native Cloud Storage Pub/Sub Notification, publishing a message to a Pub/Sub Topic.
3. **Delivery:** The Pub/Sub Topic forwards the message to a **Pub/Sub Push Subscription** targeting the Cloud Run service.
4. **Processing (Cloud Run):** 
   - Decodes the Pub/Sub envelope and extracts the file path.
   - Downloads the file text from Cloud Storage.
   - Computes word count and extracts top keywords (tags).
   - Streams the results into a BigQuery table using `table.insert_rows()`.

---

## Local Verification
Ensure you have Python 3.11+ installed.

### 1. Install dependencies
```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

### 2. Start the local server
```bash
python -m src.app
```

### 3. Run mock test
In a separate terminal, execute:
```bash
./test_local.sh
```

---

## Deployment to Google Cloud

### Prerequisites
- Install the [Google Cloud SDK](https://cloud.google.com/sdk/docs/install).
- Log in and configure your default project:
  ```bash
  gcloud auth login
  gcloud auth application-default login
  gcloud config set project [YOUR_PROJECT_ID]
  ```

### Provision & Deploy
Run the automated deployment script to build the container, deploy to Cloud Run, and set up all pipeline resources:
```bash
chmod +x deploy.sh test_local.sh test_cloud.sh
./deploy.sh
```

### Live Test
Upload a test file and query BigQuery by running:
```bash
./test_cloud.sh
```

---

## BigQuery Telemetry Dashboard

An interactive, high-fidelity web application is provided to visualize the metadata tables and filter results instantly by tag.

### Start the Dashboard
To start the dashboard locally:
```bash
python -m src.dashboard
```

Once started, open [http://localhost:8081](http://localhost:8081) in your browser. 

* **Live Mode:** Connects automatically to your BigQuery dataset.
* **Demo Mode:** If running without GCP credentials, it automatically falls back to rich simulated data so you can test the UI filtering features.

