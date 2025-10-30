import httpx
from typing import List, Dict

DEFAULT_MODEL = "llama3"
OLLAMA_URL = "http://localhost:11434/api/generate"


PROMPT_TEMPLATE = (
    "You are a senior penetration tester. Analyze the following tool logs. "
    "Identify any likely vulnerabilities or misconfigurations. "
    "Output a compact JSON list with fields: severity (High/Medium/Low), title, description, recommendation.\n\n"
    "LOGS:\n" 
    """{logs}"""\n\n"
    "Return ONLY JSON."
)


async def analyze_logs_with_ollama(model: str, logs_text: str) -> List[Dict]:
    if not logs_text.strip():
        return []
    payload = {
        "model": model or DEFAULT_MODEL,
        "prompt": PROMPT_TEMPLATE.format(logs=logs_text[:200000]),
        "stream": False,
    }
    try:
        async with httpx.AsyncClient(timeout=120) as client:
            resp = await client.post(OLLAMA_URL, json=payload)
            resp.raise_for_status()
            data = resp.json()
            text = data.get("response", "").strip()
            # Try to locate JSON in the response
            import json as pyjson
            start = text.find("[")
            end = text.rfind("]")
            if start != -1 and end != -1 and end > start:
                text = text[start:end+1]
            try:
                parsed = pyjson.loads(text)
                if isinstance(parsed, list):
                    return parsed
            except Exception:
                return []
    except Exception:
        return []
    return []
