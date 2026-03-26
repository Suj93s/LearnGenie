import requests
import json
import os
import re

# ================= CONFIG =================

def get_ollama_url():
    return os.getenv("OLLAMA_URL", "http://localhost:11434/api/generate")

OLLAMA_URL = get_ollama_url()
MODEL_NAME = "phi3"   # 🔥 change to "mistral" for better output


# ================= JSON CLEANER =================

def extract_json(text):
    """Robust JSON extractor"""
    text = re.sub(r"```json|```", "", text, flags=re.IGNORECASE).strip()

    match = re.search(r"\{.*\}", text, re.DOTALL)
    if match:
        return match.group(0)
    return None


# ================= FLOWCHART =================

def generate_flowchart_from_llm(topic: str) -> str:
    """Generate high-quality flowchart JSON"""

    # 🔥 Fix short inputs
    if len(topic.split()) <= 2:
        topic += " in data structures with detailed steps"

    prompt = f"""
You are a computer science professor.

Create a DETAILED flowchart for:

TOPIC: "{topic}"

RULES:
- Output ONLY JSON
- 5 to 7 meaningful steps
- Each step must explain a real concept
- NO generic words like "process", "step"
- NO "Start" or "End"
- Each step max 6 words

GOOD EXAMPLE (Stack):
- Initialize empty stack
- Push element onto stack
- Check overflow condition
- Pop element from top
- Check underflow condition

FORMAT:
{{
  "nodes": [
    {{"id": "1", "text": "Step one"}},
    {{"id": "2", "text": "Step two"}},
    {{"id": "3", "text": "Step three"}},
    {{"id": "4", "text": "Step four"}},
    {{"id": "5", "text": "Step five"}}
  ],
  "edges": [
    {{"from_node": "1", "to_node": "2"}},
    {{"from_node": "2", "to_node": "3"}},
    {{"from_node": "3", "to_node": "4"}},
    {{"from_node": "4", "to_node": "5"}}
  ]
}}

RETURN JSON ONLY.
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

        print("\n🔄 FULL RAW OUTPUT:\n", raw_text)

        # 🔥 Extract JSON
        cleaned = extract_json(raw_text)

        if not cleaned:
            print("❌ No JSON detected")
            return json.dumps({
                "nodes": [{"id": "1", "text": "Generation failed"}],
                "edges": []
            })

        try:
            parsed = json.loads(cleaned)

            # 🔥 Quality check
            if len(parsed.get("nodes", [])) < 4:
                print("⚠️ Weak output, regenerating...")
                return generate_flowchart_from_llm(topic + " detailed explanation")

            return json.dumps(parsed)

        except Exception as e:
            print("❌ JSON parse error:", e)
            print("❌ Broken JSON:\n", cleaned)

            return json.dumps({
                "nodes": [{"id": "1", "text": "Parsing failed"}],
                "edges": []
            })

    except Exception as e:
        print("❌ LLM request failed:", str(e))

        return json.dumps({
            "nodes": [{"id": "1", "text": "LLM error"}],
            "edges": []
        })