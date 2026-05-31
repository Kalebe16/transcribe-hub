from datetime import datetime
from pathlib import Path

from pydantic import BaseModel, EmailStr


class User(BaseModel):
    id: int | None = None
    email: EmailStr
    password_hash: str
    created_at: datetime


class Audio(BaseModel):
    id: int | None = None
    user_id: int
    title: str
    original_filename: str
    file: Path
    transcription: str | None = None
    created_at: datetime
    updated_at: datetime
