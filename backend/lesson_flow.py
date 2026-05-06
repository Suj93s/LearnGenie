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


    teach_time = 20
    activity_time = 5
    block_time = teach_time + activity_time
    wrap_up_time = 2
    questions_time = 3
    intro_time = 3


    usable_time = duration - wrap_up_time - questions_time - intro_time
    cycles = max(1, usable_time // block_time)


    prompt = f"""Generate a lesson plan exactly like this example. Follow format strictly.


EXAMPLE:
Title: Photosynthesis (45 minutes)


Introduction - [3 mins]


Teaching Block 1 - [20 mins]:
- Light Reactions
- Dark Reactions
- Calvin Cycle


Activity 1 - [5 mins]:
Activity Name: Sunlight Selfie
What to do: Take a selfie with a plant and caption it explaining one thing you learned


Teaching Block 2 - [14 mins]:
- Chlorophyll
- Oxygen Production

Activity 2 - [5 mins]:
Activity Name: Bubble Race
What to do: Count bubbles from aquatic plant in light vs dark and share results

Wrap Up - [2 mins]:
- Light powers photosynthesis
- Chlorophyll absorbs energy

Questions:
1. What is the role of chlorophyll?
2. Where does oxygen come from?
3. What stops photosynthesis at night?

---
NOW generate for:
TOPIC: {topic}
DURATION: {duration} minutes
CYCLES: {cycles}


STRICT RULES:
- Teaching block should be 15-25 mins, activity should be 3-7 mins
- Teaching blocks: topic names ONLY, absolutely NO descriptions or explanations
- Activities: fun GenZ style, 1 line description only
- Introduction: just the heading, no explanation
- Questions: just the question, no time allocations
- Times must sum to exactly {duration} mins
- No symbols like # or *
- Plain text only
- Only ONE title line"""


    try:
        response = requests.post(
            OLLAMA_URL,
            json={
                "model": MODEL_NAME,
                "prompt": prompt,
                "stream": False,
                "options": {
                    "temperature": 0.1,
                    "num_predict": 800,
                    "num_ctx": 2048
                }
            },
            timeout=(10, 180)
        )
        response.raise_for_status()
        return response.json().get("response", "⚠️ Empty response")


    except Exception as e:
        print(f"❌ Error: {str(e)}")
        return f"⚠️ Error: {str(e)}"