import asyncio
import math
import os
from datetime import UTC, datetime
from pathlib import Path
from typing import BinaryIO
from uuid import uuid4

from faster_whisper import WhisperModel
import httpx

from transcribe_hub.audios.schemas import (
    CreateAudioInput,
    CreateAudioOutput,
    DeleteAudioInput,
    GetAudioByIdInput,
    GetAudioByIdOutput,
    ListAudiosInput,
    ListAudiosOutput,
    TranscribeAudioInput,
    UpdateAudioInput,
    UpdateAudioOutput,
)
from transcribe_hub.entities import Audio
from transcribe_hub.repos import AudiosSQLRepo, Page, RepoResp, RepoStatus

AUDIOS_DIR = Path(os.environ['AUDIOS_DIR'])
AUDIO_CHUNK_SIZE = 1024 * 1024  # 1MB


class CreateAudioError(Exception):
    pass


class AudioNotFoundError(Exception):
    pass

class AudioTitleDuplicatedError(Exception):
    pass

class UpdateAudioError(Exception):
    pass


class AudioFileInvalidError(Exception):
    pass

class GetAudioError(Exception):
    pass

class ListAudiosError(Exception):
    pass


class DeleteAudioError(Exception):
    pass


class AudiosUC:
    def __init__(self, audios_repo: AudiosSQLRepo) -> None:
        self.audios_repo = audios_repo

    async def create(self, input: CreateAudioInput) -> CreateAudioOutput:
        is_wav = _looks_like_wav(file=input.file)
        is_mp3 = _looks_like_mp3(file=input.file)
        if not is_wav and not is_mp3:
            raise AudioFileInvalidError()

        if is_wav:
            suffix = 'wav'
        elif is_mp3:
            suffix = 'mp3'
        output_file = AUDIOS_DIR.joinpath(f'{uuid4()}.{suffix}')
        with output_file.open('wb') as file:
            while chunk := input.file.read(AUDIO_CHUNK_SIZE):
                file.write(chunk)

        now = datetime.now(UTC)
        create_resp: RepoResp = await self.audios_repo.create(
            Audio(
                user_id=input.user_id,
                original_filename=input.original_filename,
                file=output_file,
                title=input.title,
                created_at=now,
                updated_at=now,
            )
        )
        if not create_resp.ok:
            if create_resp.status == RepoStatus.DUPLICATED:
                if 'title' in create_resp.constraint:
                    raise AudioTitleDuplicatedError()

            raise CreateAudioError()
        audio: Audio = create_resp.data

        return CreateAudioOutput(
            id=audio.id,
            user_id=audio.user_id,
            title=audio.title,
            original_filename=audio.original_filename,
            file=audio.file,
            transcription=audio.transcription,
            created_at=audio.created_at,
            updated_at=audio.updated_at
        )

    async def update(self, input: UpdateAudioInput) -> UpdateAudioOutput:
        get_resp: RepoResp = await self.audios_repo.get_by_id_and_user_id(
            id=input.id, user_id=input.user_id
        )
        if not get_resp.ok:
            if get_resp.status == RepoStatus.NOT_FOUND:
                raise AudioNotFoundError()

            raise UpdateAudioError()
        audio: Audio = get_resp.data

        update_resp = await self.audios_repo.update(
            audio.model_copy(
                update={
                    "title": input.title,
                    "updated_at": datetime.now(UTC)
                }
            )
        )
        if not update_resp.ok:
            if update_resp.status == RepoStatus.NOT_FOUND:
                raise AudioNotFoundError()
            elif update_resp.status == RepoStatus.DUPLICATED:
                if 'title' in update_resp.constraint:
                    raise AudioTitleDuplicatedError()

            raise UpdateAudioError()
        audio: Audio = update_resp.data

        return UpdateAudioOutput(
            id=audio.id,
            user_id=audio.user_id,
            title=audio.title,
            original_filename=audio.original_filename,
            file=audio.file,
            transcription=audio.transcription,
            created_at=audio.created_at,
            updated_at=audio.updated_at
        )


    async def list(self, input: ListAudiosInput) -> ListAudiosOutput:
        list_resp: RepoResp[Page[Audio]] = await self.audios_repo.list_by_user_id(
            user_id=input.user_id,
            search=input.search,
            order_by=input.order_by,
            order=input.order,
            page=input.page,
            page_size=input.page_size
        )
        if not list_resp.ok:
            raise ListAudiosError()
        audios: list[Audio] = list_resp.data.items
        total_audios: int = list_resp.data.total

        total_pages = math.ceil(total_audios / input.page_size) if total_audios > 0 else 1
        has_previous_page = input.page > 0
        has_next_page = input.page + 1 < total_pages
        previous_page = None
        next_page = None
        if has_previous_page:
            previous_page = input.page - 1
        if has_next_page:
            next_page = input.page + 1
        return ListAudiosOutput(
            audios=[
                ListAudiosOutput.Audio(
                    id=audio.id,
                    user_id=audio.user_id,
                    title=audio.title,
                    original_filename=audio.original_filename,
                    file=audio.file,
                    transcription=audio.transcription,
                    created_at=audio.created_at,
                    updated_at=audio.updated_at,
                )
                for audio in audios
            ],
            total_audios=total_audios,
            page=input.page,
            page_size=input.page_size,
            total_pages=total_pages,
            previous_page=previous_page,
            next_page=next_page
        )


    async def get_by_id(self, input: GetAudioByIdInput) -> GetAudioByIdOutput:
        get_resp: RepoResp = await self.audios_repo.get_by_id_and_user_id(id=input.id, user_id=input.user_id)
        if not get_resp.ok:
            if get_resp.status == RepoStatus.NOT_FOUND:
                raise AudioNotFoundError()

            raise GetAudioError()
        audio: Audio = get_resp.data

        return GetAudioByIdOutput(
            id=audio.id,
            user_id=audio.user_id,
            title=audio.title,
            original_filename=audio.original_filename,
            file=audio.file,
            transcription=audio.transcription,
            created_at=audio.created_at,
            updated_at=audio.updated_at
        )

    async def delete(self, input: DeleteAudioInput) -> None:
        delete_resp: RepoResp = (
            await self.audios_repo.delete_by_id_and_user_id(
                id=input.id, user_id=input.user_id
            )
        )
        if not delete_resp.ok:
            if delete_resp.status == RepoStatus.NOT_FOUND:
                raise AudioNotFoundError()

            raise DeleteAudioError()
        audio: Audio = delete_resp.data

        audio.file.unlink(missing_ok=True)

    async def process_audio(self, input: TranscribeAudioInput) -> None:
        get_resp: RepoResp = await self.audios_repo.get_by_id_and_user_id(
            id=input.id, user_id=input.user_id
        )
        if not get_resp.ok:
            return
        audio: Audio = get_resp.data

        transcription = await asyncio.to_thread(
            _transcribe_audio_file,
            audio.file,
        )
        await self.audios_repo.update(
            audio.model_copy(
                update={
                    "transcription": transcription,
                    "updated_at": datetime.now(UTC)
                }
            )
        )


def _looks_like_wav(file: BinaryIO) -> bool:
    pos = file.tell()
    file.seek(0)
    header = file.read(20)
    file.seek(pos)
    return (
        len(header) > 12
        and header[:4] == b"RIFF"
        and header[8:12] == b"WAVE"
    )


def _looks_like_mp3(file: BinaryIO) -> bool:
    pos = file.tell()
    file.seek(0)
    header = file.read(20)
    file.seek(pos)
    return (
        len(header) > 3
        and header.startswith(b"ID3")
        or header.startswith(b"\xff\xfb")
        or header.startswith(b"\xff\xf3")
        or header.startswith(b"\xff\xf2")
    )

def _transcribe_audio_file(file: Path) -> str:
    whisper_model = WhisperModel(
        "medium",
        device="cpu",
        compute_type="int8",
    )
    transcription_segments, _ = whisper_model.transcribe(file)
    transcription = "".join(segment.text for segment in transcription_segments)
    return transcription
