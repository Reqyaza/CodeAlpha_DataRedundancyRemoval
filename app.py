import os
import re
import sqlite3
from flask import Flask, request, jsonify

app = Flask(__name__)
DATABASE_URL = os.getenv("DATABASE_URL")  # set this to use a cloud PostgreSQL database
DB_FILE = os.getenv("DB_FILE", "records.db")


def run(query, params=()):
    if DATABASE_URL:
        import psycopg2
        conn = psycopg2.connect(DATABASE_URL)
        query = query.replace("?", "%s")
    else:
        conn = sqlite3.connect(DB_FILE)
    try:
        cur = conn.cursor()
        cur.execute(query, params)
        rows = cur.fetchall() if cur.description else []
        conn.commit()
        return rows
    finally:
        conn.close()


# email and phone are unique, so the database also blocks duplicates
run("""CREATE TABLE IF NOT EXISTS records (
    email TEXT PRIMARY KEY,
    phone TEXT UNIQUE NOT NULL,
    name TEXT NOT NULL
)""")


def clean(data):
    name = " ".join(str(data.get("name", "")).split()).lower()
    email = str(data.get("email", "")).strip().lower()
    phone = re.sub(r"\D", "", str(data.get("phone", "")))[-10:]
    return name, email, phone


@app.post("/add")
def add():
    name, email, phone = clean(request.get_json(silent=True) or {})
    if not name or not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email) or len(phone) != 10:
        return jsonify(status="invalid", message="Give a name, valid email and 10 digit phone"), 400

    if run("SELECT 1 FROM records WHERE email = ? OR phone = ?", (email, phone)):
        return jsonify(status="redundant", message="Already exists, not added"), 409

    same_name = run("SELECT 1 FROM records WHERE name = ?", (name,))
    run("INSERT INTO records (email, phone, name) VALUES (?, ?, ?)", (email, phone, name))

    if same_name:
        return jsonify(status="false_positive",
                       message="Same name found, but email and phone differ, so added"), 201
    return jsonify(status="unique", message="Added"), 201


@app.get("/records")
def records():
    rows = run("SELECT name, email, phone FROM records")
    return jsonify([{"name": n, "email": e, "phone": p} for n, e, p in rows])


if __name__ == "__main__":
    app.run()
