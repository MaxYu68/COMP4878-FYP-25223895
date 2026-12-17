#python check_jobs.py jobs.json

import argparse, json

from backend.skill_extractor import extract_skills
from backend.skill_normalizer import normalize_skill, split_compound

ap = argparse.ArgumentParser()
ap.add_argument("path")
a = ap.parse_args()

jobs = json.load(open(a.path, encoding="utf-8"))
rows, miss = [], 0
for i, j in enumerate(jobs):
    text = j.get("requirements") or ""
    skills = [normalize_skill(p) for s in extract_skills(text) for p in split_compound(s)]
    skills = list(dict.fromkeys(skills))

    rows.append({"i": i, "title": j.get("job_title"), "company": j.get("company"), "n_skills": len(skills), "skills": skills})

for r in rows:
    if r["n_skills"] == 0:
        miss = miss + 1
        print(f"{r['i']:4d} {r['title'][:40]:40s} {r['company'][:30]:30s} {', '.join(r['skills'])}")

print(miss, "jobs with no skills")
print(len(rows), "total jobs")
print(miss/len(rows), "jobs with no skills")