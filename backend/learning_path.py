import json
import math
from collections import defaultdict

from db import get_connection

K_SIMILAR_JOBS = 20
STAR_WEIGHT = 0.2
TOP_REPOS = 3


def _clean_missing_skills(values):
    result = []
    seen = set()
    for value in values or []:
        if isinstance(value, dict):
            value = (
                value.get("jd_requirement")
                or value.get("standard_name")
                or value.get("skill")
            )
        if not isinstance(value, str):
            continue
        value = value.strip()
        if value and value.casefold() not in seen:
            seen.add(value.casefold())
            result.append(value)
    return result


def _jaccard(left, right):
    if not left and not right:
        return 0.0
    union = left | right
    if not union:
        return 0.0
    return len(left & right) / len(union)


def _load_job_skill_sets(cursor):
    cursor.execute(
        """
        SELECT js.job_id, s.standard_name
        FROM Job_skills js
        JOIN Skills s ON s.skill_id = js.skill_id
        ORDER BY js.job_id, s.skill_id
        """
    )
    job_skills = defaultdict(set)
    for row in cursor.fetchall():
        job_skills[row["job_id"]].add(row["standard_name"])
    return job_skills


def _parse_topics(value):
    if value is None:
        return []
    if isinstance(value, str):
        try:
            value = json.loads(value)
        except (TypeError, ValueError):
            return []
    if not isinstance(value, list):
        return []
    return [str(topic).lower() for topic in value if topic]


def _composite(repo):
    stars = repo["stars"] or 0
    star_score = STAR_WEIGHT * math.log10(stars) if stars > 0 else 0.0
    return len(repo["covers"]) + star_score


def _repo_json(repo):
    return {
        "name": repo["full_name"],
        "stars": repo["stars"],
        "url": repo["url"],
    }


def _repo_sort_key(repo):
    return (
        -_composite(repo),
        -len(repo["covers"]),
        -repo["stars"],
        repo["full_name"].lower(),
    )


def build_learning_path(job_id, missing_skills):
    missing_skills = _clean_missing_skills(missing_skills)
    conn = get_connection()
    try:
        cursor = conn.cursor(dictionary=True)
        cursor.execute(
            "SELECT job_id, job_title FROM Jobs WHERE job_id = %s",
            (job_id,),
        )
        job = cursor.fetchone()
        if job is None:
            raise ValueError(f"job_id {job_id} not found")

        job_skills = _load_job_skill_sets(cursor)
        target_skills = job_skills.get(job_id, set())

        similar = []
        for other_id, skills in job_skills.items():
            if other_id == job_id or not skills:
                continue
            similar.append((_jaccard(target_skills, skills), other_id))
        similar.sort(key=lambda item: (-item[0], item[1]))
        top_similar = similar[:K_SIMILAR_JOBS]

        demand = {}
        weight = {}
        for skill in missing_skills:
            demand[skill] = sum(
                1
                for _, other_id in top_similar
                if skill in job_skills[other_id]
            )
            weight[skill] = sum(
                similarity
                for similarity, other_id in top_similar
                if skill in job_skills[other_id]
            )
        ordered = sorted(
            missing_skills,
            key=lambda skill: (
                -demand[skill],
                -weight[skill],
                skill.casefold(),
            ),
        )

        skill_info = {}
        if missing_skills:
            placeholders = ",".join(["%s"] * len(missing_skills))
            cursor.execute(
                f"""
                SELECT skill_id, standard_name, topic_slug
                FROM Skills
                WHERE standard_name IN ({placeholders})
                """,
                missing_skills,
            )
            for row in cursor.fetchall():
                skill_info[row["standard_name"].casefold()] = row

        missing_by_topic = defaultdict(set)
        for skill in missing_skills:
            info = skill_info.get(skill.casefold())
            if info and info["topic_slug"]:
                missing_by_topic[info["topic_slug"].lower()].add(skill)

        skill_ids = [row["skill_id"] for row in skill_info.values()]
        pool = {}
        linked = defaultdict(set)
        if skill_ids:
            placeholders = ",".join(["%s"] * len(skill_ids))
            cursor.execute(
                f"""
                SELECT sr.skill_id, r.repo_id, r.full_name, r.url,
                       r.stars, r.topics
                FROM Skill_repos sr
                JOIN Repos r ON r.repo_id = sr.repo_id
                WHERE sr.skill_id IN ({placeholders})
                ORDER BY r.stars DESC, r.full_name
                """,
                skill_ids,
            )
            for row in cursor.fetchall():
                repo = pool.get(row["repo_id"])
                if repo is None:
                    repo = {
                        "repo_id": row["repo_id"],
                        "full_name": row["full_name"],
                        "url": row["url"],
                        "stars": int(row["stars"] or 0),
                        "topics": set(_parse_topics(row["topics"])),
                        "covers": set(),
                    }
                    pool[row["repo_id"]] = repo
                    for topic in repo["topics"]:
                        repo["covers"].update(missing_by_topic.get(topic, set()))
                linked[row["skill_id"]].add(row["repo_id"])

        path = []
        no_resource = []
        for skill in ordered:
            info = skill_info.get(skill.casefold())
            repo_ids = linked.get(info["skill_id"], set()) if info else set()
            if not info or not info["topic_slug"] or not repo_ids:
                no_resource.append(skill)
            repos = sorted(
                (pool[repo_id] for repo_id in repo_ids),
                key=_repo_sort_key,
            )[:TOP_REPOS]
            path.append(
                {
                    "skill": skill,
                    "demand": demand[skill],
                    "repos": [_repo_json(repo) for repo in repos],
                }
            )

        cross_skill = sorted(
            (repo for repo in pool.values() if len(repo["covers"]) >= 2),
            key=_repo_sort_key,
        )[:TOP_REPOS]

        print(f"Target job {job_id}: {job['job_title']}")
        print(
            f"Similar jobs used: {len(top_similar)} "
            f"(of {len(similar)} candidates)"
        )
        print(
            "Demand order: "
            + ", ".join(f"{item['skill']}={item['demand']}" for item in path)
        )
        print(f"Repo pool: {len(pool)}; cross-skill repos: {len(cross_skill)}")
        print(f"No resource: {', '.join(no_resource) or 'none'}")

        return {
            "path": path,
            "cross_skill": [_repo_json(repo) for repo in cross_skill],
            "no_resource": no_resource,
        }
    finally:
        conn.close()
