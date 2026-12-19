import os
import time

import requests

URL = os.getenv("OLLAMA_URL", "http://localhost:11434/api/chat")
MODEL = os.getenv("OLLAMA_MODEL", "lfm2.5:8b")

MAX_WORDS = 150
MIN_WORDS = 110
TOTAL_TIMEOUT = 80

SYSTEM = (
    "You are a professional career advisor. Reply in English only. "
    "Write about 130-150 words. Never exceed 150 words. "
    "Use one short opening sentence, then name the top three missing skills "
    "and give one practical line for each. Do not name courses, repositories, "
    "or websites. Only mention skills from the provided lists."
)


def _word_count(text):
    return len(text.split())


def _remaining(start):
    return max(1, TOTAL_TIMEOUT - (time.monotonic() - start))


def _truncate_words(text, limit=MAX_WORDS):
    """Cut text to the limit at a clean sentence or word boundary."""
    words = text.split()
    if len(words) <= limit:
        return text.strip()

    clipped = " ".join(words[:limit])
    cut = max(clipped.rfind(". "), clipped.rfind("! "), clipped.rfind("? "))
    cut_text = clipped[:cut + 1].strip() if cut != -1 else ""
    if cut_text and _word_count(cut_text) >= MIN_WORDS:
        return cut_text
    return clipped.rstrip(" ,;:") + "."


def fallback_advice(job_title, matched, missing):
    """Build a short English answer when the model fails or returns too little."""
    role = (job_title or "this role").strip()
    matched_text = ", ".join(matched[:5]) or "the skills already in your profile"
    missing = [skill for skill in missing if skill]

    if missing:
        lines = [
            f"Your profile is a reasonable starting point for {role}, "
            f"because it already shows {matched_text}.",
            f"The main gaps are {', '.join(missing[:3])}. "
            "Focus on these before adding more tools.",
        ]
        for skill in missing[:3]:
            lines.append(
                f"For {skill}, build one small project that uses it in a realistic "
                "workflow. Write down the design choices, the trade-offs, and the "
                "result, then add a short bullet to your CV."
            )
        lines.append(
            "Keep each example short and measurable, and re-read the job description "
            "after every project so your next step stays focused."
        )
    else:
        lines = [
            f"Your profile already covers the main skills listed for {role}, "
            f"including {matched_text}.",
            "Keep those skills visible in your CV and add one recent project for each.",
            "Use clear outcomes, such as speed, scale, or reliability, "
            "so recruiters can see your impact.",
            "Before applying, review the job description and mirror its most "
            "important wording in your examples.",
        ]

    text = " ".join(lines)
    extra = (
        "Choose projects that are small enough to finish, but real enough to show "
        "how you handle data, errors, and users.",
        "Explain what you built, why you chose it, and what changed as a result.",
        "Keep the wording close to the job description so recruiters can match "
        "your experience quickly.",
        "Ask a peer or mentor to review the draft and point out anything vague.",
        "Update your CV after each project so the newest evidence is easy to find.",
        "A short, focused application is stronger than a long list of unrelated tasks.",
    )
    for sentence in extra:
        if _word_count(text) >= 130:
            break
        text = f"{text} {sentence}"

    return _truncate_words(text)


def _request_advice(user_prompt, timeout):
    try:
        response = requests.post(
            URL,
            timeout=timeout,
            json={
                "model": MODEL,
                "stream": False,
                "options": {"temperature": 0.3},
                "messages": [
                    {"role": "system", "content": SYSTEM},
                    {"role": "user", "content": user_prompt},
                ],
            },
        )
        response.raise_for_status()
        return (response.json().get("message", {}).get("content") or "").strip()
    except (requests.RequestException, KeyError, TypeError, ValueError) as exc:
        print("LLM error:", exc)
        return ""


def advise(job_title, matched, missing):
    user = (
        f"Target job: {job_title}\n"
        f"Skills the candidate has: {', '.join(matched) or 'none'}\n"
        f"Missing skills: {', '.join(missing) or 'none'}\n"
        "Give: 1) overall conclusion (1 sentence) "
        "2) top 3 skills to learn first, each with a one-line reason."
    )

    start = time.monotonic()
    text = _request_advice(user, _remaining(start))
    words = _word_count(text)

    # Retry once when the model is empty or too short.
    if not text or words < MIN_WORDS:
        remaining = _remaining(start)
        if remaining > 10:
            retry_prompt = (
                user
                + "\nYour previous answer was too short or empty. "
                "Write a complete English answer of 130-150 words now."
            )
            retry_text = _request_advice(retry_prompt, remaining)
            if retry_text:
                text = retry_text
                words = _word_count(text)

    if not text or words < MIN_WORDS:
        return None

    return _truncate_words(text)
