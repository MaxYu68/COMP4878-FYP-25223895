from transformers import pipeline
import os
import re

#https://huggingface.co/Babelscape/wikineural-multilingual-ner

MODEL_NAME = "Babelscape/wikineural-multilingual-ner"
MODEL_DIR = os.path.join(os.path.dirname(__file__), "models", "wikineural-multilingual-ner")

if os.path.exists(MODEL_DIR) and os.listdir(MODEL_DIR):
    target = MODEL_DIR
else:
    target = MODEL_NAME

nlp = pipeline("ner", model=target, tokenizer=target, aggregation_strategy="first")

def split_long(text, tokenizer, max_tokens):
    # 一條 bullet 太長：先按句號拆，仲係太長就按字數拆
    pieces = []
    for sent in re.split(r'(?<=[.!?;])\s+', text):
        cur = []
        for w in sent.split():
            if cur and len(tokenizer(" ".join(cur + [w]), add_special_tokens=False)['input_ids']) > max_tokens:
                pieces.append(" ".join(cur))
                cur = []
            cur.append(w)
        if cur:
            pieces.append(" ".join(cur))
    return pieces

def chunk_bullets(bullets, tokenizer, max_tokens=400):
    chunks, current, length = [], [], 0
    for bullet in bullets:
        for b in split_long(bullet, tokenizer, max_tokens):
            n = len(tokenizer(b, add_special_tokens=False)['input_ids'])
            if current and length + n > max_tokens:
                chunks.append("\n".join(current))
                current, length = [], 0
            current.append(b)
            length += n
    if current:
        chunks.append("\n".join(current))
    return chunks


def find_sentence_indices(skill, sentences_array):
    pattern = re.compile(rf'\b{re.escape(skill)}\b', re.IGNORECASE)
    
    matched_indices = []
    for idx, sentence in enumerate(sentences_array):
        if pattern.search(sentence):
            matched_indices.append(idx)
            
    return matched_indices

def extract_skills(description):
    skills = []
    for chunk in chunk_bullets(description, nlp.tokenizer):
        results = nlp(chunk)
        for entity in results:
            if entity['entity_group'] in ['ORG', 'MISC']:
                skills.append(entity['word'])
    return list(dict.fromkeys(skills))

def extract_skills_with_indices(description, description_list):
    results = nlp(description)
    skills_with_indices = []
    for entity in results:
        if entity['entity_group'] in ['ORG', 'MISC']:
            index_array = find_sentence_indices(entity['word'], description_list)
            if index_array:
                skills_with_indices.append((entity['word'], index_array))
    return skills_with_indices