from email.mime import text  # 👈 UNUSED - can remove
import json
import re
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from fastapi import UploadFile, File
from pdf_parser import extract_text_from_pdf
from notes_generator import generate_notes  # ✅ Fixed version from earlier
from activity_generator import generate_activity
from duration_logic import calculate_target_words
from summariser import summarize_long_text, clean_text
from flowchart_module.app.services.llm_service import generate_flowchart_from_llm
from flowchart_module.app.utils.parser import extract_valid_json
from fastapi import FastAPI, HTTPException
from fastapi.responses import StreamingResponse
app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class UserInput(BaseModel):
    text: str
    duration: int = 45

import re

def detect_command(text):
    text_lower = text.lower()

    # -------- SMART DETECTION --------
    if "flow" in text_lower or "chart" in text_lower:
        topic = text_lower.replace("@flowchart", "").replace("@flow", "").replace("@chart", "")
        return topic.strip(), "flowchart"

    if "activ" in text_lower or "task" in text_lower or "exercise" in text_lower:
        topic = re.sub(r"@?\s*(activities|activity|act|activites|activitie)?", "", text_lower)
        return topic.strip(), "activities"

    return text.strip(), "notes"

    # -------- ACTIVITIES --------
    if re.search(r"@\s*(activity|activities|act)\b", text_lower):
        topic = re.sub(
            r"@\s*(activity|activities|act)\b[:\s]*",
            "",
            text,
            flags=re.IGNORECASE
        ).strip()
        return topic, "activities"

    # -------- END-BASED DETECTION --------
    if text_lower.endswith("flowchart") or text_lower.endswith("flow chart"):
        topic = re.sub(r"(flowchart|flow chart)$", "", text, flags=re.IGNORECASE).strip()
        return topic, "flowchart"

    if text_lower.endswith("activity") or text_lower.endswith("activities"):
        topic = re.sub(r"(activity|activities)$", "", text, flags=re.IGNORECASE).strip()
        return topic, "activities"

    # -------- DEFAULT --------
    return text.strip(), "notes"

@app.post("/upload_pdf")
async def upload_pdf(file: UploadFile = File(...)):
    text = extract_text_from_pdf(file.file)
    
    # Only take first part of PDF
    MAX_CHARS = 5000  # safe for phi3
    if len(text) > MAX_CHARS:
        text = text[:MAX_CHARS]
    
    text = clean_text(text)
    
    if len(text.split()) > 300:
        topic = summarize_long_text(text)
    else:
        topic = text
    
    # Safety cap
    topic = topic[:200]
    
    return {"topic_text": topic}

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

@app.post("/generate")
def generate(data: UserInput):
    try:
        # 👈 FIXED: Single time_data calculation
        time_data = calculate_target_words(data.duration)
        target_words = time_data["target_words"]
        
        topic, command = detect_command(data.text)
        
        # Clean pasted text / transcript
        topic = clean_text(topic)
        
        # Summarize long input
        if len(topic.split()) > 10:
            topic = summarize_long_text(topic)
        
        # Safety cap so generator stays fast
        topic = topic[:200]
        
        if not topic:
            raise HTTPException(status_code=400, detail="Topic cannot be empty")
        
        print(f"📝 Processing: '{topic}' | Command: {command} | Words: {target_words}")
        
        if command == "flowchart":
            raw = generate_flowchart_from_llm(topic)
            print(f"🔄 Raw flowchart: {raw[:200]}...")  # 👈 DEBUG LOG
            
            try:
                parsed = json.loads(raw)
                parsed = validate_flowchart(parsed)
            except Exception as e:
                print(f"❌ Flowchart parse error: {e}")
                parsed = {"nodes": [], "edges": []}
            
            return {
                "type": "flowchart",
                "data": parsed
            }
            
        elif command == "activities":
            activity = generate_activity(topic)
            return {
                "type": "activity",
                "data": activity
            }
            
        else:  # notes ✅
            print(f"📚 Generating notes for '{topic}' ({target_words} words)")
            notes = generate_notes(topic, target_words)
            
            return {
                "type": "notes",
                "data": notes,
                "structure": time_data,
                "word_count": len(notes.split())
            }
            
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ Error generating: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"Generation failed: {str(e)}"
        )

@app.post("/generate-stream")
def generate_stream(data: UserInput):
    try:
        time_data = calculate_target_words(data.duration)
        target_words = time_data["target_words"]

        topic, command = detect_command(data.text)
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
                from activity_generator import generate_activity
                result = generate_activity(topic)
                yield result
                return   # ✅ VERY IMPORTANT

            # 🔥 FLOWCHART
            elif command == "flowchart":
                yield "Flowchart streaming not implemented yet."
                return

            # 🔥 DEFAULT → NOTES
            else:
                from notes_generator import generate_notes_stream
                for chunk in generate_notes_stream(topic, target_words):
                    yield chunk

        return StreamingResponse(stream(), media_type="text/plain")

    except Exception as e:
        print(f"❌ Stream error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

# Health check
@app.get("/")
def root():
    return {"status": "LearnGenie API running ✅", "features": ["notes", "flowchart", "activities"]}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)