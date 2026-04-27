import os
import uuid
from typing import Literal

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy.orm import Session

from ..auth import get_current_user
from ..config import settings
from ..database import get_db
from ..models import User
from ..schemas import UploadResponse
from ..services.csv_parser import ingest_csv
from ..services.pdf_parser import ingest_pdf

router = APIRouter()

VALID_SOURCES = {"amazon", "blinkit", "bigbasket", "reliance"}


@router.post("/upload", response_model=UploadResponse)
async def upload_file(
    source: Literal["amazon", "blinkit", "bigbasket", "reliance"] = Form(...),
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current: User = Depends(get_current_user),
):
    if source not in VALID_SOURCES:
        raise HTTPException(400, f"source must be one of {VALID_SOURCES}")

    ext = os.path.splitext(file.filename or "")[1].lower()
    if ext not in {".csv", ".pdf"}:
        raise HTTPException(400, "Only .csv and .pdf are accepted")

    saved_name = f"{current.id}_{uuid.uuid4().hex}{ext}"
    saved_path = os.path.join(settings.UPLOAD_DIR, saved_name)
    with open(saved_path, "wb") as f:
        f.write(await file.read())

    if ext == ".csv":
        rows = ingest_csv(db, current.id, source, saved_path)
    else:
        rows = ingest_pdf(db, current.id, source, saved_path)

    return UploadResponse(saved_filename=saved_name, source=source, rows_ingested=rows)
