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

nlp = pipeline("ner", model=target, tokenizer=target, aggregation_strategy="simple")

def find_sentence_indices(skill, sentences_array):
    pattern = re.compile(rf'\b{re.escape(skill)}\b', re.IGNORECASE)
    
    matched_indices = []
    for idx, sentence in enumerate(sentences_array):
        if pattern.search(sentence):
            matched_indices.append(idx)
            
    return matched_indices

def extract_skills(description):
    results = nlp(description)
    skills = []
    for entity in results:
        if entity['entity_group'] in ['ORG', 'MISC']:
            skills.append(entity['word'])
    return skills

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