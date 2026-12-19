import argparse
import json
import os
import time

import requests

from db import get_connection

# Repos whose name or description contains any of these are tutorials /
# curated lists rather than practical projects, so they are filtered out.
EXCLUDE_KEYWORDS = ("awesome", "interview", "roadmap", "cheatsheet")

GITHUB_SEARCH_URL = "https://api.github.com/search/repositories"
PER_PAGE = 10
REQUEST_TIMEOUT = 30

_next_request_at = 0.0


def _wait_for_rate_limit():
    global _next_request_at
    delay = _next_request_at - time.time()
    if delay > 0:
        print(f"Rate limit reached; sleeping {int(delay)}s...")
        time.sleep(delay)


def _note_rate_limit(response):
    global _next_request_at
    remaining = response.headers.get("X-RateLimit-Remaining")
    reset = response.headers.get("X-RateLimit-Reset")
    if remaining is None or reset is None:
        return
    try:
        remaining = int(remaining)
        reset = int(reset)
    except ValueError:
        return
    if remaining <= 0:
        _next_request_at = max(_next_request_at, reset + 2)


def _is_excluded(repo):
    text = f"{repo.get('full_name') or ''} {repo.get('description') or ''}".lower()
    return any(keyword in text for keyword in EXCLUDE_KEYWORDS)


def search_repositories(topic_slug, token):
    params = {
        "q": f"topic:{topic_slug} stars:>=50 archived:false fork:false",
        "sort": "stars",
        "order": "desc",
        "per_page": PER_PAGE,
    }
    headers = {
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
        "Authorization": f"Bearer {token}",
    }

    for _ in range(3):
        _wait_for_rate_limit()
        response = requests.get(
            GITHUB_SEARCH_URL,
            params=params,
            headers=headers,
            timeout=REQUEST_TIMEOUT,
        )
        _note_rate_limit(response)

        if response.status_code in (403, 429):
            remaining = response.headers.get("X-RateLimit-Remaining")
            if remaining == "0" or "rate limit" in response.text.lower():
                continue
        response.raise_for_status()
        return response.json().get("items", [])

    raise RuntimeError("GitHub rate limit did not reset after retries")


def load_skills(conn, days):
    cursor = conn.cursor(dictionary=True)
    cursor.execute(
        """
        SELECT skill_id, standard_name, topic_slug
        FROM Skills
        WHERE topic_slug IS NOT NULL
          AND (
              repos_fetched_at IS NULL
              OR repos_fetched_at < NOW() - INTERVAL %s DAY
          )
        ORDER BY skill_id
        """,
        (days,),
    )
    return cursor.fetchall()


def store_repos(conn, skill_id, repos):
    cursor = conn.cursor()
    stored = 0
    for rank, repo in enumerate(repos, start=1):
        repo_id = repo.get("id")
        full_name = repo.get("full_name")
        url = repo.get("html_url")
        if not repo_id or not full_name or not url:
            continue

        cursor.execute(
            """
            INSERT INTO Repos
                (repo_id, full_name, url, stars, description, topics, fetched_at)
            VALUES (%s, %s, %s, %s, %s, %s, NOW())
            ON DUPLICATE KEY UPDATE
                full_name = VALUES(full_name),
                url = VALUES(url),
                stars = VALUES(stars),
                description = VALUES(description),
                topics = VALUES(topics),
                fetched_at = NOW()
            """,
            (
                repo_id,
                full_name,
                url,
                int(repo.get("stargazers_count") or 0),
                repo.get("description"),
                json.dumps(repo.get("topics") or []),
            ),
        )
        cursor.execute(
            """
            INSERT INTO Skill_repos (skill_id, repo_id, search_rank)
            VALUES (%s, %s, %s)
            ON DUPLICATE KEY UPDATE search_rank = VALUES(search_rank)
            """,
            (skill_id, repo_id, rank),
        )
        stored += 1

    cursor.execute(
        "UPDATE Skills SET repos_fetched_at = NOW() WHERE skill_id = %s",
        (skill_id,),
    )
    return stored


def build_cache(days):
    token = os.getenv("GITHUB_TOKEN")
    if not token:
        raise SystemExit(
            "GITHUB_TOKEN is missing. Add it to .env before running this script."
        )

    conn = get_connection()
    try:
        skills = load_skills(conn, days)
        if not skills:
            print("No skills need a repo cache refresh.")
            return

        searched = 0
        no_result = 0
        repo_ids = set()

        print(f"Found {len(skills)} skill(s) needing a repo cache refresh.")
        for index, skill in enumerate(skills, start=1):
            skill_id = skill["skill_id"]
            slug = skill["topic_slug"]
            try:
                items = search_repositories(slug, token)
                filtered = [repo for repo in items if not _is_excluded(repo)]
                stored = store_repos(conn, skill_id, filtered)
                conn.commit()
                searched += 1
                repo_ids.update(
                    repo["id"] for repo in filtered if repo.get("id")
                )
                if not filtered:
                    no_result += 1
                print(
                    f"[{index}/{len(skills)}] {skill['standard_name']} "
                    f"({slug}): {len(filtered)} repo(s), stored={stored}"
                )
            except Exception as exc:
                conn.rollback()
                print(
                    f"[{index}/{len(skills)}] {skill['standard_name']} "
                    f"({slug}) skipped: {exc}"
                )

        print(f"Searched {searched} skill(s).")
        print(f"Skills with no results: {no_result}")
        print(f"Unique repositories written: {len(repo_ids)}")
    finally:
        conn.close()


def main():
    parser = argparse.ArgumentParser(
        description="Refresh cached GitHub repositories for skills."
    )
    parser.add_argument(
        "--days",
        type=int,
        default=30,
        help="Refresh skills whose cache is older than this many days (default: 30)",
    )
    args = parser.parse_args()
    build_cache(args.days)


if __name__ == "__main__":
    main()
