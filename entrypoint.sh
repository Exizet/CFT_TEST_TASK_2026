#!/bin/sh
set -e

echo "Waiting for database to be ready..."
until pg_isready -h db -U cft_test_task -d cft_test_task_db; do
  echo "Database is unavailable - sleeping"
  sleep 2
done

echo "Database is ready!"

echo "Running migrations..."
cd /app
alembic upgrade head

echo "Starting application..."
exec uvicorn app.main:app --host 0.0.0.0 --port 8000