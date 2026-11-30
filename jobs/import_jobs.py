import json
import os

import mysql.connector
from dotenv import load_dotenv

load_dotenv()

with open("jobs.json", "r", encoding="utf-8") as f:
    data = json.load(f)

def get_url(row):
    url = row.get("source_link")
    if not url and row.get("apply_options"):
        url = row["apply_options"][0].get("link")
    url = url or row.get("share_link")
    return url if url and len(url) <= 255 else None

def to_requirements(row):
    desc = row.get("description") or ""
    bullets = [line.strip() for line in desc.splitlines() if line.strip()]
    return json.dumps(bullets, ensure_ascii=False)

rows = [
    (
        row.get("title"),
        row.get("company_name"),
        to_requirements(row),
        get_url(row),
    )
    for row in data
]

sql = """
INSERT INTO Jobs (job_title, company, requirements, skills, source_url)
VALUES (%s, %s, %s, NULL, %s)
ON DUPLICATE KEY UPDATE
    job_title = VALUES(job_title),
    company = VALUES(company),
    requirements = VALUES(requirements)
"""

conn = mysql.connector.connect(
    host=os.getenv("DB_HOST", "localhost"),
    port=int(os.getenv("DB_PORT", "3306")),
    user=os.getenv("DB_USER", "fyp_user"),
    password=os.getenv("DB_PASSWORD", "userpassword"),
    database=os.getenv("DB_NAME", "fyp_career_db"),
    charset="utf8mb4",
)
cursor = conn.cursor()

try:
    cursor.executemany(sql, rows)
    conn.commit()
    print(f"Imported {len(rows)} jobs")
except Exception as e:
    conn.rollback()
    print(e)
    raise
finally:
    cursor.close()
    conn.close()
