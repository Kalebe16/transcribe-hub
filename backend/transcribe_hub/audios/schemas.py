from datetime import datetime
from pathlib import Path
from tempfile import SpooledTemporaryFile
from typing import Literal

from fastapi import Query
from pydantic import BaseModel, ConfigDict, Field

class _AudioOutput(BaseModel):
    id: int
    user_id: int
    title: str
    original_filename: str
    file: Path
    transcription: str | None = None
    created_at: datetime
    updated_at: datetime

class _AudioResp(BaseModel):
    id: int
    title: str
    original_filename: str
    transcription: str | None = None
    created_at: datetime
    updated_at: datetime

# Create Audio
class CreateAudioInput(BaseModel):
    model_config = ConfigDict(arbitrary_types_allowed=True)

    user_id: int
    title: str
    original_filename: str
    file: SpooledTemporaryFile


class CreateAudioOutput(_AudioOutput):
    pass

class CreateAudioResp(_AudioResp):
    pass

# Update Audio
class UpdateAudioBody(BaseModel):
    title: str

class UpdateAudioInput(BaseModel):
    id: int
    user_id: int
    title: str

class UpdateAudioOutput(_AudioOutput):
    pass

class UpdateAudioResp(_AudioResp):
    pass

# List Audios
class ListAudiosInput(BaseModel):
    user_id: int
    search: str | None = None
    order_by: Literal['created_at', 'title', 'file'] | None = None
    order: Literal['asc', 'desc'] | None = None
    page: int = Field(default=0, ge=0)
    page_size: int = Field(default=10, ge=1, le=100)


class ListAudiosOutput(BaseModel):
    class Audio(_AudioOutput):
        pass

    audios: list[Audio]
    total_audios: int
    page: int
    page_size: int
    total_pages: int
    previous_page: int | None = None
    next_page: int | None = None


class ListAudiosResp(BaseModel):
    class Audio(_AudioResp):
        pass

    audios: list[Audio]
    total_audios: int
    page: int
    page_size: int
    total_pages: int
    previous_page: int | None = None
    next_page: int | None = None

# Get Audio
class GetAudioByIdInput(BaseModel):
    id: int
    user_id: int

class GetAudioByIdOutput(_AudioOutput):
    pass

class GetAudioByIdResp(_AudioResp):
    pass

# Delete Audio
class DeleteAudioInput(BaseModel):
    id: int
    user_id: int


# Transcribe Audio
class TranscribeAudioInput(BaseModel):
    id: int
    user_id: int
