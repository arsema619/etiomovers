#!/usr/bin/env bash
set -o errexit

pip install -r requirements.txt
python manage.py collectstatic --noinput

echo "===== DATABASE MIGRATION STATUS ====="
python manage.py showmigrations sessions

echo "===== ALL PENDING MIGRATIONS ====="
python manage.py migrate --plan

echo "===== APPLYING MIGRATIONS ====="
python manage.py migrate --verbosity 2

echo "===== MIGRATION CHECK COMPLETE ====="