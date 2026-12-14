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