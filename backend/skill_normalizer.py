import json
import os
import re

TOPICS_PATH = os.path.join(os.path.dirname(__file__), "github_topics.json")

with open(TOPICS_PATH, encoding="utf-8") as f:
    _data = json.load(f)

TOPICS = _data["topics"]
LOOKUP = _data["lookup"]

SPECIAL = {"c++": "cpp", "c#": "csharp", "f#": "fsharp", ".net": "dotnet", "asp.net": "aspnet"}

LEAD_STRIP = " \t\n-–—/|,;:()[]{}*•·'\"“”‘’"
TRAIL_STRIP = " \t\n-–—/|,;:()[]{}*•·'\"“”‘’!?"


def clean_skill(skill):
    s = skill.strip(LEAD_STRIP).rstrip(TRAIL_STRIP)
    while s.endswith(".") and not re.search(r"\.[A-Za-z]+\.$", s):
        s = s[:-1].rstrip(TRAIL_STRIP)
    return s


def slugify(skill):
    s = skill.strip().lower()
    if s in SPECIAL:
        return SPECIAL[s]
    s = s.replace("++", "pp").replace("#", "sharp")
    s = re.sub(r"\.js\b", "js", s)      # node.js -> nodejs, vue.js -> vuejs
    s = s.replace(".", "")
    s = re.sub(r"[^a-z0-9]+", "-", s)   # spaces / symbols -> "-"
    return s.strip("-")


def get_topic(skill):
    if not skill:
        return None
    skill = clean_skill(skill)
    if not skill:
        return None
    return LOOKUP.get(slugify(skill)) or LOOKUP.get(skill.lower())


def split_compound(skill):
    result = []
    for piece in re.split(r"[\n;]+", skill):
        piece = clean_skill(piece)
        if not piece:
            continue
        if "/" not in piece or get_topic(piece):
            result.append(piece)
            continue
        # protect "/" inside words that are topics, e.g. CI/CD
        protected = " ".join(w.replace("/", "\0") if get_topic(w) else w for w in piece.split(" "))
        parts = [clean_skill(p.replace("\0", "/")) for p in protected.split("/")]
        parts = [p for p in parts if p]
        n_topics = sum(1 for p in parts if get_topic(p))
        if len(parts) > 1 and n_topics >= 2 and all(re.search(r"[A-Za-z]", p) for p in parts):
            result.extend(parts)
        else:
            result.append(piece)
    return list(dict.fromkeys(result))


def normalize_skill(skill):
    #return the GitHub display name
    cleaned = clean_skill(skill)
    slug = get_topic(cleaned)
    if slug is None:
        return cleaned
    return TOPICS[slug]["display_name"]


def get_related(skill):
    #return related topic slugs
    slug = get_topic(skill)
    return TOPICS[slug]["related"] if slug else []
