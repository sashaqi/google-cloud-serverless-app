import os
import logging
from flask import Flask, render_template

from google.cloud import bigquery

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Initialize Flask App, pointing template folder to root level templates/
app = Flask(__name__, template_folder='../templates')

BQ_DATASET = os.getenv("BQ_DATASET", "document_processing")
BQ_TABLE = os.getenv("BQ_TABLE", "metadata")

@app.route("/")
def dashboard():
    """
    Renders the web dashboard. Retrieves processed document metadata 
    from BigQuery, or falls back to mock data if BQ is inaccessible.
    """
    try:
        client = bigquery.Client()
        table_id = f"{client.project}.{BQ_DATASET}.{BQ_TABLE}"
        logger.info(f"Querying BigQuery table: {table_id}")

        query = f"""
            SELECT filename, processed_at, tags, word_count 
            FROM `{table_id}` 
            ORDER BY processed_at DESC
        """
        query_job = client.query(query)
        results = query_job.result()

        rows = []
        all_tags = set()
        for row in results:
            processed_at_str = row.processed_at.strftime("%Y-%m-%d %H:%M:%S") if row.processed_at else ""
            tags_list = list(row.tags) if row.tags else []
            for tag in tags_list:
                all_tags.add(tag)

            rows.append({
                "filename": row.filename,
                "upload_date": processed_at_str,
                "tags": tags_list,
                "word_count": row.word_count
            })

        sorted_tags = sorted(list(all_tags))
        logger.info(f"Retrieved {len(rows)} rows from BigQuery.")
        return render_template("dashboard.html", rows=rows, tags=sorted_tags, is_mock=False)

    except Exception as e:
        logger.error(f"Error connecting/querying BigQuery: {e}")
        logger.info("Falling back to local simulated data for the dashboard presentation.")
        
        # High quality simulated mock data
        simulated_rows = [
            {
                "filename": "annual_financial_report_2026.pdf",
                "upload_date": "2026-06-22 14:02:11",
                "tags": ["financial", "report", "scanned", "annual"],
                "word_count": 1420
            },
            {
                "filename": "engineering_specifications_v4.txt",
                "upload_date": "2026-06-22 13:45:00",
                "tags": ["engineering", "specs", "internal", "document"],
                "word_count": 834
            },
            {
                "filename": "candidate_resume_john_doe.txt",
                "upload_date": "2026-06-22 12:30:15",
                "tags": ["resume", "recruitment", "hiring", "cv"],
                "word_count": 412
            },
            {
                "filename": "q2_project_kickoff_notes.txt",
                "upload_date": "2026-06-22 10:15:30",
                "tags": ["meeting", "notes", "kickoff", "q2"],
                "word_count": 289
            },
            {
                "filename": "customer_feedback_survey_data.csv",
                "upload_date": "2026-06-21 16:50:22",
                "tags": ["feedback", "customer", "data", "survey"],
                "word_count": 1105
            }
        ]
        
        all_tags = set()
        for row in simulated_rows:
            for tag in row["tags"]:
                all_tags.add(tag)
        
        return render_template("dashboard.html", rows=simulated_rows, tags=sorted(list(all_tags)), is_mock=True)

if __name__ == "__main__":
    # Start dashboard on port 8081 (separate from Cloud Run's default 8080 to avoid conflicts)
    port = int(os.getenv("PORT", 8081))
    logger.info(f"Starting dashboard on http://localhost:{port}")
    app.run(host="0.0.0.0", port=port, debug=True)
