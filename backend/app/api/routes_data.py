from fastapi import APIRouter, File, UploadFile, Depends, Header, HTTPException, Query
from sqlalchemy.orm import Session
from typing import Optional

from app.schemas.data import DataInspectionResult
from app.services.data_service import inspect_data_file
from app.utils.file_validation import validate_data_file
from app.utils.path_security import safe_filename, verify_admin_passcode
from app.db.database import get_db
from app.db.models import AnalysisRecord

router = APIRouter()


@router.post("/inspect", response_model=DataInspectionResult)
async def inspect_data(data: UploadFile = File(...)):
    """
    Inspects a data file (CSV, XLSX, MAT) and returns its structure.
    """
    await validate_data_file(data)
    data_bytes = await data.read()
    cleaned_name = safe_filename(data.filename, fallback="data.csv")
    return inspect_data_file(data_bytes, cleaned_name)


@router.delete("/history")
def clear_history(
    admin_code: Optional[str] = Query(default=None),
    x_admin_code: Optional[str] = Header(default=None),
    db: Session = Depends(get_db),
):
    """Clears historical analysis records from the database (admin protected)."""
    code = x_admin_code or admin_code
    if not verify_admin_passcode(code):
        raise HTTPException(status_code=403, detail="Admin authorization required to clear history.")

    db.query(AnalysisRecord).delete()
    db.commit()
    return {"message": "Database history cleared successfully"}
