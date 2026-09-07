# FYP - AI-Driven Career Development Platform

**Student**: Yu Chun Yat (25223895)

**Project Topic**: An AI-Driven Career Development Platform for Personalized Skill Gap Analysis and Path Optimization

---

## 📌 Project Overview

This is my Final Year Project at HKBU. The goal of this platform is to help job seekers analyze their skill gaps and recommend practical learning paths.

Traditional Applicant Tracking Systems (ATS) use simple keyword matching, which often misjudges qualified candidates. This project addresses this problem by using **Sentence-BERT** for semantic matching between resumes and job postings. It also uses the **GitHub REST API** to recommend relevant open-source projects so users can learn by doing (Project-Based Learning).

---

## 🛠 Tech Stack

* **Backend**: Python (Flask API)


* **Database**: MySQL 8.0 (running in Docker)


* **Web Scraper**: Scrapy (for crawling job data from JobsDB)


* **AI / NLP**: Sentence-BERT (`all-MiniLM-L6-v2`), Ollama (LFM2.5)


* **Frontend**: Flutter (Planned)



---

## 📁 Repository Structure

```text
fyp-career-platform/
├── backend/                  # Flask API server
│   ├── app.py
│   └── requirements.txt
├── scrapers/                 # Scrapy spider project
│   └── job_scraper/
├── database/                 # MySQL database scripts
│   ├── schema.sql            # Table structures
│   └── seed.sql              # Mock testing data
├── docker-compose.yml        # MySQL Docker config
├── .gitignore
└── README.md

```

---

## 🚀 How to Run the Project

### 1. Start the Database (Docker)

Make sure Docker or OrbStack is running, then execute:

```bash
docker-compose up -d

```

This will automatically create the MySQL container and set up the database tables using `schema.sql`.

### 2. Set Up Python Environment

```bash
# Create virtual environment
python3 -m venv venv

# Activate virtual environment
source venv/bin/activate

# Install dependencies
pip install -r backend/requirements.txt

```

### 3. Run Flask API

```bash
python backend/app.py

```

### 4. Run the Job Scraper

```bash
cd scrapers/job_scraper
scrapy crawl jobsdb

```

---

## 🗓 Development Plan

* **Sep 2026**: System architecture, Docker MySQL setup, Scrapy framework, 1st Progress Report.


* **Oct 2026**: Collect job postings data into MySQL, test Sentence-BERT embeddings.


* **Nov 2026**: Develop semantic matching engine (Cosine Similarity).


* **Dec 2026**: Build skill gap analysis module and LLM integration.


* **Jan 2027**: Integrate GitHub API for learning path recommendations & Mid-Point Demo.