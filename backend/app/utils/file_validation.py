from fastapi import HTTPException, UploadFile
import os

from app.cv.preprocessing import ImageValidator
from app.utils.path_security import safe_filename

ALLOWED_IMAGE_TYPES = {"image/jpeg", "image/png", "image/webp"}
ALLOWED_DATA_TYPES = {
    "text/csv",
    "application/vnd.ms-excel",
    "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    "application/matlab-mat",
}
ALLOWED_DATA_EXTENSIONS = {".csv", ".xlsx", ".xls", ".mat"}

MAX_IMAGE_SIZE = 20 * 1024 * 1024  # 20 MB
MAX_DATA_SIZE = 50 * 1024 * 1024   # 50 MB


async def validate_image(file: UploadFile) -> UploadFile:
    if file.content_type not in ALLOWED_IMAGE_TYPES:
        raise HTTPException(status_code=415, detail=f"Unsupported image type: {file.content_type}")

    file.file.seek(0, 2)
    size = file.file.tell()
    file.file.seek(0)

    if size > MAX_IMAGE_SIZE:
        raise HTTPException(status_code=413, detail="Image file too large (max 20MB)")
    if size == 0:
        raise HTTPException(status_code=400, detail="Image file is empty")

    # Inspect true binary magic bytes to prevent MIME spoofing
    header = file.file.read(16)
    file.file.seek(0)
    magic_mime = ImageValidator.identify_magic_type(header)
    if magic_mime is None or magic_mime not in ALLOWED_IMAGE_TYPES:
        raise HTTPException(
            status_code=415,
            detail="File content does not match a valid JPEG, PNG, or WebP image signature.",
        )

    return file


async def validate_data_file(file: UploadFile) -> UploadFile:
    cleaned_name = safe_filename(file.filename, fallback="upload")
    ext = os.path.splitext(cleaned_name)[1].lower()

    if ext not in ALLOWED_DATA_EXTENSIONS and file.content_type not in ALLOWED_DATA_TYPES:
        raise HTTPException(status_code=415, detail=f"Unsupported data file type: {ext or file.content_type}")

    file.file.seek(0, 2)
    size = file.file.tell()
    file.file.seek(0)

    if size > MAX_DATA_SIZE:
        raise HTTPException(status_code=413, detail="Data file too large (max 50MB)")
    if size == 0:
        raise HTTPException(status_code=400, detail="Data file is empty")

    return file
