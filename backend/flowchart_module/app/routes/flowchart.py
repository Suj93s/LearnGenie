from tracemalloc import start
import json
from fastapi import APIRouter, HTTPException

from models.schemas import FlowchartRequest
from app.services.llm_service import generate_flowchart_from_llm
from app.utils.parser import extract_valid_json, enforce_sequential_edges

router = APIRouter()


@router.post("/generate")
async def generate_flowchart(request: FlowchartRequest):

    try:
        parsed = json.loads(generate_flowchart_from_llm(request.input_text))
        parsed = enforce_sequential_edges(parsed)
        return {"nodes": parsed.get("nodes", []), "edges": parsed.get("edges", [])}

    except Exception as e:

        raise HTTPException(status_code=500, detail=str(e))