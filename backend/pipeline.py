from ner_service import extract_skills, extract_skills_with_indices
from dict_service import normalize_skill
from sbert_service import match_sbert
import json

with open("scrapers/job_scraper/jobs.json", "r") as file:
    jobs = json.load(file)

jd = jobs[10]['cleaned_description'] #row of data record

resume_description_list = [ #mock resume for testing
    "Python",
    "Java",
    "SQL",
    "REST API Development",
    "Analytical Problem Solving",
    "Technical Documentation",
    "Agile Development Practices",
    "i know C lanuage",
    "I have experience with JavaScript and React",
    "I have experience with HTML and CSS",
    "Simple Chinese"
]

resume_skills_text = " ".join(resume_description_list)

#extract skills
job_skills = extract_skills(jd)
resume_skills_list = extract_skills_with_indices(resume_skills_text, resume_description_list)
keep_indices = []

#normalize skills
for item in resume_skills_list:
    skill, indices = item
    for index in indices:
        resume_description_list[index] = resume_description_list[index].replace(skill, normalize_skill(skill))
        keep_indices.append(index)

for index in range(len(resume_description_list) - 1, -1, -1):
    if index not in keep_indices:
        resume_description_list.pop(index)

for index, item in enumerate(job_skills):
    job_skills[index] = normalize_skill(item)
job_skills = list(dict.fromkeys(job_skills))

#sbert
print("\n=== 命中技能 (Matched Skills via SBERT) ===")
matched_skills, missing_skills = match_sbert(job_skills, resume_description_list, 0.5, True) #try 0.7 & False

for item in matched_skills:
    print(f"JD 需求: {item['jd_requirement']:<20} <-> 履歷具備: {item['matched_by_resume']:<20} (相似度: {item['similarity']})")

print("\n=== 缺失技能缺口 (Skill Gap) ===")
for item in missing_skills:
    print(f"JD 需求: {item['jd_requirement']:<20} | 履歷最接近但未達標: {item['closest_match_attempt']:<20} (相似度: {item['best_score']})")