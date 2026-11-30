# FYP - AI-Driven Career Development Platform

**Student**: Yu Chun Yat (25223895)

**Project Topic**: An AI-Driven Career Development Platform for Personalized Skill Gap Analysis and Path Optimization

---

## 📌 Project Overview

This is my Final Year Project at HKBU. The goal of this platform is to help job seekers analyze their skill gaps and recommend practical learning paths.

Traditional Applicant Tracking Systems (ATS) use simple keyword matching, which often misjudges qualified candidates. This project addresses this problem by using **Sentence-BERT** for semantic matching between resumes and job postings. It also uses the **GitHub REST API** to recommend relevant open-source projects so users can learn by doing (Project-Based Learning).

### Pipeline

```text
Resume text + Job requirements
        │
        ▼
Skill extraction (WikiNEuRal NER, chunked to fit the 512-token limit)
        │
        ▼
Skill normalisation (ESCO taxonomy)
        │
        ▼
Hybrid matching (exact match → SBERT bge-base-en-v1.5, threshold 0.6)
        │
        ▼
Matched skills / Missing skills / Match rate
```

---

## 🛠 Tech Stack

* **Frontend**: Flutter (Web / Android / IOS)

* **Backend**: Python (Flask API)

* **Database**: MySQL 8.0 (Docker)

* **Skill extraction**: `Babelscape/wikineural-multilingual-ner`

* **Skill normalisation**: ESCO skills taxonomy

* **Semanctic matching**: Sentence-BERT (`BAAI/bge-base-en-v1.5`)

* **LLM**: Ollama (LFM2.5)

---

## 📁 Repository Structure

```text
COMP4878-FYP-25223895/
├── backend/
│   ├── app.py               # Flask API (GET /jobs, POST /match)
│   ├── pipeline.py          # End-to-end matching pipeline
│   ├── ner_service.py       # NER skill extraction and chunking
│   ├── dict_service.py      # ESCO skill normalisation
│   ├── sbert_service.py     # Hybrid exact + SBERT matching
│   ├── esco_skills_en.csv   # ESCO skill taxonomy
│   └── requirements.txt
├── database/
│   ├── schema.sql           # Table definitions
│   └── fyp_dump.sql         # Database export (job postings), imported automatically
├── jobs/
│   ├── google_jobs.py       # Collects IT job postings via SerpApi Google Jobs API
│   ├── import_jobs.py       # Imports jobs.json into MySQL
│   └── jobs.json            # Collected job postings (raw)
├── frontend/                # Flutter application
│   └── lib/main.dart        # Job list, resume input and result pages
├── scrapers/job_scraper/    # Scrapy project (JobsDB spider, reference only)
├── docker-compose.yaml      # MySQL container configuration
└── README.md
```

---

## Prerequisites

- Docker Desktop or OrbStack
- Python 3.12 or above (developed with Python 3.14)
- Flutter SDK (for the frontend)
- Around 2 GB of free disk space for the AI models

---

## 🚀 How to Run the Project

### 1. Start the Database (Docker)

Make sure Docker or OrbStack is running, then execute:

```bash
docker compose up -d

```

This will automatically create the MySQL container and set up the database tables using `schema.sql` and import the job postings using `fyp_dump.sql`.

### 2. Set Up Python Environment

```bash
# Create virtual environment
python3 -m venv venv

# Activate virtual environment
source venv/bin/activate    # Windows: venv\Scripts\activate

# Install dependencies
pip install -r backend/requirements.txt

```

### 3. Run Flask API

```bash
python backend/app.py

```

### 4. Run the Flutter frontend

Open a new terminal:

```bash
cd frontend
flutter pub get
flutter run -d chrome
```

---

## Using the App

1. Select a job from the list. Use the search box to filter by job title or company.
2. Click the open-link icon next to a job to view the original posting.
3. Enter your skills or resume text. Skills can be separated by **commas or new lines**, for example `Python, Docker, SQL`. Click **Load sample resume** to try an example.
4. Click **Match** to see the match rate, matched skills and missing skills.

---

## 🗓 Development Plan

* **Sep 2026**: System architecture, Docker MySQL setup, Scrapy framework, 1st Progress Report.


* **Oct 2026**: Collect job postings data into MySQL, test Sentence-BERT embeddings.


* **Nov 2026**: Develop semantic matching engine (Cosine Similarity).


* **Dec 2026**: Build skill gap analysis module and LLM integration.


* **Jan 2027**: Integrate GitHub API for learning path recommendations & Mid-Point Demo.