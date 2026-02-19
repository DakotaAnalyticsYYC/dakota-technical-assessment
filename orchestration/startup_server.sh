#!/bin/bash
set -e

echo "Prefect 3 Container Startup"

# 1️⃣ Wait for Prefect server API to be ready
echo "Waiting for Prefect server..."

until curl -s http://prefect-server:4200/api/health | grep "true" >/dev/null; do
    echo "Health response: $(curl -s http://prefect-server:4200/api/health)"

    echo "Prefect server not ready, sleeping 2s..."
    sleep 2
done
echo "Prefect server is healthy "

# 2️⃣ Create work pool if it doesn't exist
if ! prefect work-pool ls | grep -q "dakota_pool"; then
    echo "Creating work pool 'dakota_pool'..."
    prefect work-pool create dakota_pool --type process
fi

# 3️⃣ Create work queue if it doesn't exist
if ! prefect work-queue ls | grep -q "dakota"; then
    echo "Creating work queue 'dakota'..."
    prefect work-queue create dakota --pool dakota_pool
fi

# 4️⃣ Start worker in the background
echo "Starting worker..."
prefect worker start --pool dakota_pool &

# 5️⃣ Deploy your flows
echo "Deploying flows..."
cd /root/.prefect/flows
python deployments.py

echo " Startup complete!"
wait