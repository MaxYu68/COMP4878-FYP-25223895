# FYP - AI-Driven Career Development Platform

**Student**: Yu Chun Yat (25223895)

**Project Topic**: An AI-Driven Career Development Platform for Personalized Skill Gap Analysis and Path Optimization

---

## Project Overview

This is my Final Year Project at HKBU. The platform helps job seekers find their skill gaps for a selected Hong Kong IT job and recommends open-source projects so they can learn by doing (Project-Based Learning).

Traditional Applicant Tracking Systems (ATS) rely on keyword matching and often misjudge qualified candidates. This project extracts skills with a fine-tuned NER model, normalises them with GitHub topics, and matches them semantically with Sentence-BERT.

### Pipeline

```text
Offline (when new jobs are imported)
  Job requirements ─► Skill extraction (fine-tuned JobBERT NER)
                   ─► Skill normalisation (GitHub topics) ─► Skills / Job_skills tables
  Skills with a GitHub topic ─► GitHub Search API ─► Repos / Skill_repos tables (cache)

Online (per request)
  Resume text ─► Skill extraction + normalisation
              ─► Hybrid matching against the job's stored skills
                 (exact match → SBERT bge-base-en-v1.5, threshold 0.6)
              ─► Matched skills / Missing skills / Match rate
  Missing skills ─► Learning path
                    (gaps ranked by demand in the 20 most similar jobs,
                     repos ranked by gaps covered + stars)
                 ─► LLM advice (Ollama, with a rule-based check for unknown skills)
```

---

## Tech Stack

* **Frontend**: Flutter (Web / Android / iOS)
* **Backend**: Python (Flask API)
* **Database**: MySQL 8.0 (Docker)
* **Skill extraction**: NER model fine-tuned from `jjzha/jobbert-base-cased` on relabelled SkillSpan data
* **Skill normalisation**: GitHub topics (aliases built from `github/explore`)
* **Semantic matching**: Sentence-BERT (`BAAI/bge-base-en-v1.5`)
* **Learning path**: GitHub REST API (Search repositories)
* **LLM**: Ollama (LFM2.5)
* **Job data**: SerpApi Google Jobs API (Hong Kong IT postings)

---

## Repository Structure

```text
COMP4878-FYP-25223895/
├── backend/
│   ├── app.py                  # Flask API (/jobs, /match, /advice, /learning-path)
│   ├── pipeline.py             # Matching pipeline (job skills from DB, resume extracted online)
│   ├── skill_extractor.py      # NER skill extraction and chunking (512-token limit)
│   ├── skill_normalizer.py     # GitHub topic normalisation and compound splitting
│   ├── skill_matcher.py        # Hybrid exact + SBERT matching
│   ├── extract_job_skills.py   # Offline: job requirements -> Skills / Job_skills
│   ├── build_repo_cache.py     # Offline: GitHub search -> Repos / Skill_repos
│   ├── learning_path.py        # Gap ranking and repo recommendation
│   ├── llm_service.py          # Ollama advice generation
│   ├── db.py                   # MySQL connection
│   ├── github_topics.json      # GitHub topic vocabulary and aliases
│   ├── baselines/              # Old WikiNEuRal + ESCO pipeline, kept for comparison
│   ├── models/                 # Local models (not in Git, see "Models")
│   └── requirements.txt
├── database/
│   ├── schema.sql              # Table definitions
│   └── fyp_dump.sql            # Jobs, skills and repo cache, imported automatically
├── jobs/
│   ├── google_jobs.py          # Collects IT job postings via SerpApi -> jobs.json
│   ├── import_jobs.py          # Imports jobs.json into MySQL and extracts their skills
│   └── check_jobs.py           # Lists jobs with no or few extracted skills
├── frontend/lib/
│   ├── main.dart
│   ├── config.dart             # API base URL
│   ├── pages/                  # jobs_page.dart, result_page.dart
│   ├── services/               # api_service.dart
│   ├── widgets/                # job_card.dart, skill_section.dart
│   └── utils/                  # url_utils.dart
├── docker-compose.yaml         # MySQL container configuration
└── README.md
```

