"""Public announcements and authenticated management endpoints."""

from datetime import date, datetime, timezone
from typing import Optional

from bson import ObjectId
from fastapi import APIRouter, Depends, HTTPException, Response
from pydantic import BaseModel, Field, field_validator, model_validator

from ..database import announcements_collection
from .auth import require_session

router = APIRouter(prefix="/announcements", tags=["announcements"])


class AnnouncementInput(BaseModel):
    message: str = Field(min_length=1, max_length=500)
    start_date: Optional[date] = None
    expiration_date: date

    @field_validator("message", mode="before")
    @classmethod
    def trim_message(cls, value):
        return value.strip() if isinstance(value, str) else value

    @model_validator(mode="after")
    def validate_dates(self):
        if self.start_date and self.start_date > self.expiration_date:
            raise ValueError("Start date must not be after expiration date")
        return self


def serialize(document):
    return {
        "id": str(document["_id"]),
        "message": document["message"],
        "start_date": document.get("start_date"),
        "expiration_date": document["expiration_date"],
    }


def document_for(announcement: AnnouncementInput):
    return {
        "message": announcement.message,
        "start_date": announcement.start_date.isoformat() if announcement.start_date else None,
        "expiration_date": announcement.expiration_date.isoformat(),
    }


def announcement_id(value: str):
    if not ObjectId.is_valid(value):
        raise HTTPException(status_code=404, detail="Announcement not found")
    return ObjectId(value)


@router.get("")
def active_announcements():
    """List announcements active today, using UTC calendar dates."""
    today = datetime.now(timezone.utc).date().isoformat()
    query = {
        "expiration_date": {"$gte": today},
        "$or": [{"start_date": None}, {"start_date": {"$lte": today}}],
    }
    return [serialize(item) for item in announcements_collection.find(query).sort("_id", -1)]


@router.get("/manage", dependencies=[Depends(require_session)])
def manage_announcements():
    """List all announcements, including scheduled and expired entries."""
    return [serialize(item) for item in announcements_collection.find().sort("_id", -1)]


@router.post("", status_code=201, dependencies=[Depends(require_session)])
def create_announcement(announcement: AnnouncementInput):
    """Create an announcement."""
    document = document_for(announcement)
    document["_id"] = announcements_collection.insert_one(document).inserted_id
    return serialize(document)


@router.put("/{id}", dependencies=[Depends(require_session)])
def update_announcement(id: str, announcement: AnnouncementInput):
    """Replace an announcement."""
    object_id = announcement_id(id)
    document = document_for(announcement)
    result = announcements_collection.update_one({"_id": object_id}, {"$set": document})
    if not result.matched_count:
        raise HTTPException(status_code=404, detail="Announcement not found")
    document["_id"] = object_id
    return serialize(document)


@router.delete("/{id}", status_code=204, dependencies=[Depends(require_session)])
def delete_announcement(id: str):
    """Delete an announcement."""
    result = announcements_collection.delete_one({"_id": announcement_id(id)})
    if not result.deleted_count:
        raise HTTPException(status_code=404, detail="Announcement not found")
    return Response(status_code=204)
