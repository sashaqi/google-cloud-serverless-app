#!/bin/bash

# Configuration
PORT="${PORT:-8080}"
URL="http://localhost:$PORT"

echo "====================================================================="
echo "Sending mock Pub/Sub push request to $URL..."
echo "====================================================================="

# Base64 encoded JSON string: {"bucket": "my-bucket", "name": "sample.txt"}
# Base64 representation: eyJidWNrZXQiOiAibXktYnVja2V0IiwgIm5hbWUiOiAic2FtcGxlLnR4dCJ9
BASE64_DATA="eyJidWNrZXQiOiAibXktYnVja2V0IiwgIm5hbWUiOiAic2FtcGxlLnR4dCJ9"

response=$(curl -s -w "\nHTTP_STATUS:%{http_code}" -X POST \
  -H "Content-Type: application/json" \
  -d "{
    \"message\": {
      \"attributes\": {
        \"bucketId\": \"my-bucket\",
        \"objectId\": \"sample.txt\",
        \"eventType\": \"OBJECT_FINALIZE\"
      },
      \"data\": \"$BASE64_DATA\",
      \"messageId\": \"1234567890\"
    }
  }" \
  "$URL")

# Parse response and status code
http_body=$(echo "$response" | sed '/HTTP_STATUS:/d')
http_status=$(echo "$response" | grep "HTTP_STATUS:" | cut -d':' -f2)

echo "Response Body:"
echo "$http_body"
echo "HTTP Status Code: $http_status"

if [ "$http_status" -eq 200 ]; then
  echo "SUCCESS: Mock message successfully processed by Flask application."
else
  echo "INFO: Request reached Flask server, but failed with status $http_status. This is expected if the server is run locally without valid GCP credentials to contact storage/bigquery."
fi