### Database Tables

| Table | Purpose |
|---|---|
| Jobs | Job postings (title, company, requirements, source URL) |
| Skills | Normalised skills and their GitHub topic |
| Job_skills | Skills extracted from each job |
| Repos | Cached GitHub repositories |
| Skill_repos | Repositories found for each skill |
| Users / User_skills | Reserved for saved resumes (not used yet) |

---

## Prerequisites

- Docker Desktop or OrbStack
- Python 3.12 or above (developed with Python 3.14)
- Flutter SDK
- Ollama, with the LFM2.5 model pulled
- A GitHub personal access token (no scopes needed), only for rebuilding the repo cache
- Around 2 GB of free disk space for the models

---

## Models

| Folder in `backend/models/` | How to get it |
|---|---|
| `jobbert-skill-ner` | Fine-tuned model, not stored in Git. Download: https://drive.google.com/file/d/1lyE26_SxPxFRK5tSkH8E6OTXFWwCSd5Z/view?usp=sharing |
| `bge-base-en-v1.5` | Downloaded automatically from Hugging Face on first run |

---

## Environment Variables

Create `.env` in the repository root:

```bash
DB_HOST=localhost
DB_PORT=3306
DB_USER=fyp_user
DB_PASSWORD=userpassword
DB_NAME=fyp_career_db
OLLAMA_URL=http://localhost:11434/api/chat
OLLAMA_MODEL=lfm2.5:8b
GITHUB_TOKEN=          # only for build_repo_cache.py
SERPAPI_API_KEY=       # only for google_jobs.py
```

---

## How to Run the Project

### 1. Start the database

```bash
docker compose up -d
```

This creates the MySQL container, runs `schema.sql` and imports `fyp_dump.sql`, which already contains the jobs, extracted skills and repo cache.

To rebuild the database from scratch (this deletes all data):

```bash
docker compose down -v
docker compose up -d
```

### 2. Set up Python

```bash
python3 -m venv venv
source venv/bin/activate    # Windows: venv\Scripts\activate
pip install -r backend/requirements.txt
```

### 3. Start Ollama

```bash
ollama serve    # skip if the Ollama app is already running
```

### 4. Run the Flask API

```bash
python backend/app.py      # http://127.0.0.1:5000
```

### 5. Run the Flutter frontend

```bash
cd frontend
flutter pub get
flutter run -d chrome
```

---

## Updating the Data (optional)

```bash
python jobs/google_jobs.py            # collect new postings -> jobs.json
python jobs/import_jobs.py            # import + extract skills for new jobs
python jobs/check_jobs.py jobs/jobs.json   # check jobs with no / few skills
python backend/build_repo_cache.py    # search GitHub for new skills (--days 30)
```

The scripts are incremental: only new jobs and new skills are processed.

---

## Using the App

1. Select a job from the list. Use the search box to filter by title or company.
2. Click the open-link icon to view the original posting.
3. Enter your skills or resume text, separated by commas or new lines (e.g. `Python, Docker, SQL`), or click **Load sample resume**.
4. Click **Match** to see the match rate, matched skills and missing skills.
5. The result page then loads the AI advice and the learning path: recommended repositories for each missing skill, repositories covering several gaps, and skills with no learning resource.

---

## Development Plan

* **Sep 2026**: System architecture, Docker MySQL setup, 1st Progress Report.
* **Oct 2026**: Collect job postings into MySQL, test Sentence-BERT embeddings. (SerpApi replaced the JobsDB crawler)
* **Nov 2026**: Semantic matching engine, frontend redesign.
* **Dec 2026**: Fine-tuned NER and GitHub topic normalisation, skill gap analysis, LLM integration, learning path prototype.
* **Jan 2027**: LLM repo difficulty rating, system integration testing, 2nd Progress Report, Mid-Point Demo.
* **Feb 2027**: Evaluation on a hand-labelled HK test set, performance testing, bug fixes.
* **Mar 2027**: Optimisation, user survey, final report draft.
* **Apr 2027**: Final report, demo video and presentation.
