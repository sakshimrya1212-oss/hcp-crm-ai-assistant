"""Run once to populate a few sample HCPs so the search field has data:
    python seed_data.py
"""
from app.database import SessionLocal, engine, Base
from app import models

Base.metadata.create_all(bind=engine)
db = SessionLocal()

sample_hcps = [
    {"name": "Dr. Aditya Sharma", "specialty": "Cardiologist", "hospital": "Apollo Hospital, Lucknow"},
    {"name": "Dr. Meera Nair", "specialty": "Endocrinologist", "hospital": "Fortis Hospital, Lucknow"},
    {"name": "Dr. Rakesh Verma", "specialty": "General Physician", "hospital": "SGPGI, Lucknow"},
    {"name": "Dr. Priya Singh", "specialty": "Oncologist", "hospital": "KGMU, Lucknow"},
]

for h in sample_hcps:
    exists = db.query(models.HCP).filter(models.HCP.name == h["name"]).first()
    if not exists:
        db.add(models.HCP(**h))

db.commit()
db.close()
print("Seeded sample HCPs.")
