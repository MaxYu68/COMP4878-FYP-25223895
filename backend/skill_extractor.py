import os
import re

MODEL_DIR = os.path.join(os.path.dirname(__file__), "models", "jobbert-skill-ner")

SKILL_GROUPS = {"SKILL"}

_nlp = None


def get_nlp():
    global _nlp
    if _nlp is None:
        from transformers import (AutoModelForTokenClassification,
                                  AutoTokenizer, pipeline)
        if not (os.path.isdir(MODEL_DIR) and os.listdir(MODEL_DIR)):
            raise FileNotFoundError(
                f"Fine-tuned model not found at {MODEL_DIR}. "
                "Copy the final-model folder there first.")
        model = AutoModelForTokenClassification.from_pretrained(MODEL_DIR)
        labels = set(model.config.id2label.values())
        if labels != {"O", "B-SKILL", "I-SKILL"}:
            raise ValueError(
                f"Unexpected labels {labels}; expected O/B-SKILL/I-SKILL. "
                "Is MODEL_DIR pointing at the old knowledge model?")
        tokenizer = AutoTokenizer.from_pretrained(MODEL_DIR)
        try:
            import torch
            device = 0 if torch.cuda.is_available() else -1
        except ImportError:
            device = -1
        _nlp = pipeline("ner", model=model, tokenizer=tokenizer,
                        aggregation_strategy="first", device=device)
    return _nlp


def split_long(text, tokenizer, max_tokens):
    pieces = []
    for sent in re.split(r'(?<=[.!?;])\s+', text):
        cur = []
        for w in sent.split():
            if cur and len(tokenizer(" ".join(cur + [w]),
                                     add_special_tokens=False)['input_ids']) > max_tokens:
                pieces.append(" ".join(cur))
                cur = []
            cur.append(w)
        if cur:
            pieces.append(" ".join(cur))
    return pieces


def chunk_bullets(bullets, tokenizer, max_tokens=400):
    if isinstance(bullets, str):
        bullets = [bullets]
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
    pattern = re.compile(
        rf'(?<![A-Za-z0-9]){re.escape(skill)}(?![A-Za-z0-9])', re.IGNORECASE)
    return [idx for idx, sentence in enumerate(sentences_array)
            if pattern.search(sentence)]


def merge_entities(entities, text):
    # Join pieces split by punctuation with no gap
    merged = []
    for e in entities:
        if e['entity_group'] not in SKILL_GROUPS:
            continue
        if merged and text[merged[-1]['end']:e['start']].strip() == "":
            gap = text[merged[-1]['end']:e['start']]
            prev_last, cur_first = text[merged[-1]['end'] - 1], text[e['start']]
            if gap == "" or not (prev_last.isalnum() and cur_first.isalnum()):
                merged[-1]['end'] = e['end']
                continue
        merged.append({'entity_group': e['entity_group'],
                       'start': e['start'], 'end': e['end']})
    return [text[m['start']:m['end']].strip() for m in merged]


def extract_skills(description):
    nlp = get_nlp()
    skills = []
    for chunk in chunk_bullets(description, nlp.tokenizer):
        skills.extend(merge_entities(nlp(chunk), chunk))
    # Dedupe case-insensitively, keeping first-seen form
    seen, out = set(), []
    for s in skills:
        if s.lower() not in seen:
            seen.add(s.lower())
            out.append(s)
    return out


def extract_skills_with_indices(description, description_list):
    skills_with_indices = []
    for word in extract_skills(description):
        index_array = find_sentence_indices(word, description_list)
        if index_array:
            skills_with_indices.append((word, index_array))
    return skills_with_indices
