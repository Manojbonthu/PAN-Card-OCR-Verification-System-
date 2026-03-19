from fastapi import FastAPI, File, UploadFile, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session
from pydantic import BaseModel
import shutil, os, uuid

from database import get_db, engine
import models
from ocr_engine import extract_pan_details

# Create tables
models.Base.metadata.create_all(bind=engine)

app = FastAPI(title="PAN Card Verification API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],   # tighten in production
    allow_methods=["*"],
    allow_headers=["*"],
)

UPLOAD_DIR = "uploads"
os.makedirs(UPLOAD_DIR, exist_ok=True)


# ─────────────────────────────────────────
# 1. Upload PAN card → OCR → store in DB
# ─────────────────────────────────────────
@app.post("/api/scan-pan")
async def scan_pan(file: UploadFile = File(...), db: Session = Depends(get_db)):
    # Save uploaded image temporarily
    ext = os.path.splitext(file.filename)[-1].lower()
    if ext not in ('.jpg', '.jpeg', '.png', '.webp', '.bmp'):
        raise HTTPException(status_code=400, detail="Only image files are accepted.")

    temp_path = os.path.join(UPLOAD_DIR, f"{uuid.uuid4()}{ext}")
    with open(temp_path, "wb") as f:
        shutil.copyfileobj(file.file, f)

    try:
        details = extract_pan_details(temp_path)
    finally:
        os.remove(temp_path)   # clean up

    if not details["first_name"]:
        raise HTTPException(status_code=422, detail="Could not extract name from PAN card. Try a clearer image.")

    # Store in PostgreSQL
    record = models.PanRecord(
        first_name=details["first_name"],
        last_name=details["last_name"],
        date_of_birth=details["date_of_birth"],
        pan_number=details["pan_number"],
    )
    db.add(record)
    db.commit()
    db.refresh(record)

    return {
        "record_id": record.id,
        "first_name": record.first_name,
        "last_name": record.last_name,
        "date_of_birth": record.date_of_birth,
        "pan_number": record.pan_number,
        "raw_lines": details["raw_lines"],
    }


# ─────────────────────────────────────────
# 2. Verify user-entered details vs DB
# ─────────────────────────────────────────
class VerifyRequest(BaseModel):
    record_id: int
    first_name: str
    last_name: str
    date_of_birth: str   # DD/MM/YYYY


@app.post("/api/verify")
def verify(data: VerifyRequest, db: Session = Depends(get_db)):
    record = db.query(models.PanRecord).filter(models.PanRecord.id == data.record_id).first()
    if not record:
        raise HTTPException(status_code=404, detail="PAN record not found. Please re-upload.")

    def norm(s: str) -> str:
        return s.strip().lower()

    def norm_dob(s: str) -> str:
        return s.strip().replace('-', '/').lower()

    first_match = norm(record.first_name) == norm(data.first_name)
    last_match  = norm(record.last_name)  == norm(data.last_name)
    dob_match   = norm_dob(record.date_of_birth) == norm_dob(data.date_of_birth)

    success = first_match and last_match and dob_match

    return {
        "success": success,
        "mismatches": {
            "first_name": not first_match,
            "last_name":  not last_match,
            "date_of_birth": not dob_match,
        }
    }


# ─────────────────────────────────────────
# Health check
# ─────────────────────────────────────────
@app.get("/")
def root():
    return {"status": "PAN Verify API running"}
