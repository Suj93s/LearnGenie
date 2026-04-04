import json
import re

def extract_valid_json(text):

    try:
        return json.loads(text)
    except:
        match = re.search(r"\{.*\}", text, re.DOTALL)

        if match:
            return json.loads(match.group())

        raise Exception("Could not parse valid JSON from LLM output.")
    
def enforce_sequential_edges(data):
    nodes = data.get("nodes", [])
    edges = []
    for i in range(len(nodes) - 1):
        edges.append({"from_node": str(i + 1), "to_node": str(i + 2)})
    data["edges"] = edges
    return data