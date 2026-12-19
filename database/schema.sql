CREATE DATABASE IF NOT EXISTS fyp_career_db;
USE fyp_career_db;

CREATE TABLE IF NOT EXISTS Users (
    user_id INT AUTO_INCREMENT PRIMARY KEY,
    resume_text TEXT,
    uploaded_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    status VARCHAR(20)
);

CREATE TABLE IF NOT EXISTS Jobs (
    job_id INT AUTO_INCREMENT PRIMARY KEY,
    job_title VARCHAR(255) NOT NULL,
    company VARCHAR(255),
    requirements JSON,
    source_url VARCHAR(255),
    scraped_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    UNIQUE (source_url)
);

CREATE TABLE IF NOT EXISTS Skills (
    skill_id INT AUTO_INCREMENT PRIMARY KEY,
    standard_name VARCHAR(100) NOT NULL,
    topic_slug VARCHAR(100),
    repos_fetched_at DATETIME,
    synonyms TEXT,
    UNIQUE (standard_name)
);

CREATE TABLE IF NOT EXISTS User_skills (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT,
    skill_id INT,
    source VARCHAR(20),
    CONSTRAINT User_skills_ibfk_1 FOREIGN KEY (user_id) REFERENCES Users(user_id),
    CONSTRAINT User_skills_ibfk_2 FOREIGN KEY (skill_id) REFERENCES Skills(skill_id)
);

CREATE TABLE IF NOT EXISTS Job_skills (
    job_id INT NOT NULL,
    skill_id INT NOT NULL,
    raw_text VARCHAR(255),
    PRIMARY KEY (job_id, skill_id),
    KEY skill_id (skill_id),
    CONSTRAINT Job_skills_ibfk_3 FOREIGN KEY (job_id) REFERENCES Jobs(job_id) ON DELETE CASCADE,
    CONSTRAINT Job_skills_ibfk_4 FOREIGN KEY (skill_id) REFERENCES Skills(skill_id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS Repos (
    repo_id BIGINT NOT NULL PRIMARY KEY,
    full_name VARCHAR(255) NOT NULL,
    url VARCHAR(255) NOT NULL,
    stars INT NOT NULL DEFAULT 0,
    description TEXT,
    topics JSON,
    fetched_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE (full_name)
);

CREATE TABLE IF NOT EXISTS Skill_repos (
    skill_id INT NOT NULL,
    repo_id BIGINT NOT NULL,
    search_rank TINYINT,
    PRIMARY KEY (skill_id, repo_id),
    KEY repo_id (repo_id),
    CONSTRAINT Skill_repos_ibfk_3 FOREIGN KEY (skill_id) REFERENCES Skills(skill_id) ON DELETE CASCADE,
    CONSTRAINT Skill_repos_ibfk_4 FOREIGN KEY (repo_id) REFERENCES Repos(repo_id) ON DELETE CASCADE
);
