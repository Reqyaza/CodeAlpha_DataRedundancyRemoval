# Data Redundancy Removal System
Flask API that checks new data against the database before saving it.

- unique: new record, saved
- redundant: email or phone already exists, rejected
- false_positive: same name but different email and phone, saved
- invalid: missing or wrong data, rejected

## Run
    pip install -r requirements.txt
    python test_app.py
    python app.py

## Deploy (for example on Render)
Build: `pip install -r requirements.txt`
Start: `gunicorn app:app`
Set `DATABASE_URL` to a PostgreSQL database. Without it, a local SQLite file is used.

`/records` is public, so use made-up data only.
