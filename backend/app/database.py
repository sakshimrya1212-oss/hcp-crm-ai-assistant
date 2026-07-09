import os
from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base

load_dotenv()

# DATABASE_URL examples:
#   Postgres: postgresql+psycopg2://user:pass@localhost:5432/hcp_crm
#   MySQL:    mysql+pymysql://user:pass@localhost:3306/hcp_crm
# Falls back to local SQLite so the demo runs with zero external setup.
DATABASE_URL = os.getenv("DATABASE_URL") or "sqlite:///./hcp_crm.db"

connect_args = {"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {}

engine = create_engine(DATABASE_URL, connect_args=connect_args)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
