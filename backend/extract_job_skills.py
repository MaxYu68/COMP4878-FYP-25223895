import argparse
import json
from collections import OrderedDict

from db import get_connection
from skill_extractor import extract_skills
from skill_normalizer import get_topic, normalize_skill, split_compound


def parse_requirements(value):
    if value is None:
        return []
    if isinstance(value, str):
        try:
            value = json.loads(value)
        except (TypeError, ValueError):
            return [value] if value.strip() else []
    if isinstance(value, list):
        return [str(item).strip() for item in value if str(item).strip()]
    if isinstance(value, str):
        return [value.strip()] if value.strip() else []
    return [str(value).strip()]


def normalize_job_skills(raw_skills):
    """Return ordered (standard_name, raw_text, topic_slug) tuples."""
    skills = OrderedDict()
    for raw in raw_skills:
        raw = (raw or "").strip()
        if not raw:
            continue
        for part in split_compound(raw):
            standard = normalize_skill(part)
            if not standard:
                continue
            standard = standard.strip()[:100]
            key = standard.casefold()
            if standard and key not in skills:
                skills[key] = (standard, raw[:255], get_topic(part))
    return list(skills.values())


def job_skill_names(cursor, job_id):
    cursor.execute(
        """
        SELECT s.standard_name
        FROM Job_skills js
        JOIN Skills s ON s.skill_id = js.skill_id
        WHERE js.job_id = %s
        ORDER BY s.skill_id
        """,
        (job_id,),
    )
    return [row[0] for row in cursor.fetchall()]


def extract_and_store_job_skills(conn, job_id, requirements):
    """Extract, normalize and write one job. Caller owns the transaction."""
    raw_skills = extract_skills(requirements)
    items = normalize_job_skills(raw_skills)
    if not items:
        return [], 0

    cursor = conn.cursor(dictionary=True)
    names = [item[0] for item in items]
    placeholders = ",".join(["%s"] * len(names))
    cursor.execute(
        f"SELECT standard_name FROM Skills WHERE standard_name IN ({placeholders})",
        names,
    )
    existing = {row["standard_name"].casefold() for row in cursor.fetchall()}

    for standard, raw_text, topic_slug in items:
        cursor.execute(
            """
            INSERT INTO Skills (standard_name, topic_slug)
            VALUES (%s, %s)
            ON DUPLICATE KEY UPDATE
                topic_slug = COALESCE(VALUES(topic_slug), topic_slug)
            """,
            (standard, topic_slug),
        )

    cursor.execute(
        f"SELECT skill_id, standard_name FROM Skills WHERE standard_name IN ({placeholders})",
        names,
    )
    skill_ids = {
        row["standard_name"].casefold(): row["skill_id"]
        for row in cursor.fetchall()
    }

    for standard, raw_text, _ in items:
        skill_id = skill_ids.get(standard.casefold())
        if skill_id is None:
            continue
        cursor.execute(
            """
            INSERT INTO Job_skills (job_id, skill_id, raw_text)
            VALUES (%s, %s, %s)
            ON DUPLICATE KEY UPDATE raw_text = VALUES(raw_text)
            """,
            (job_id, skill_id, raw_text),
        )

    return names, len({name.casefold() for name in names} - existing)


def ensure_job_skills(job_id, requirements):
    """Read Job_skills, or extract and persist them if missing."""
    conn = get_connection()
    try:
        cursor = conn.cursor()
        names = job_skill_names(cursor, job_id)
        if names:
            return names

        names, _ = extract_and_store_job_skills(conn, job_id, requirements)
        conn.commit()
        return names
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def fetch_jobs_without_skills(conn, job_ids=None):
    query = """
        SELECT j.job_id, j.job_title, j.requirements
        FROM Jobs j
        WHERE NOT EXISTS (
            SELECT 1 FROM Job_skills js WHERE js.job_id = j.job_id
        )
    """
    params = []
    if job_ids:
        placeholders = ",".join(["%s"] * len(job_ids))
        query += f" AND j.job_id IN ({placeholders})"
        params.extend(job_ids)
    query += " ORDER BY j.job_id"

    cursor = conn.cursor(dictionary=True)
    cursor.execute(query, params)
    return cursor.fetchall()


def requirements_size(requirements):
    if isinstance(requirements, str):
        return len(requirements)
    return len(json.dumps(requirements or [], ensure_ascii=False))


def process_jobs(job_ids=None):
    conn = get_connection()
    try:
        jobs = fetch_jobs_without_skills(conn, job_ids)
        if not jobs:
            print("No jobs need skill extraction.")
            return {
                "jobs": 0,
                "new_skills": 0,
                "zero_skill_jobs": [],
            }

        total = len(jobs)
        processed = 0
        new_skills = 0
        zero_skill_jobs = []

        print(f"Found {total} job(s) without Job_skills.")
        for index, job in enumerate(jobs, start=1):
            job_id = job["job_id"]
            requirements = parse_requirements(job["requirements"])
            try:
                names, added = extract_and_store_job_skills(
                    conn, job_id, requirements
                )
                conn.commit()
                processed += 1
                new_skills += added
                print(
                    f"[{index}/{total}] job {job_id}: "
                    f"{len(names)} skills ({added} new)"
                )
                if not names:
                    zero_skill_jobs.append(
                        (
                            job_id,
                            job["job_title"] or "",
                            requirements_size(job["requirements"]),
                        )
                    )
            except Exception as exc:
                conn.rollback()
                print(f"[{index}/{total}] job {job_id} failed: {exc}")

        print(f"Processed {processed} job(s).")
        print(f"Added {new_skills} new skill(s).")
        print(f"Jobs with 0 skills: {len(zero_skill_jobs)}")
        for job_id, title, size in zero_skill_jobs:
            print(f"  job_id={job_id} | {title} | requirements={size} chars")

        return {
            "jobs": processed,
            "new_skills": new_skills,
            "zero_skill_jobs": zero_skill_jobs,
        }
    finally:
        conn.close()


def main():
    parser = argparse.ArgumentParser(
        description="Extract job skills into Skills and Job_skills."
    )
    parser.add_argument(
        "--job-ids",
        help="Optional comma-separated job IDs, e.g. --job-ids 1,2,3",
    )
    args = parser.parse_args()

    job_ids = None
    if args.job_ids:
        try:
            job_ids = [int(value.strip()) for value in args.job_ids.split(",") if value.strip()]
        except ValueError as exc:
            parser.error(f"invalid --job-ids: {exc}")

    process_jobs(job_ids)


if __name__ == "__main__":
    main()
