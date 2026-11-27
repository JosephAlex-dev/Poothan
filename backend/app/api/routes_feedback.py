from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel
from sqlalchemy.orm import Session
from pathlib import Path
from app.db.database import get_db
from app.db.models import AnalysisRecord, FeedbackComment
from app.utils.path_security import (
    resolve_confined_path,
    sanitize_identifier,
    sanitize_category_name,
    verify_admin_passcode,
)
from app.utils.logging import redact_secrets
import os
import shutil
import json
import uuid
import logging
from datetime import datetime, timezone
from typing import Optional, List

logger = logging.getLogger("poothan_backend.feedback")
router = APIRouter()


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


class CorrectionRequest(BaseModel):
    analysis_id: str
    corrected_food_type: str


@router.post("/correction")
async def submit_correction(req: CorrectionRequest, db: Session = Depends(get_db)):
    """
    Accepts a user correction for the food type, updates the DB,
    and moves the image into the dataset/train folder so the model can learn from it.
    """
    try:
        safe_analysis_id = sanitize_identifier(req.analysis_id, label="analysis_id")
        safe_food_type = sanitize_category_name(req.corrected_food_type).title()
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    # 1. Update the database record
    record = db.query(AnalysisRecord).filter(AnalysisRecord.id == safe_analysis_id).first()
    if not record:
        raise HTTPException(status_code=404, detail="Analysis record not found")

    old_food = record.food_type
    record.food_type = safe_food_type
    db.commit()

    # 2. Safely confine paths inside uploads and dataset/train
    backend_dir = Path(__file__).resolve().parent.parent.parent
    project_root = backend_dir.parent
    upload_dir = (backend_dir / "app" / "uploads").resolve()
    dataset_train_root = (project_root / "dataset" / "train").resolve()

    try:
        dataset_train_dir = resolve_confined_path(dataset_train_root, safe_food_type)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    dataset_train_dir.mkdir(parents=True, exist_ok=True)

    # Find the image using strictly confined paths
    moved = False
    for ext in (".jpg", ".png", ".jpeg", ".webp"):
        try:
            src_path = resolve_confined_path(upload_dir, f"{safe_analysis_id}{ext}")
            dest_path = resolve_confined_path(dataset_train_dir, f"{safe_analysis_id}{ext}")
        except ValueError:
            continue

        if src_path.is_file():
            shutil.copy2(str(src_path), str(dest_path))
            moved = True
            break

    if not moved:
        logger.warning("Original image for %s was not found in upload store.", safe_analysis_id)

    return {
        "message": "Correction saved to database and image routed to training dataset.",
        "old": old_food,
        "new": safe_food_type,
    }


# ============================================================
# Tester Suggestions & Community Feedback Box Endpoints
# ============================================================

JSON_STORE_PATH = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "data",
    "feedback_store.json",
)


def load_json_store() -> List[dict]:
    try:
        if os.path.exists(JSON_STORE_PATH):
            with open(JSON_STORE_PATH, "r", encoding="utf-8") as f:
                data = json.load(f)
                if isinstance(data, list):
                    return data
    except Exception as e:
        logger.warning("Error reading JSON feedback store: %s", redact_secrets(str(e)))
    return []


def save_json_store(comments: List[dict]):
    try:
        os.makedirs(os.path.dirname(JSON_STORE_PATH), exist_ok=True)
        with open(JSON_STORE_PATH, "w", encoding="utf-8") as f:
            json.dump(comments, f, indent=2, ensure_ascii=False)
    except Exception as e:
        logger.warning("Error saving JSON feedback store: %s", redact_secrets(str(e)))


def dump_db_to_json(db: Session):
    try:
        records = db.query(FeedbackComment).order_by(FeedbackComment.created_at.desc()).all()
        data = [
            {
                "id": r.id,
                "created_at": r.created_at.isoformat() if r.created_at else _utc_now().isoformat(),
                "author_name": r.author_name or "Anonymous Tester",
                "category": r.category or "General",
                "comment": r.comment or "",
                "status": r.status or "pending",
                "tag": r.tag or "Suggestion",
                "admin_notes": r.admin_notes,
            }
            for r in records
        ]
        save_json_store(data)
    except Exception as e:
        logger.warning("Error dumping DB to JSON: %s", redact_secrets(str(e)))


