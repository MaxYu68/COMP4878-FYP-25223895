from extract_job_skills import ensure_job_skills
from skill_extractor import extract_skills_with_indices
from skill_normalizer import normalize_skill, split_compound
from skill_matcher import match_sbert
import re


def run_pipeline(job_id, jd, resume_description):
    SPLIT_PATTERN = r"[\n,;，、]+"

    job_skills = ensure_job_skills(job_id, jd)

    resume_description_list = [
        p.strip()
        for p in re.split(SPLIT_PATTERN, resume_description)
        if p.strip()
    ]

    resume_skills_text = " ".join(resume_description_list)

    resume_skills_list = extract_skills_with_indices(
        resume_skills_text, resume_description_list
    )
    keep_indices = []

    for item in resume_skills_list:
        skill, indices = item
        for index in indices:
            resume_description_list[index] = resume_description_list[index].replace(
                skill, normalize_skill(skill)
            )
            keep_indices.append(index)

    for index in range(len(resume_description_list) - 1, -1, -1):
        item = resume_description_list[index]
        if index in keep_indices:
            continue
        if len(item.split()) <= 3:  # short fragment = probably a skill itself
            # "C++/C#" -> ["C++", "C#"]
            resume_description_list[index:index + 1] = [
                normalize_skill(p) for p in split_compound(item)
            ]
        else:
            resume_description_list.pop(index)

    matched_skills, missing_skills = match_sbert(
        job_skills, resume_description_list, 0.6, True
    )

    return matched_skills, missing_skills
