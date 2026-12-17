import os, requests

URL = os.getenv("OLLAMA_URL", "http://localhost:11434/api/chat")
MODEL = os.getenv("OLLAMA_MODEL", "lfm2.5:8b")

SYSTEM = ("You are a professional career advisor. Convert the skill gap list into simple, direct, "
          "encouraging advice. Do not name any course, repo or website. Max 120 words.")

def advise(job_title, matched, missing):
    user = (f"Target job: {job_title}\nSkills the candidate has: {', '.join(matched) or 'none'}\n"
            f"Missing skills: {', '.join(missing) or 'none'}\n"
            "Give: 1) overall conclusion (1 sentence) 2) top 3 skills to learn first, each with a one-line reason.")
    try:
        r = requests.post(URL, timeout=90, json={
            "model": MODEL, "stream": False, "options": {"temperature": 0.3},
            "messages": [{"role": "system", "content": SYSTEM}, {"role": "user", "content": user}]})
        r.raise_for_status()
        return r.json()["message"]["content"].strip()
    except requests.RequestException as e:
        print("LLM error:", e)
        return None   # when frontend shows "analysis unavailable"