def sync_db_from_json_if_needed(db: Session):
    """
    On cold starts or ephemeral filesystem wipes,
    re-populate SQLite database with records preserved in feedback_store.json.
    """
    try:
        json_records = load_json_store()
        if not json_records:
            return

        existing_ids = {r.id for r in db.query(FeedbackComment.id).all()}
        added = False
        for item in json_records:
            item_id = item.get("id")
            if not item_id or item_id in existing_ids:
                continue

            raw_date = item.get("created_at")
            created_at_dt = _utc_now()
            if raw_date:
                try:
                    created_at_dt = datetime.fromisoformat(raw_date.replace("Z", "+00:00"))
                    if created_at_dt.tzinfo is None:
                        created_at_dt = created_at_dt.replace(tzinfo=timezone.utc)
                except Exception:
                    created_at_dt = _utc_now()

            new_comment = FeedbackComment(
                id=item_id,
                created_at=created_at_dt,
                author_name=item.get("author_name") or "Anonymous Tester",
                category=item.get("category") or "General",
                comment=(item.get("comment") or "").strip(),
                status=item.get("status", "pending"),
                tag=item.get("tag", "Suggestion"),
                admin_notes=item.get("admin_notes"),
            )
            db.add(new_comment)
            existing_ids.add(item_id)
            added = True

        if added:
            db.commit()
    except Exception as e:
        logger.warning("Error syncing DB from JSON store: %s", redact_secrets(str(e)))


class CommentCreate(BaseModel):
    author_name: Optional[str] = "Anonymous Tester"
    category: Optional[str] = "General"
    comment: str
    tag: Optional[str] = "Suggestion"


class CommentStatusUpdate(BaseModel):
    status: str  # "pending", "read", "resolved"
    admin_notes: Optional[str] = None
    admin_code: Optional[str] = None


class AdminVerifyRequest(BaseModel):
    admin_code: str


class CommentSyncItem(BaseModel):
    id: Optional[str] = None
    created_at: Optional[str] = None
    author_name: Optional[str] = "Anonymous Tester"
    category: Optional[str] = "General"
    comment: str
    status: Optional[str] = "pending"
    tag: Optional[str] = "Suggestion"
    admin_notes: Optional[str] = None


class SyncPayload(BaseModel):
    comments: List[CommentSyncItem]


@router.post("/verify-admin")
async def verify_admin(req: AdminVerifyRequest):
    """Verifies the configured admin security passcode."""
    if verify_admin_passcode(req.admin_code):
        return {"success": True, "message": "Admin authorization verified."}
    raise HTTPException(status_code=403, detail="Invalid admin code.")


@router.get("/comments")
async def get_feedback_comments(db: Session = Depends(get_db)):
    """
    Returns all tester feedback and suggestions ordered chronologically (newest first).
    Auto-restores from persistent JSON store if SQLite database was refreshed.
    """
    sync_db_from_json_if_needed(db)
    records = db.query(FeedbackComment).order_by(FeedbackComment.created_at.desc()).all()

    if records:
        dump_db_to_json(db)

    return [
        {
            "id": r.id,
            "created_at": r.created_at.isoformat() if r.created_at else None,
            "author_name": r.author_name or "Anonymous Tester",
            "category": r.category or "General",
            "comment": r.comment or "",
            "status": r.status or "pending",
            "tag": r.tag or "Suggestion",
            "admin_notes": r.admin_notes,
        }
        for r in records
    ]


@router.post("/comments")
async def create_feedback_comment(req: CommentCreate, db: Session = Depends(get_db)):
    """Creates a new suggestion/comment from a tester."""
    cleaned_comment = req.comment.strip()
    if not cleaned_comment:
        raise HTTPException(status_code=400, detail="Comment text cannot be empty.")
    if len(cleaned_comment) > 4000:
        raise HTTPException(status_code=400, detail="Comment exceeds maximum length of 4000 characters.")

    author = (req.author_name.strip() if req.author_name and req.author_name.strip() else "Anonymous Tester")[:80]
    category = (req.category.strip() if req.category and req.category.strip() else "General")[:80]
    tag = (req.tag.strip() if req.tag and req.tag.strip() else "Suggestion")[:40]

    new_record = FeedbackComment(
        id=uuid.uuid4().hex[:12],
        created_at=_utc_now(),
        author_name=author,
        category=category,
        comment=cleaned_comment,
        status="pending",
        tag=tag,
        admin_notes=None,
    )
    db.add(new_record)
    db.commit()
    db.refresh(new_record)

    dump_db_to_json(db)

    return {
        "id": new_record.id,
        "created_at": new_record.created_at.isoformat() if new_record.created_at else None,
        "author_name": new_record.author_name,
        "category": new_record.category,
        "comment": new_record.comment,
        "status": new_record.status,
        "tag": new_record.tag,
        "admin_notes": new_record.admin_notes,
    }


