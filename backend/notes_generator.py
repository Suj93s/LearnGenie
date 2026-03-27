import requests
import json
import os
import re

# ---------------- CONFIG ----------------
def get_ollama_url():
    env_url = os.getenv("OLLAMA_URL")
    if env_url:
        return env_url
    if os.path.exists('/.dockerenv'):
        return "http://ollama:11434/api/generate"
    return "http://localhost:11434/api/generate"

OLLAMA_URL = get_ollama_url()
MODEL_NAME = "phi3"

# ---------------- CLEANER ----------------
def clean_chunk(text):
    return re.sub(r'[#*`_~]', '', text)

# ---------------- CALL 1: CONCEPT ----------------
def stream_long_concept(topic, target_words):
    yield "Output will be generated shortly...\n\n"
    prompt = f"""
Topic: {topic}

Write in as if you are teacher

INTRODUCTION:
- 1 to 3 lines only
- What is it and why it is useful

CONCEPT EXPLANATION:
- Explain clearly step by step
- Focus mainly on concept
- Include operations if applicable (like push, pop)
- Use big paragraphs seperate by line breaks
- utilize {target_words} words for this concept explanation
- concept explanation should be the longest part (65% of total words) suh that also include subtopics relevant to {topic}

Rules:
- Only headings: INTRODUCTION, CONCEPT EXPLANATION
- No symbols like # or *
- Keep explanation clear and direct
    """

    try:
        response = requests.post(
            OLLAMA_URL,
            json={
                "model": MODEL_NAME,
                "prompt": prompt,
                "stream": True,
                "options": {
                    "temperature": 0.5,
                    "num_predict": 2500,
                    "num_ctx": 3000,
                    "low_vram": True
                }
            },
            stream=True,
            timeout=110
        )

        for line in response.iter_lines():
            if line:
                data = json.loads(line.decode("utf-8"))
                yield clean_chunk(data.get("response", ""))

    except Exception as e:
        yield f"\n[Error in Concept Call: {str(e)}]\n"

# ---------------- CALL 2: REST ----------------
def stream_the_rest(topic, target_words):
    yield "Working will be generated shortly...\n\n"
    prompt = f"""
Topic: {topic}

Write the following sections:

WORKING (only if applicable)
EXAMPLES
ACTIVITIES
RECAP

Instructions:

WORKING:
- Explain steps simply (if topic has process)

EXAMPLES:
- 2 examples with simple explanation

ACTIVITIES:
- 2 practice questions

RECAP:
- Short summary

Rules:
- Only headings: WORKING with detailed steps, EXAMPLES, ACTIVITIES, RECAP
- Skip WORKING if not needed
- No symbols (#, *)
- Keep everything simple and short
"""

    try:
        response = requests.post(
            OLLAMA_URL,
            json={
                "model": MODEL_NAME,
                "prompt": prompt,
                "stream": True,
                "options": {
                    "temperature": 0.4,
                    "num_predict": 2000,   # 🔥 safer (was 2000)
                    "num_ctx": 3072        # 🔥 reduced (was 4096 → causing failure)
                }
            },
            stream=True,
            timeout=110
        )

        response.raise_for_status()  # ✅ important

        for line in response.iter_lines():
            if not line:
                continue

            try:
                data = json.loads(line.decode("utf-8"))
                yield clean_chunk(data.get("response", ""))
            except json.JSONDecodeError:
                continue   # ✅ prevents crash

    except requests.exceptions.ConnectionError:
        yield "\n[Error: Cannot connect to Ollama]\n"

    except requests.exceptions.HTTPError as e:
        yield f"\n[HTTP Error: {e.response.status_code}]\n"

    except Exception as e:
        yield f"\n[Error in Rest Call: {str(e)}]\n"

# ---------------- MAIN STREAM ----------------
def generate_notes_stream(topic, target_words):

    concept_target = int(target_words * 0.65)

    for chunk in stream_long_concept(topic, concept_target):
        yield chunk

    yield "\n\n"

    # REST
    rest_target = int(target_words * 0.35)

    for chunk in stream_the_rest(topic, rest_target):
        yield chunk

# ---------------- FINAL COLLECTOR ----------------
def generate_notes(topic, target_words):
    full_text = ""
    for chunk in generate_notes_stream(topic, target_words):
        full_text += chunk
    return full_text

# ---------------- RUN ----------------
if __name__ == "__main__":
    topic = input("Enter topic: ")
    words = int(input("Target words (e.g. 3000): "))

    notes = generate_notes(topic, words)

    with open("notes_output.txt", "w", encoding="utf-8") as f:
        f.write(notes)

    print(f"\n✅ Saved to notes_output.txt ({len(notes.split())} words)")