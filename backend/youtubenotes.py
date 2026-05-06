import yt_dlp
import os
import re
import requests
from yt_downloader import download_captions
from yt_cleaner import clean_text

def get_ollama_url():
    env_url = os.getenv("OLLAMA_URL")
    if env_url:
        return env_url
    if os.path.exists('/.dockerenv'):
        return "http://ollama:11434/api/generate"
    return "http://localhost:11434/api/generate"

OLLAMA_URL = get_ollama_url()
MODEL_NAME = "phi3"

def clean_vtt(vtt_path):
    text = []
    with open(vtt_path, "r", encoding="utf-8") as file:
        for line in file:
            line = line.strip()
            if not line:
                continue
            if "WEBVTT" in line:
                continue
            if "-->" in line:
                continue
            if "Kind:" in line or "Language:" in line:
                continue
            line = re.sub(r"[♪\[\]]", "", line)
            line = re.sub(r"<[^>]+>", "", line)
            if line:
                text.append(line)

    deduped = []
    for line in text:
        if not deduped or line != deduped[-1]:
            deduped.append(line)

    return " ".join(deduped)

def summarize_with_phi3(transcript):
    if len(transcript) > 3000:
        transcript = transcript[:3000]

    prompt = f"""Convert this transcript into structured learning notes.
TRANSCRIPT:
{transcript}

FORMAT:
INTRODUCTION:
- 2 lines about the topic

MAIN POINTS:
- Key point 1
- Key point 2
- Key point 3
- Key point 4

RECAP:
- 2 line summary

Rules:
- Plain text only
- No symbols like # or *"""

    response = requests.post(
        OLLAMA_URL,
        json={
            "model": MODEL_NAME,
            "prompt": prompt,
            "stream": False,
            "options": {
                "temperature": 0.3,
                "num_predict": 400,
                "num_ctx": 2048
            }
        },
        timeout=(10, 120)
    )
    response.raise_for_status()
    return response.json().get("response", "No response")

def generate_youtube_notes(url):
    print(f"📥 Fetching captions: {url}")

    vtt_file = download_captions(url)

    if not vtt_file or not os.path.exists(vtt_file):
        return "⚠️ No captions found for this video."

    print(f"✅ Captions found: {vtt_file}")

    transcript = clean_vtt(vtt_file)
    transcript = clean_text(transcript)

    print(f"📝 Transcript: {len(transcript)} chars")

    if len(transcript) < 100:
        return "⚠️ Transcript too short or empty."

    return summarize_with_phi3(transcript)