@router.post("/sync")
async def sync_feedback_comments(payload: SyncPayload, db: Session = Depends(get_db)):
    """Merges client-cached comments with the server database."""
    sync_db_from_json_if_needed(db)
    existing_ids = {r.id for r in db.query(FeedbackComment.id).all()}
    added = False

    for item in payload.comments[:200]:
        raw_id = item.id.strip() if item.id and item.id.strip() else uuid.uuid4().hex[:12]
        try:
            item_id = sanitize_identifier(raw_id, label="comment_id")
        except ValueError:
            item_id = uuid.uuid4().hex[:12]
        if item_id in existing_ids:
            continue

        raw_date = item.created_at
        created_at_dt = _utc_now()
        if raw_date:
            try:
                created_at_dt = datetime.fromisoformat(raw_date.replace("Z", "+00:00"))
                if created_at_dt.tzinfo is None:
                    created_at_dt = created_at_dt.replace(tzinfo=timezone.utc)
            except Exception:
                created_at_dt = _utc_now()

        comment_text = (item.comment or "").strip()[:4000]
        if not comment_text:
            continue

        new_comment = FeedbackComment(
            id=item_id,
            created_at=created_at_dt,
            author_name=(item.author_name or "Anonymous Tester")[:80],
            category=(item.category or "General")[:80],
            comment=comment_text,
            status=item.status if item.status in {"pending", "read", "resolved"} else "pending",
            tag=(item.tag or "Suggestion")[:40],
            admin_notes=item.admin_notes[:1000] if item.admin_notes else None,
        )
        db.add(new_comment)
        existing_ids.add(item_id)
        added = True

    if added:
        db.commit()
        dump_db_to_json(db)

    records = db.query(FeedbackComment).order_by(FeedbackComment.created_at.desc()).all()
    return [
        {
            "id": r.id,
            "created_at": r.created_at.isoformat() if r.created_at else None,
            "author_name": r.author_name or "Anonymous Tester",
            "category": r.category or "General",
            "comment": r.comment or "",
            "status": r.status or "pending",
            "tag": r.tag or "Suggestion",
            "admin_notes": r.admin_notes,
        }
        for r in records
    ]


@router.patch("/comments/{comment_id}/status")
async def update_comment_status(comment_id: str, req: CommentStatusUpdate, db: Session = Depends(get_db)):
    """Updates the review status of a suggestion (protected by configured admin passcode)."""
    if not verify_admin_passcode(req.admin_code):
        raise HTTPException(
            status_code=403,
            detail="Admin passcode required to modify review status.",
        )

    try:
        safe_id = sanitize_identifier(comment_id, label="comment_id")
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    record = db.query(FeedbackComment).filter(FeedbackComment.id == safe_id).first()
    if not record:
        raise HTTPException(status_code=404, detail="Comment not found.")

    valid_statuses = {"pending", "read", "resolved"}
    new_status = req.status.lower().strip()
    if new_status not in valid_statuses:
        raise HTTPException(status_code=400, detail=f"Invalid status. Must be one of {valid_statuses}")

    record.status = new_status
    if req.admin_notes is not None:
        record.admin_notes = req.admin_notes.strip()[:1000]

    db.commit()
    db.refresh(record)
    dump_db_to_json(db)

    return {
        "id": record.id,
        "created_at": record.created_at.isoformat() if record.created_at else None,
        "author_name": record.author_name,
        "category": record.category,
        "comment": record.comment,
        "status": record.status,
        "tag": record.tag,
        "admin_notes": record.admin_notes,
    }


@router.delete("/comments/{comment_id}")
async def delete_comment(comment_id: str, admin_code: Optional[str] = None, db: Session = Depends(get_db)):
    """Deletes a suggestion/comment (protected by configured admin passcode)."""
    if not verify_admin_passcode(admin_code):
        raise HTTPException(
            status_code=403,
            detail="Admin passcode required to delete comments.",
        )

    try:
        safe_id = sanitize_identifier(comment_id, label="comment_id")
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    record = db.query(FeedbackComment).filter(FeedbackComment.id == safe_id).first()
    if not record:
        raise HTTPException(status_code=404, detail="Comment not found.")

    db.delete(record)
    db.commit()
    dump_db_to_json(db)

    return {"message": "Comment removed successfully.", "id": safe_id}
