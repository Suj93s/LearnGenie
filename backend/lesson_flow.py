import requests
import os

def get_ollama_url():
    env_url = os.getenv("OLLAMA_URL")
    if env_url:
        return env_url
    if os.path.exists('/.dockerenv'):
        return "http://ollama:11434/api/generate"
    return "http://localhost:11434/api/generate"

OLLAMA_URL = get_ollama_url()
MODEL_NAME = "phi3"

def generate_lesson_flow(topic, duration):

    cycles = max(1, round(duration / 25))

    prompt = f"""Output ONLY this format:

Title: {topic} ({duration} minutes)

[Repeat this block exactly {cycles} times with different content each time]

N. Subtopics - [X mins]:
- Topic name
- Topic name
- Topic name

N+1. Example - [X mins]:
Example Name: name

N+2. Activity - [X mins]:
Activity Name: name
What to do: 1-2 lines

[end repeat]

Wrap Up - [X mins]:
- recap point
- recap point

Questions:
1. question
2. question
3. question

RULES:
- TOPIC: {topic}
- Total time must equal {duration} mins
- Repeat the block exactly {cycles} times
- Each block: Subtopics first, then Example, then Activity
- Subtopics and Example: names only, NO explanation
- Only Activity gets 1-2 line description
- Number all sections sequentially"""

    try:
        response = requests.post(
            OLLAMA_URL,
            json={
                "model": MODEL_NAME,
                "prompt": prompt,
                "stream": False,
                "options": {
                    "temperature": 0.2,
                    "num_predict": 500,
                    "num_ctx": 2048
                }
            },
            timeout=(10, 180)
        )

        response.raise_for_status()
        result = response.json()
        return result.get("response") or "⚠️ Empty response"

    except Exception as e:
        return f"⚠️ Error: {str(e)}"