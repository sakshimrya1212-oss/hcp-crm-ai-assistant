from typing import Optional, List
from pydantic import BaseModel


class HCPOut(BaseModel):
    id: str
    name: str
    specialty: Optional[str] = None
    hospital: Optional[str] = None

    class Config:
        from_attributes = True


class InteractionCreate(BaseModel):
    hcp_name: Optional[str] = None
    interaction_type: Optional[str] = "Meeting"
    interaction_date: Optional[str] = None
    interaction_time: Optional[str] = None
    attendees: Optional[str] = None
    topics_discussed: Optional[str] = None
    materials_shared: Optional[str] = None
    sentiment: Optional[str] = None
    source: Optional[str] = "form"


class InteractionOut(InteractionCreate):
    id: str

    class Config:
        from_attributes = True


# ---- Chat / agent contracts ----

class ChatMessage(BaseModel):
    role: str  # "user" | "assistant"
    content: str


class ChatRequest(BaseModel):
    message: str
    history: List[ChatMessage] = []
    # current partial state of the form on the frontend, so the agent
    # merges new info instead of overwriting already-filled fields
    current_form: Optional[dict] = {}


class ExtractedFields(BaseModel):
    hcp_name: Optional[str] = None
    interaction_type: Optional[str] = None
    interaction_date: Optional[str] = None
    interaction_time: Optional[str] = None
    attendees: Optional[str] = None
    topics_discussed: Optional[str] = None
    materials_shared: Optional[str] = None
    sentiment: Optional[str] = None


class ChatResponse(BaseModel):
    reply: str
    extracted: ExtractedFields
    missing_fields: List[str] = []
    ready_to_save: bool = False
