import os
import json

import mysql.connector
from dotenv import load_dotenv
from flask import Flask, jsonify, request
from flask_cors import CORS
from llm_service import advise
from pipeline import run_pipeline

load_dotenv()

app = Flask(__name__)
CORS(app)

DB_CONFIG = {
    "host": os.getenv("DB_HOST", "localhost"),
    "port": int(os.getenv("DB_PORT", "3306")),
    "user": os.getenv("DB_USER", "fyp_user"),
    "password": os.getenv("DB_PASSWORD", "userpassword"),
    "database": os.getenv("DB_NAME", "fyp_career_db"),
}

def get_job(job_id):
    conn = mysql.connector.connect(**DB_CONFIG)
    try:
        cursor = conn.cursor(dictionary=True)
        cursor.execute(
            "SELECT job_id, job_title, company, requirements, source_url FROM Jobs WHERE job_id = %s",
            (job_id,),
        )
        return cursor.fetchone()
    finally:
        conn.close()

@app.route("/jobs", methods=["GET"])
def list_jobs():
    conn = mysql.connector.connect(**DB_CONFIG)
    try:
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT job_id, job_title, company, source_url FROM Jobs ORDER BY job_id")
        return jsonify(cursor.fetchall())
    except mysql.connector.Error as e:
        return jsonify({"error": f"database error: {e}"}), 500
    finally:
        conn.close()


@app.route("/match", methods=["POST"])
def match():
    data = request.get_json(silent=True) or {}

    #input validation
    resume_text = (data.get("resume_text") or "").strip()
    if not resume_text:
        return jsonify({"error": "resume_text is required"}), 400
    try:
        job_id = int(data.get("job_id"))
    except (TypeError, ValueError):
        return jsonify({"error": "job_id must be an integer"}), 400

    #get job from database
    try:
        job = get_job(job_id)
    except mysql.connector.Error as e:
        return jsonify({"error": f"database error: {e}"}), 500
    if job is None:
        return jsonify({"error": f"job_id {job_id} not found"}), 404

    bullets = job["requirements"]
    if isinstance(bullets, str):
        bullets = json.loads(bullets)
    bullets = bullets or []

    matched_skills, missing_skills = run_pipeline(bullets, resume_text)

    total = len(matched_skills) + len(missing_skills)
    return jsonify({
        "job": {
            "job_id": job["job_id"],
            "job_title": job["job_title"],
            "company": job["company"],
            "source_url": job["source_url"],
        },
        "matched_skills": matched_skills,
        "missing_skills": missing_skills,
        "match_rate": round(len(matched_skills) / total, 4) if total else None,
    }), 200

@app.route("/advice", methods=["POST"])
def advice():
    d = request.get_json(silent=True) or {}
    return jsonify({"advice": advise(d.get("job_title", ""), d.get("matched_skills", []), d.get("missing_skills", []))})

if __name__ == '__main__':
    app.run(debug=True, port=5000, use_reloader=False)