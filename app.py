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


PAGE = """<!doctype html>
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Duplicate checker</title>
<style>body{font-family:Verdana;max-width:420px;margin:24px auto;padding:0 16px}
input,button{width:100%;padding:10px;margin:6px 0;box-sizing:border-box}</style>
<h2>Duplicate Data Checker</h2>
<p>Use made-up details only.</p>
<form id="f">
<input name="name" placeholder="Name" required>
<input name="email" placeholder="Email" required>
<input name="phone" placeholder="10 digit phone" required>
<button>Add record</button>
</form>
<h3 id="out"></h3>
<a href="/records">See saved records</a>
<script>
f.onsubmit = async (e) => {
  e.preventDefault();
  out.textContent = "Checking...";
  const res = await fetch("/add", {method: "POST",
    headers: {"Content-Type": "application/json"},
    body: JSON.stringify(Object.fromEntries(new FormData(f)))});
  const data = await res.json();
  out.textContent = data.status + ": " + data.message;
};
</script>"""


@app.get("/")
def home():
    return PAGE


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
