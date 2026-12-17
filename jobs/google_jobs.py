import json
import os

import serpapi
from dotenv import load_dotenv

load_dotenv()
client = serpapi.Client(api_key=os.getenv("SERPAPI_API_KEY"))

KEYWORDS = ["Frontend Developer", "Backend Developer", "Mobile Developer"] #"Software Engineer", "Developer", "Programmer"
MAX_PAGES = 3

all_jobs, seen, searches_used = [], set(), 0

for keyword in KEYWORDS:
    first_page = client.search({
        "engine": "google_jobs",
        "q": keyword,
        "location": "Hong Kong",
        "google_domain": "google.com",
        "hl": "en",
        "gl": "hk",
    })

    for page in first_page.yield_pages(max_pages=MAX_PAGES):
        searches_used += 1
        if "error" in page:
            print(f"[{keyword}] {page['error']}")
            break

        for job in page.get("jobs_results", []):
            if job.get("job_id") in seen:
                continue
            seen.add(job.get("job_id"))
            job["search_keyword"] = keyword
            all_jobs.append(job)

with open("jobs.json", "w", encoding="utf-8") as f:
    json.dump(all_jobs, f, ensure_ascii=False, indent=2)
