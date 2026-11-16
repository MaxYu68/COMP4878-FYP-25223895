import re

import torch
import os
from sentence_transformers import SentenceTransformer, util

#https://huggingface.co/BAAI/bge-base-en-v1.5

MODEL_NAME = "BAAI/bge-base-en-v1.5"
MODEL_DIR = os.path.join(os.path.dirname(__file__), "models", "bge-base-en-v1.5")

if os.path.exists(MODEL_DIR) and os.listdir(MODEL_DIR):
    target = MODEL_DIR
else:
    target = MODEL_NAME

model = SentenceTransformer(target)

jd_skills = [
    "PostgreSQL",
    "NoSQL",
    "AWS",
    "Alibaba Cloud",
    "Backend",
    "JavaScript",
    "HTML",
    "CSS",
    "Vue.js",
    "React",
    "Angular",
    "REST",
    "JSON",
    "XML"
]

jd2 = [
    "as PostgreSQL/NoSQL, Knowledge of cloud services like AWS/Alibaba Cloud, Expertise in RESTful API design and development, Familiarity with browser APIs and optimizing front-end performance, Backend server performance tuning and resource optimization.",
    "Technical Skills: Proficiency in any object-oriented programming language, Familiarity with web application development using JavaScript, HTML, and CSS, along with experience in modern UI frameworks such as Vue.js, React, or Angular, Understanding of RESTful APIs and structured data formats (JSON, XML)."
]

resume_skills = [
    "Python",
    "Java",
    "SQL"
]

resume_skills2 = [
    "Python (computer programming)",
    "Java (computer programming)",
    "SQL"
    "REST API Development",
    "Analytical Problem Solving",
    "Technical Documentation",
    "Agile Development Practices"
]

def exact_hit(skill, lines):
    pattern = r"(?<!\w)" + re.escape(skill.lower()) + r"(?!\w)"
    for i, line in enumerate(lines):
        if re.search(pattern, line.lower()):
            return i
    return None

def match_sbert(jd_skills, resume_skills, threshold=0.7, promprts=False):
    matched_skills, missing_skills, remaining = [], [], []

    for skill in jd_skills:
        idx = exact_hit(skill, resume_skills)
        if idx is not None:
            matched_skills.append({
                "jd_requirement": skill,
                "matched_by_resume": resume_skills[idx],
                "similarity": 1.0
            })
        else:
            remaining.append(skill)

    if not remaining:
        return matched_skills, missing_skills

    if promprts:
        jd_prompts = [f"Represent this sentence for searching relevant passages: {skill}" for skill in remaining]
        jd_vecs = model.encode(jd_prompts, convert_to_tensor=True)
    else:
        jd_vecs = model.encode(remaining, convert_to_tensor=True)

    resume_vecs = model.encode(resume_skills, convert_to_tensor=True)

    similarity_matrix = util.cos_sim(jd_vecs, resume_vecs)

    THRESHOLD = threshold



    for i, jd_skill in enumerate(remaining):
        scores = similarity_matrix[i]
        best_idx = torch.argmax(scores).item()
        best_score = scores[best_idx].item()
        
        if best_score >= THRESHOLD:
            matched_skills.append({
                "jd_requirement": jd_skill,
                "matched_by_resume": resume_skills[best_idx],
                "similarity": round(best_score, 4)
            })
        else:
            missing_skills.append({
                "jd_requirement": jd_skill,
                "closest_match_attempt": resume_skills[best_idx],
                "best_score": round(best_score, 4)
            })

    return matched_skills, missing_skills

'''# 輸出結果
print("=== 命中技能 (Matched Skills via SBERT) ===")
matched_skills, missing_skills = match_sbert(jd_skills, resume_skills)

for item in matched_skills:
    print(f"JD 需求: {item['jd_requirement']:<20} <-> 履歷具備: {item['matched_by_resume']:<20} (相似度: {item['similarity']})")

print("\n=== 缺失技能缺口 (Skill Gap) ===")
for item in missing_skills:
    print(f"JD 需求: {item['jd_requirement']:<20} | 履歷最接近但未達標: {item['closest_match_attempt']:<20} (相似度: {item['best_score']})")'''