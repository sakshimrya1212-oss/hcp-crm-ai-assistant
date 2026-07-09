import os
import json
from groq import Groq

client = Groq(api_key=os.getenv("GROQ_API_KEY"))

# Model split (this is the core design decision for this assignment):
#
# - EXTRACTOR_MODEL (gemma2-9b-it): small, fast, cheap. Used for every single
#   chat turn to pull structured fields out of free text. Latency matters
#   here because it runs on every keystroke-adjacent turn in the chat panel.
#
# - REASONING_MODEL (llama-3.3-70b-versatile): bigger, slower, better at
#   long-context summarization and nuanced judgement. Only invoked when the
#   input is long (e.g. a pasted voice-note transcript) or when sentiment /
#   clinical nuance needs more careful reading than a 9B model reliably gives.
EXTRACTOR_MODEL = "openai/gpt-oss-20b"
REASONING_MODEL = "openai/gpt-oss-120b"

def call_groq(model: str, system_prompt: str, user_prompt: str, json_mode: bool = False, temperature: float = 0.2) -> str:
    kwargs = {}
    if json_mode:
        kwargs["response_format"] = {"type": "json_object"}

    completion = client.chat.completions.create(
        model=model,
        temperature=temperature,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        **kwargs,
    )
    return completion.choices[0].message.content


def call_groq_json(model: str, system_prompt: str, user_prompt: str) -> dict:
    raw = call_groq(model, system_prompt, user_prompt, json_mode=True)
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        # Defensive fallback: strip markdown fences if the model ignored json_mode
        cleaned = raw.strip().strip("`").replace("json\n", "", 1)
        return json.loads(cleaned)
