import requests
import json
import os
import re

# ================= CONFIG =================
def get_ollama_url():
    env_url = os.getenv("OLLAMA_URL")
    if env_url:
        return env_url
    if os.path.exists('/.dockerenv'):
        return "http://ollama:11434/api/generate"
    return "http://localhost:11434/api/generate"

OLLAMA_URL = get_ollama_url()
MODEL_NAME = "phi3"

# ================= JSON CLEANER =================

def extract_json(text):
    text = re.sub(r"```json|```", "", text, flags=re.IGNORECASE).strip()

    start = text.find("{")
    end = text.rfind("}")

    if start != -1 and end != -1:
        return text[start:end+1]

    return None


def fix_json(broken):
    """Fix common LLM JSON mistakes"""
    
    # Fix missing commas between objects
    broken = re.sub(r'}\s*{', '},{', broken)

    # Remove trailing commas
    broken = re.sub(r',\s*}', '}', broken)
    broken = re.sub(r',\s*]', ']', broken)

    # Fix missing quotes on keys (rare)
    broken = re.sub(r'(\w+):', r'"\1":', broken)

    return broken


# ================= FLOWCHART =================

def generate_flowchart_from_llm(topic: str, retry=False) -> str:
    """Generate high-quality flowchart JSON"""

    if len(topic.split()) <= 2:
        topic += " in data structures with steps"

    prompt = f"""
Generate a flowchart for: {topic}

STRICT RULES:
- Output ONLY valid JSON
- NO explanation
- NO markdown
- Format EXACTLY like this:

{{
  "nodes": [
    {{"text": "Start"}},
    {{"text": "Step 1"}},
    {{"text": "Step 2"}},
    {{"text": "End"}}
  ]
}}
"""
    try:
        response = requests.post(
            OLLAMA_URL,
            json={
                "model": MODEL_NAME,
                "prompt": prompt,
                "stream": False,
                "options": {
                    "temperature": 0.2,
                    "num_predict": 400,
                    "num_ctx": 2048
                }
            },
            timeout=60
        )

        response.raise_for_status()
        raw_text = response.json().get("response", "").strip()

        print("\n====== RAW LLM OUTPUT ======\n")
        print(raw_text)
        print("\n============================\n")

        cleaned = extract_json(raw_text)

        if not cleaned:
            print("❌ No JSON found")

            if not retry:
                return generate_flowchart_from_llm(topic, retry=True)

            return json.dumps({
                "nodes": [{"id": "1", "text": "Generation failed"}],
                "edges": []
            })

        # 🔥 Try parsing normally
        try:
            parsed = json.loads(cleaned)

        except Exception:
            print("⚠️ Trying to repair JSON...")
            fixed = fix_json(cleaned)

            try:
                parsed = json.loads(fixed)
            except Exception as e:
                print("❌ Still broken after fix:", e)

                if not retry:
                    return generate_flowchart_from_llm(topic + " detailed", retry=True)

                return json.dumps({
                    "nodes": [{"id": "1", "text": "Parsing failed"}],
                    "edges": []
                })

        # 🔥 Quality check
        if len(parsed.get("nodes", [])) < 4:
            print("⚠️ Weak output")

            if not retry:
                return generate_flowchart_from_llm(topic + " detailed explanation", retry=True)

        return json.dumps(parsed)

    except Exception as e:
        print("❌ LLM request failed:", str(e))

        return json.dumps({
            "nodes": [{"id": "1", "text": "LLM error"}],
            "edges": []
        })