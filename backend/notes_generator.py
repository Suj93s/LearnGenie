import requests
import json
import os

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

def stream_ollama(prompt):
    """Streams response from Ollama with error handling"""
    try:
        response = requests.post(
            OLLAMA_URL,
            json={
                "model": MODEL_NAME,
                "prompt": prompt,
                "stream": True,
                "options": {
                    "temperature": 0.4,
                    "num_predict": 1200,
                    "num_ctx": 4096
                }
            },
            stream=True,
            timeout=110  # 👈 Increased timeout for longer content
        )
        
        response.raise_for_status()

        for line in response.iter_lines():
            if line:
                try:
                    data = json.loads(line.decode("utf-8"))
                    yield data.get("response", "")
                except json.JSONDecodeError:
                    continue
                    
    except requests.exceptions.ConnectionError:
        yield f"❌ Error: Cannot connect to Ollama at {OLLAMA_URL}. Is it running?"
    except requests.exceptions.HTTPError as e:
        if e.response.status_code == 404:
            yield f"❌ Error: Model '{MODEL_NAME}' not found. Run 'ollama pull {MODEL_NAME}' first."
        else:
            yield f"❌ Error: {str(e)}"
    except Exception as e:
        yield f"❌ Error generating: {str(e)}"

def generate_notes_stream(topic, target_words):
    intro_words = int(target_words * 0.15)
    concept_words = int(target_words * 0.43)
    example_words = int(target_words * 0.20)
    activity_words = int(target_words * 0.12)
    recap_words = int(target_words * 0.10)
    """Generates streaming notes with target word count"""
    prompt = f"""You are an expert teacher creating a complete lecture.

TOPIC: {topic}

Structure (exact headings):
1. INTRODUCTION: Write more than {intro_words} words.
2. CONCEPT EXPLANATION: Write more than {concept_words} words. This must be the longest section.
3. EXAMPLES: Write more than {example_words} words.
4. ACTIVITIES: Write more than {activity_words} words.
5. RECAP: Write more than {recap_words} words.)

REQUIREMENTS:
- Total ~{target_words} words
- minimum of 400 words
-{target_words * 0.43} / 43 percent of target words is for concept explanation section
- Natural spoken style, teacher style, knowledgeable 
- Clear, step-by-step explanations
- Practical examples
- 1-3 activities for students
- Smooth transitions

Output ONLY the lecture with headings. No intro text.
STRICT FORMAT RULES:
- Do NOT use #, *, quotes, or markdown symbols
- Do NOT use bullet points with symbols like *, -, #
- Use plain text only
- Use simple headings like this only(i dont need any symbols) :
INTRODUCTION
CONCEPT EXPLANATION
EXAMPLES
ACTIVITIES
RECAP
- Leave one blank line between sections
- Write in clean paragraph format
- No special characters or decorations"""

    print(f"⏳ Generating notes ({target_words} words): {topic}")
    return stream_ollama(prompt)

def generate_notes(topic: str, target_words: int) -> str:
    """Main function - collects full stream into string"""
    full_notes = ""
    try:
        for chunk in generate_notes_stream(topic, target_words):
            full_notes += chunk
        
        word_count = len(full_notes.split())
        print(f"✅ Notes generated: {word_count} words")
        
        if word_count < target_words * 0.7:  # Warning if too short
            print(f"⚠️ Notes short ({word_count}/{target_words} words)")
        
        return full_notes
        
    except Exception as e:
        error_msg = f"❌ Notes failed: {str(e)}"
        print(error_msg)
        return error_msg

if __name__ == "__main__":
    topic = input("Enter topic: ")
    words = int(input("Target words (e.g. 3000): "))
    
    notes = generate_notes(topic, words)
    
    with open("notes_output.txt", "w", encoding="utf-8") as f:
        f.write(notes)
    
    print(f"\n✅ Saved to notes_output.txt ({len(notes.split())} words)")