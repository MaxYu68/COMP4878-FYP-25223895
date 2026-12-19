import json
import os
import sys

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BACKEND_DIR = os.path.join(BASE_DIR, "backend")
sys.path.insert(0, BACKEND_DIR)

from db import get_connection
from extract_job_skills import process_jobs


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


def load_rows():
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "jobs.json")
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)

    return [
        (
            row.get("title"),
            row.get("company_name"),
            to_requirements(row),
            get_url(row),
        )
        for row in data
    ]


def import_jobs():
    rows = load_rows()
    sql = """
    INSERT INTO Jobs (job_title, company, requirements, source_url)
    VALUES (%s, %s, %s, %s)
    ON DUPLICATE KEY UPDATE
        job_title = VALUES(job_title),
        company = VALUES(company),
        requirements = VALUES(requirements)
    """

    conn = get_connection()
    cursor = conn.cursor()
    try:
        cursor.executemany(sql, rows)
        conn.commit()
        print(f"Imported {len(rows)} jobs")
        return len(rows)
    except Exception as e:
        conn.rollback()
        print(e)
        raise
    finally:
        cursor.close()
        conn.close()


if __name__ == "__main__":
    import_jobs()
    process_jobs()
