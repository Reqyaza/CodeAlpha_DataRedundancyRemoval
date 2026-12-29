import os
os.environ["DB_FILE"] = "test.db"
os.environ.pop("DATABASE_URL", None)
if os.path.exists("test.db"):
    os.remove("test.db")

from app import app

client = app.test_client()
samples = [
    {"name": "Asha Patil", "email": "asha@example.com", "phone": "9876543210"},
    {"name": "asha  patil", "email": "ASHA@example.com", "phone": "+91 98765 43210"},
    {"name": "Asha Patil", "email": "asha.p@example.com", "phone": "9123456780"},
    {"name": "Ravi", "email": "wrong", "phone": "123"},
]
for s in samples:
    print(client.post("/add", json=s).get_json())
os.remove("test.db")
