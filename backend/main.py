import json
import re
from fastapi import FastAPI, HTTPException, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from pdf_parser import extract_text_from_pdf
from lesson_flow import generate_lesson_flow
from notes_generator import generate_notes
from activity_generator import generate_activity
from duration_logic import calculate_target_words
from summariser import summarize_long_text, clean_text
from flowchart_module.app.services.llm_service import generate_flowchart_from_llm
app = FastAPI()

# ✅ CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ✅ Input model
class UserInput(BaseModel):
    text: str
    duration: int = 45

class LessonPlanInput(BaseModel):
    topic: str
    duration: int


# 🔥 CLEAN COMMAND DETECTION
def detect_command(text):
    text_lower = text.lower().strip()

    # FLOWCHART
    if "@flowchart" in text_lower or "flowchart" in text_lower or "@flow" in text_lower:
        topic = text_lower.replace("@flowchart", "").replace("@flow", "").replace("flowchart", "")
        return topic.strip(), "flowchart"

    # ACTIVITIES
    if "@activities" in text_lower or "@activity" in text_lower or "activity" in text_lower:
        topic = re.sub(r"@activities|@activity|activity", "", text_lower)
        return topic.strip(), "activities"

    # LESSON
    if "@lesson" in text_lower or "lesson" in text_lower or "plan" in text_lower:
        topic = re.sub(r"@\S+", "", text)
        return topic.strip(), "lesson"

    # DEFAULT
    return text.strip(), "notes"


# 📄 PDF Upload
@app.post("/upload_pdf")
async def upload_pdf(file: UploadFile = File(...)):
    text = extract_text_from_pdf(file.file)

    MAX_CHARS = 5000
    if len(text) > MAX_CHARS:
        text = text[:MAX_CHARS]

    text = clean_text(text)

    if len(text.split()) > 300:
        topic = summarize_long_text(text)
    else:
        topic = text

    topic = topic[:200]

    return {"topic_text": topic}


# 🔄 Flowchart Validation
def validate_flowchart(data):
    valid_nodes = []

    for node in data.get("nodes", []):
        text = str(node.get("text", "")).strip()

        if not text or text.lower() in ["undefined", "null"]:
            continue

        valid_nodes.append({
            "id": str(len(valid_nodes) + 1),
            "text": text.replace('"', "'")
        })

    edges = []
    for i in range(len(valid_nodes) - 1):
        edges.append({
            "from_node": str(i + 1),
            "to_node": str(i + 2)
        })

    return {"nodes": valid_nodes, "edges": edges}


# 🚀 MAIN GENERATE (NORMAL)
@app.post("/generate")
def generate(data: UserInput):
    try:
        time_data = calculate_target_words(data.duration)
        target_words = time_data["target_words"]

        topic, command = detect_command(data.text)
        print(f"INPUT: {data.text} → COMMAND: {command}")

        topic = clean_text(topic)

        if len(topic.split()) > 10:
            topic = summarize_long_text(topic)

        topic = topic[:200]

        if not topic:
            raise HTTPException(status_code=400, detail="Topic cannot be empty")

        print(f"📝 Processing: '{topic}' | Command: {command}")

        # 🔥 FLOWCHART
        if command == "flowchart":
            raw = generate_flowchart_from_llm(topic)
            print("🔥 RAW LLM OUTPUT:", raw)

            import re

            try:
                match = re.search(r'\{.*\}', raw, re.DOTALL)

                if match:
                    parsed = json.loads(match.group())
                    parsed = validate_flowchart(parsed)
                else:
                    parsed = {"nodes": [], "edges": []}

            except Exception:
                parsed = {"nodes": [], "edges": []}

            return {
                "type": "flowchart",
                "data": parsed
            }

        # 🔥 ACTIVITIES
        elif command == "activities":
            result = generate_activity(topic)
            return {
                "type": "activity",
                "data": result
            }

        # 🔥 NOTES
        else:
            print(f"📚 Generating notes for '{topic}' ({target_words} words)")
            notes = generate_notes(topic, target_words)

            return {
                "type": "notes",
                "data": notes,
                "structure": time_data,
                "word_count": len(notes.split())
            }

    except Exception as e:
        print(f"❌ Error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


# ⚡ STREAMING
@app.post("/generate-stream")
def generate_stream(data: UserInput):
    try:
        time_data = calculate_target_words(data.duration)
        target_words = time_data["target_words"]

        topic, command = detect_command(data.text)
        print(f"INPUT: {data.text} → COMMAND: {command}")

        topic = clean_text(topic)

        if len(topic.split()) > 10:
            topic = summarize_long_text(topic)

        topic = topic[:200]

        if not topic:
            raise HTTPException(status_code=400, detail="Topic cannot be empty")

        print(f"⚡ Streaming: '{topic}' | Command: {command}")

        def stream():

            # 🔥 ACTIVITIES
            if command == "activities":
                result = generate_activity(topic)
                yield json.dumps(result)
                return

            # 🔥 FLOWCHART
            elif command == "flowchart":
                yield "Flowchart streaming not implemented yet."
                return

            # 🔥 NOTES
            else:
                from notes_generator import generate_notes_stream
                for chunk in generate_notes_stream(topic, target_words):
                    yield chunk

        return StreamingResponse(stream(), media_type="text/plain")

    except Exception as e:
        print(f"❌ Stream error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))
    
@app.post("/generate-lesson-plan")
def generate_lesson_plan_api(data: LessonPlanInput):

    topic = data.topic
    duration = data.duration

    lesson = generate_lesson_flow(topic, duration)

    return {
        "type": "lesson_plan",
        "data": lesson
    }

@app.get("/debug-ollama")
def debug_ollama():
    import requests, os
    url = os.getenv("OLLAMA_URL", "http://ollama:11434/api/generate")
    try:
        r = requests.post(url, json={
            "model": "phi3",
            "prompt": "say hello",
            "stream": False
        }, timeout=60)
        return {"status": r.status_code, "response": r.json()}
    except Exception as e:
        return {"error": str(e), "url": url}
    
# ❤️ HEALTH CHECK
@app.get("/")
def root():
    return {
        "status": "LearnGenie API running ✅",
        "features": ["notes", "flowchart", "activities"]
    }


# ▶ RUN
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)