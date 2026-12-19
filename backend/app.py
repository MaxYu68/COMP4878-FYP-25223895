import json
import re

import mysql.connector
from flask import Flask, jsonify, request
from flask_cors import CORS

from db import get_connection
from learning_path import build_learning_path
from llm_service import MIN_WORDS, advise, fallback_advice
from pipeline import run_pipeline

app = Flask(__name__)
CORS(app)


def get_job(job_id):
    conn = get_connection()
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
    conn = get_connection()
    try:
        cursor = conn.cursor(dictionary=True)
        cursor.execute(
            "SELECT job_id, job_title, company, source_url FROM Jobs ORDER BY job_id"
        )
        return jsonify(cursor.fetchall())
    except mysql.connector.Error as e:
        return jsonify({"error": f"database error: {e}"}), 500
    finally:
        conn.close()


@app.route("/match", methods=["POST"])
def match():
    data = request.get_json(silent=True) or {}

    # input validation
    resume_text = (data.get("resume_text") or "").strip()
    if not resume_text:
        return jsonify({"error": "resume_text is required"}), 400
    try:
        job_id = int(data.get("job_id"))
    except (TypeError, ValueError):
        return jsonify({"error": "job_id must be an integer"}), 400

    # get job from database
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

    matched_skills, missing_skills = run_pipeline(job_id, bullets, resume_text)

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


def _clean_skill_names(values):
    names = []
    for value in values or []:
        if isinstance(value, dict):
            value = (
                value.get("jd_requirement")
                or value.get("standard_name")
                or value.get("skill")
            )
        if isinstance(value, str):
            value = value.strip()
            if value:
                names.append(value)
    return names


def _skill_vocabulary():
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT standard_name FROM Skills")
        return [row[0] for row in cursor.fetchall() if row[0]]
    finally:
        conn.close()


def _unknown_skill_pattern(vocabulary, allowed):
    unknown = sorted(
        {name for name in vocabulary if name.casefold() not in allowed},
        key=len,
        reverse=True,
    )
    if not unknown:
        return None
    alternatives = "|".join(
        re.escape(name).replace(r"\ ", r"\s+") for name in unknown
    )
    return re.compile(
        r"(?<![A-Za-z0-9+#.])(" + alternatives + r")(?![A-Za-z0-9+#.])",
        re.IGNORECASE,
    )


def _strip_unknown_sentences(text, pattern):
    kept_lines = []
    removed = False
    for line in text.splitlines():
        line = line.strip()
        if not line:
            continue
        sentences = re.split(r"(?<=[.!?。！？])\s+", line)
        kept = []
        for sentence in sentences:
            if pattern is not None and pattern.search(sentence):
                removed = True
                continue
            if sentence.strip():
                kept.append(sentence.strip())
        if kept:
            kept_lines.append(" ".join(kept))
    return "\n".join(kept_lines).strip(), removed


@app.route("/advice", methods=["POST"])
def advice():
    d = request.get_json(silent=True) or {}
    job_title = d.get("job_title", "")
    matched = _clean_skill_names(d.get("matched_skills", []))
    missing = _clean_skill_names(d.get("missing_skills", []))

    text = advise(job_title, matched, missing)
    if not text:
        return jsonify({
            "advice": fallback_advice(job_title, matched, missing),
            "verified": False,
        })

    try:
        allowed = {name.casefold() for name in matched + missing}
        pattern = _unknown_skill_pattern(_skill_vocabulary(), allowed)
        cleaned, removed = _strip_unknown_sentences(text, pattern)
        verified = not removed
        if removed and (not cleaned or len(cleaned.split()) < MIN_WORDS):
            return jsonify({
                "advice": fallback_advice(job_title, matched, missing),
                "verified": False,
            })
        return jsonify({"advice": cleaned, "verified": verified})
    except mysql.connector.Error as e:
        print("Advice verification DB error:", e)
        return jsonify({"advice": text, "verified": False})


@app.route("/learning-path", methods=["POST"])
def learning_path():
    data = request.get_json(silent=True) or {}
    try:
        job_id = int(data.get("job_id"))
    except (TypeError, ValueError):
        return jsonify({"error": "job_id must be an integer"}), 400

    missing_skills = data.get("missing_skills", [])
    if not isinstance(missing_skills, list):
        return jsonify({"error": "missing_skills must be a list"}), 400

    try:
        result = build_learning_path(job_id, missing_skills)
    except ValueError as e:
        return jsonify({"error": str(e)}), 404
    except mysql.connector.Error as e:
        return jsonify({"error": f"database error: {e}"}), 500

    return jsonify(result), 200


if __name__ == "__main__":
    app.run(debug=True, port=5000, use_reloader=False)
