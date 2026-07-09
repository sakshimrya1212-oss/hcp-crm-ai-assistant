import os
from typing import List, Optional
from fastapi import FastAPI, Depends, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from sqlalchemy import or_
from dotenv import load_dotenv

from . import models, schemas
from .database import engine, get_db, Base
from .agent import run_agent

load_dotenv()

Base.metadata.create_all(bind=engine)

app = FastAPI(title="HCP CRM - Log Interaction API")

origins = [os.getenv("FRONTEND_ORIGIN", "http://localhost:5173")]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/health")
def health():
    return {"status": "ok"}


# ---------------------------------------------------------------------------
# HCP search (for the "Search or select HCP..." field)
# ---------------------------------------------------------------------------

@app.get("/api/hcps", response_model=List[schemas.HCPOut])
def search_hcps(q: Optional[str] = Query(default=None), db: Session = Depends(get_db)):
    query = db.query(models.HCP)
    if q:
        like = f"%{q}%"
        query = query.filter(or_(models.HCP.name.ilike(like), models.HCP.hospital.ilike(like)))
    return query.order_by(models.HCP.name).limit(20).all()


# ---------------------------------------------------------------------------
# Interaction CRUD
# ---------------------------------------------------------------------------

@app.post("/api/interactions", response_model=schemas.InteractionOut)
def create_interaction(payload: schemas.InteractionCreate, db: Session = Depends(get_db)):
    hcp = None
    if payload.hcp_name:
        hcp = db.query(models.HCP).filter(models.HCP.name.ilike(payload.hcp_name)).first()

    interaction = models.Interaction(
        hcp_id=hcp.id if hcp else None,
        hcp_name_raw=payload.hcp_name,
        interaction_type=payload.interaction_type,
        interaction_date=payload.interaction_date,
        interaction_time=payload.interaction_time,
        attendees=payload.attendees,
        topics_discussed=payload.topics_discussed,
        materials_shared=payload.materials_shared,
        sentiment=payload.sentiment,
        source=payload.source,
    )
    db.add(interaction)
    db.commit()
    db.refresh(interaction)

    return schemas.InteractionOut(
        id=interaction.id,
        hcp_name=interaction.hcp_name_raw,
        interaction_type=interaction.interaction_type,
        interaction_date=interaction.interaction_date,
        interaction_time=interaction.interaction_time,
        attendees=interaction.attendees,
        topics_discussed=interaction.topics_discussed,
        materials_shared=interaction.materials_shared,
        sentiment=interaction.sentiment,
        source=interaction.source,
    )


@app.get("/api/interactions", response_model=List[schemas.InteractionOut])
def list_interactions(db: Session = Depends(get_db)):
    rows = db.query(models.Interaction).order_by(models.Interaction.created_at.desc()).all()
    return [
        schemas.InteractionOut(
            id=r.id,
            hcp_name=r.hcp_name_raw,
            interaction_type=r.interaction_type,
            interaction_date=r.interaction_date,
            interaction_time=r.interaction_time,
            attendees=r.attendees,
            topics_discussed=r.topics_discussed,
            materials_shared=r.materials_shared,
            sentiment=r.sentiment,
            source=r.source,
        )
        for r in rows
    ]


# ---------------------------------------------------------------------------
# Conversational logging endpoint -> LangGraph agent
# ---------------------------------------------------------------------------

@app.post("/api/chat", response_model=schemas.ChatResponse)
def chat(payload: schemas.ChatRequest):
    if not os.getenv("GROQ_API_KEY"):
        raise HTTPException(status_code=500, detail="GROQ_API_KEY is not set on the server")

    history = [m.model_dump() for m in payload.history]
    result = run_agent(payload.message, history, payload.current_form or {})

    return schemas.ChatResponse(
        reply=result["assistant_reply"],
        extracted=schemas.ExtractedFields(**result["extracted"]),
        missing_fields=result["missing_fields"],
        ready_to_save=result["ready_to_save"],
    )
