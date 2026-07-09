import uuid
from datetime import datetime
from sqlalchemy import Column, String, DateTime, ForeignKey, Text, Enum
from sqlalchemy.orm import relationship
from .database import Base
import enum


def gen_id():
    return str(uuid.uuid4())


class InteractionType(str, enum.Enum):
    meeting = "Meeting"
    call = "Call"
    email = "Email"
    conference = "Conference"
    sample_drop = "Sample Drop"


class Sentiment(str, enum.Enum):
    positive = "Positive"
    neutral = "Neutral"
    negative = "Negative"


class HCP(Base):
    __tablename__ = "hcps"

    id = Column(String, primary_key=True, default=gen_id)
    name = Column(String, nullable=False, index=True)
    specialty = Column(String, nullable=True)
    hospital = Column(String, nullable=True)

    interactions = relationship("Interaction", back_populates="hcp")


class Interaction(Base):
    __tablename__ = "interactions"

    id = Column(String, primary_key=True, default=gen_id)
    hcp_id = Column(String, ForeignKey("hcps.id"), nullable=True)
    hcp_name_raw = Column(String, nullable=True)  # fallback if HCP not matched to a record yet

    interaction_type = Column(String, default=InteractionType.meeting.value)
    interaction_date = Column(String, nullable=True)  # ISO date string, kept as string for simplicity
    interaction_time = Column(String, nullable=True)

    attendees = Column(Text, nullable=True)          # comma separated
    topics_discussed = Column(Text, nullable=True)
    materials_shared = Column(Text, nullable=True)    # comma separated
    sentiment = Column(String, nullable=True)

    source = Column(String, default="form")  # "form" or "chat"
    created_at = Column(DateTime, default=datetime.utcnow)

    hcp = relationship("HCP", back_populates="interactions")
