from skill_extractor import extract_skills, extract_skills_with_indices
from skill_normalizer import normalize_skill, split_compound
from skill_matcher import match_sbert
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
            # "C++/C#" -> ["C++", "C#"]
            resume_description_list[index:index + 1] = [normalize_skill(p) for p in split_compound(item)]
        else:
            resume_description_list.pop(index)

    #split "C++/C#/ASP.net" into separate skills, then normalize
    job_skills = [part for skill in job_skills for part in split_compound(skill)]
    job_skills = [normalize_skill(skill) for skill in job_skills]
    job_skills = list(dict.fromkeys(job_skills))

    matched_skills, missing_skills = match_sbert(job_skills, resume_description_list, 0.6, True) #try 0.7 & True

    return matched_skills, missing_skills
