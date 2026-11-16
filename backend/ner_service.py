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

def chunk_bullets(bullets, tokenizer, max_tokens=400):
    chunks, current, length = [], [], 0
    for b in bullets:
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

'''

print("")

text_list = [
    "Python",
    "Java",
    "SQL",
    "REST API Development",
    "Analytical Problem Solving",
    "Technical Documentation",
    "Agile Development Practices"
]

text = ""

for item in text_list:
    text += item + " "

skills_with_indices = extract_skills_with_indices(text, text_list)
for skill, indices in skills_with_indices:
    print(skill, indices)

#extracted_skills = extract_skills(text)
#print(extracted_skills)

'''