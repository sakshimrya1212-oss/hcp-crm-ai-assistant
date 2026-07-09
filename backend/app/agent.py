"""
LangGraph agent that powers the "AI Assistant" chat panel on the
Log HCP Interaction screen.

Flow:

    START
      |
      v
  classify_input  -- decides if this is a long dictation/voice-note style
      |                message (needs summarizing) or a normal short chat turn
      |
      +--(long)--> summarize --+
      |                        |
      +--(short)----------------+--> extract_fields --> validate --> respond --> END

Two Groq models are used deliberately (see groq_client.py for rationale):
  - gemma2-9b-it            -> extract_fields, respond   (fast, cheap, every turn)
  - llama-3.3-70b-versatile -> summarize                 (only for long/messy input)
"""

from typing import TypedDict, List, Optional
from langgraph.graph import StateGraph, END

from .groq_client import call_groq, call_groq_json, EXTRACTOR_MODEL, REASONING_MODEL

REQUIRED_FIELDS = ["hcp_name", "interaction_type"]
ALL_FIELDS = [
    "hcp_name",
    "interaction_type",
    "interaction_date",
    "interaction_time",
    "attendees",
    "topics_discussed",
    "materials_shared",
    "sentiment",
]

LONG_INPUT_WORD_THRESHOLD = 60  # ~ dictated voice-note territory


class AgentState(TypedDict, total=False):
    user_input: str
    history: List[dict]           # [{role, content}, ...]
    current_form: dict            # already-filled fields from the frontend form
    condensed_input: str          # output of summarize node (or raw input if skipped)
    extracted: dict
    missing_fields: List[str]
    assistant_reply: str
    ready_to_save: bool


# ---------------------------------------------------------------------------
# Nodes
# ---------------------------------------------------------------------------

def classify_input(state: AgentState) -> AgentState:
    word_count = len(state["user_input"].split())
    state["_is_long"] = word_count >= LONG_INPUT_WORD_THRESHOLD
    return state


def summarize(state: AgentState) -> AgentState:
    """Only runs for long, voice-note-style dictations. Uses the bigger
    reasoning model to compress rambling speech into clean discussion points
    without losing clinically-relevant detail (drug names, patient segment,
    objections raised, sentiment)."""
    system_prompt = (
        "You are a pharma field-force assistant. The user will paste a rough, "
        "possibly rambling transcript of a voice note describing a meeting with "
        "a healthcare professional (HCP). Rewrite it as 2-4 tight sentences "
        "capturing: who was met, what was discussed (drugs/products, patient "
        "segments, objections), what materials were shared, and the HCP's "
        "sentiment. Do not invent facts that are not present. Plain text only."
    )
    condensed = call_groq(REASONING_MODEL, system_prompt, state["user_input"], temperature=0.1)
    state["condensed_input"] = condensed.strip()
    return state


def skip_summarize(state: AgentState) -> AgentState:
    state["condensed_input"] = state["user_input"]
    return state


def extract_fields(state: AgentState) -> AgentState:
    """Fast structured extraction on every turn. Merges into whatever the
    frontend form already has filled in -- the agent should never blank out
    a field the rep already confirmed."""
    system_prompt = (
        "You extract structured HCP-interaction data from a field rep's message. "
        "Return ONLY a JSON object with these keys (use null if not mentioned): "
  "hcp_name, interaction_type (one of: Meeting, Call, Email, Conference, "
"Sample Drop), interaction_date (YYYY-MM-DD or null), interaction_time "
"(STRICT 24-hour HH:MM format, e.g. 15:30 for 3:30 PM, or null if not "
"mentioned -- never use AM/PM in this field), attendees (comma-separated names or null), "
        "topics_discussed (short summary string or null), materials_shared "
        "(comma-separated or null), sentiment (Positive, Neutral, or Negative, "
        "or null). Do not fabricate values that are not stated or clearly implied."
    )
    history_txt = "\n".join(f"{m['role']}: {m['content']}" for m in state.get("history", [])[-6:])
    current_form_txt = str(state.get("current_form") or {})

    user_prompt = (
        f"Conversation so far:\n{history_txt}\n\n"
        f"Fields already captured in the form (do not overwrite unless the new "
        f"message clearly updates them): {current_form_txt}\n\n"
        f"Latest message to extract from:\n{state['condensed_input']}"
    )

    extracted = call_groq_json(EXTRACTOR_MODEL, system_prompt, user_prompt)

    # merge: new non-null values win, otherwise keep whatever the form already had
    merged = dict(state.get("current_form") or {})
    for k in ALL_FIELDS:
        v = extracted.get(k)
        if v:
            merged[k] = v
    state["extracted"] = merged
    return state


def validate(state: AgentState) -> AgentState:
    extracted = state["extracted"]
    missing = [f for f in REQUIRED_FIELDS if not extracted.get(f)]
    state["missing_fields"] = missing
    state["ready_to_save"] = len(missing) == 0
    return state


def respond(state: AgentState) -> AgentState:
    system_prompt = (
        "You are a friendly, concise AI assistant inside a pharma CRM's "
        "'Log HCP Interaction' screen. Given the fields captured so far and any "
        "missing required fields, write a short reply (1-2 sentences) to the "
        "field rep: confirm what was understood, and if something required is "
        "missing (hcp_name or interaction_type), ask ONE clear follow-up "
        "question for it. If nothing is missing, confirm the interaction is "
        "ready to log. No preamble, no markdown."
    )
    user_prompt = (
        f"Captured fields: {state['extracted']}\n"
        f"Missing required fields: {state['missing_fields']}"
    )
    reply = call_groq(EXTRACTOR_MODEL, system_prompt, user_prompt, temperature=0.4)
    state["assistant_reply"] = reply.strip()
    return state


def route_after_classify(state: AgentState):
    return "summarize" if state.get("_is_long") else "skip_summarize"


# ---------------------------------------------------------------------------
# Graph assembly
# ---------------------------------------------------------------------------

def build_agent():
    graph = StateGraph(AgentState)

    graph.add_node("classify_input", classify_input)
    graph.add_node("summarize", summarize)
    graph.add_node("skip_summarize", skip_summarize)
    graph.add_node("extract_fields", extract_fields)
    graph.add_node("validate", validate)
    graph.add_node("respond", respond)

    graph.set_entry_point("classify_input")
    graph.add_conditional_edges(
        "classify_input",
        route_after_classify,
        {"summarize": "summarize", "skip_summarize": "skip_summarize"},
    )
    graph.add_edge("summarize", "extract_fields")
    graph.add_edge("skip_summarize", "extract_fields")
    graph.add_edge("extract_fields", "validate")
    graph.add_edge("validate", "respond")
    graph.add_edge("respond", END)

    return graph.compile()


# compiled once at import time, reused across requests
hcp_agent = build_agent()


def run_agent(user_input: str, history: list, current_form: dict) -> AgentState:
    initial_state: AgentState = {
        "user_input": user_input,
        "history": history,
        "current_form": current_form or {},
    }
    return hcp_agent.invoke(initial_state)
