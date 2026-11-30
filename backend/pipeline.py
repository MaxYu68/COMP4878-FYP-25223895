from ner_service import extract_skills, extract_skills_with_indices, chunk_bullets
from dict_service import normalize_skill
from sbert_service import match_sbert
import re

def run_pipeline(jd, resume_description):
    SPLIT_PATTERN = r"[\n,;，、]+"
    
    resume_description_list = [p.strip() for p in re.split(SPLIT_PATTERN, resume_description) if p.strip()]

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
        item = resume_description_list[index]
        if index in keep_indices:
            continue
        if len(item.split()) <= 3: #short fragment = probably a skill itself
            resume_description_list[index] = normalize_skill(item)
        else:
            resume_description_list.pop(index)

    for index, item in enumerate(job_skills):
        job_skills[index] = normalize_skill(item)
    job_skills = list(dict.fromkeys(job_skills))

    matched_skills, missing_skills = match_sbert(job_skills, resume_description_list, 0.6, True) #try 0.7 & True

    return matched_skills, missing_skills