import PyPDF2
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

def extract_text_from_pdf(file_object):
    reader = PyPDF2.PdfReader(file_object)
    text = ""
    for page in reader.pages:
        text += page.extract_text() or ""
    return text

def generate_pdf_notes_stream(file_object):
    reader = PyPDF2.PdfReader(file_object)
    text = ""
    for page in reader.pages:
        text += page.extract_text() or ""

    if len(text) > 2000:
        text = text[:2000]

    prompt = f"""
Convert the following content into structured learning notes.
CONTENT:
{text}
FORMAT:
INTRODUCTION:
- 2 lines
MAIN CONTENT:
- Explain clearly in simple terms
RECAP:
- 1-2 lines
Rules:
- No symbols like # or *** 
- No heading highlighting necessary
- Plain text only
"""

    response = requests.post(
        OLLAMA_URL,
        json={
            "model": MODEL_NAME,
            "prompt": prompt,
            "stream": True,
            "options": {
                "temperature": 0.3,
                "num_predict": 500,
                "num_ctx": 2048
            }
        },
        stream=True,
        timeout=(10, 120)
    )

    response.raise_for_status()

    for line in response.iter_lines():
        if line:
            try:
                import json
                chunk = json.loads(line)
                token = chunk.get("response", "")
                if token:
                    yield token
                if chunk.get("done"):
                    break
            except:
                continue