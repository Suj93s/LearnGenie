import requests
import os
#hi
def get_ollama_url():
    """Resolves Ollama URL: Docker (ollama) vs Local (localhost)"""
    env_url = os.getenv("OLLAMA_URL")
    if env_url:
        return env_url
    
    if os.path.exists('/.dockerenv'):
        return "http://ollama:11434/api/generate"
    return "http://localhost:11434/api/generate"

OLLAMA_URL = get_ollama_url()
MODEL_NAME = "phi3"


def generate_activity(topic):
    
    prompt = f"""
QUICK Memory retentive genz focused ACTIVITY for: {topic}.
FORMAT:
- TITLE AND  (DURATION OF THE ACTIVITY)
- OBJECTIVE (1 line)
- PROCEDURE (3 bullets)
- OUTCOME (1 line)
"""

    try:
        response = requests.post(
            OLLAMA_URL,
            json={
                "model": MODEL_NAME,
                "prompt": prompt,
                "stream":   False,
                "options": {
                    "num_predict": 250, # Significantly lower
                    "temperature": 0.4,
                    "num_ctx": 500
                }
            },
            timeout=120
        )
        response.raise_for_status()
        result = response.json()
        return result["response"]
    except requests.exceptions.RequestException as e:
        return f"⚠️ Speed Error: Activity generation took too long (>60s)."