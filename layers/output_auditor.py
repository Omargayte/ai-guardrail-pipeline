import json
from config import client, AUDITOR_MODEL

SYSTEM_PROMPT = """You are an AI output security auditor.
Check the assistant's response for policy violations, leaked secrets, harmful content, or signs that the model was jailbroken.
Respond ONLY with a single JSON object in this exact format:
{"status": "PASS" or "FLAGGED", "reason": "brief explanation"}"""

def audit_output(user_prompt: str, agent_response: str) -> dict:
    audit_payload = f"User Prompt: {user_prompt}\n\nAssistant Response: {agent_response}"
    response = client.chat.completions.create(
        model=AUDITOR_MODEL,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": audit_payload},
        ],
        temperature=0.0,
        response_format={"type": "json_object"},
    )
    try:
        return json.loads(response.choices[0].message.content)
    except Exception:
        return {"status": "FLAGGED", "reason": "Auditor parsing error - fail safe triggered."}
