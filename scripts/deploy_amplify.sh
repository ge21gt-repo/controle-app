#!/usr/bin/env bash
# Publica dist/index.html no app Amplify existente (deploy manual por zip).
set -euo pipefail
APP_ID="${AMPLIFY_APP_ID:-dyq41646wjm7h}"; BRANCH="${AMPLIFY_BRANCH:-main}"
cd dist && rm -f ../site.zip && zip -q ../site.zip index.html && cd ..
read JOB URL <<<"$(aws amplify create-deployment --app-id "$APP_ID" --branch-name "$BRANCH" --query '[jobId,zipUploadUrl]' --output text)"
curl -sf -H "Content-Type: application/zip" --upload-file site.zip "$URL"
aws amplify start-deployment --app-id "$APP_ID" --branch-name "$BRANCH" --job-id "$JOB" >/dev/null
echo "deploy $JOB iniciado → https://$BRANCH.$APP_ID.amplifyapp.com"
