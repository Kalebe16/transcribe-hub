from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from dataclasses import dataclass
from datetime import UTC
from enum import StrEnum
from functools import wraps
from pathlib import Path
from typing import Generic, TypeVar

from sqlalchemy import asc, delete, desc, func, or_, select, update
from sqlalchemy.exc import IntegrityError, InterfaceError, OperationalError
from sqlalchemy.ext.asyncio import AsyncSession

from transcribe_hub.db import DBManager
from transcribe_hub.entities import Audio, User
from transcribe_hub.models import SQLAudio, SQLUser
import re

def _get_constraint_name(error: IntegrityError) -> str | None:
    match = re.search(
        r'constraint "([^"]+)"',
        str(error.orig),
    )

    if not match:
        return None

    return match.group(1)

def safe_repo(func):
    @wraps(func)
    async def wrapper(*args, **kwargs):
        try:
            return await func(*args, **kwargs)

        except (
            InterfaceError,
            OperationalError,
        ):
            return RepoResp(status=RepoStatus.DB_ERROR)

        except IntegrityError as error:
            constraint = _get_constraint_name(error=error)
            error_message = str(error).lower()
            if 'unique' in error_message:
                return RepoResp(status=RepoStatus.DUPLICATED, constraint=constraint)
            if 'constraint' in error_message:
                return RepoResp(status=RepoStatus.CONSTRAINT, constraint=constraint)

            return RepoResp(status=RepoStatus.DB_ERROR)

    return wrapper


class RepoStatus(StrEnum):
    OK = 'ok'
    NOT_FOUND = 'not_found'
    DUPLICATED = 'duplicated'
    CONSTRAINT = 'constraint'
    DB_ERROR = 'db_error'


T = TypeVar('T')


@dataclass
class RepoResp(Generic[T]):
    status: RepoStatus = RepoStatus.OK
    data: T | None = None
    constraint: str | None = None

    @property
    def ok(self) -> bool:
        return self.status == RepoStatus.OK


@dataclass
class Page(Generic[T]):
    items: list[T]
    total: int


class SQLRepoBase:
    def __init__(self, db_manager: DBManager):
        self.db_manager = db_manager

    @asynccontextmanager
    async def _ensure_session(
        self, existing_session: AsyncSession | None
    ) -> AsyncIterator[AsyncSession]:
        if existing_session:
            yield existing_session
        else:
            async with self.db_manager.session_scope() as session:
                yield session

    @property
    def _updatable_sql_fields(self) -> list[str]:
        return []


class UsersSQLRepo(SQLRepoBase):
    @property
    def _updatable_sql_fields(self) -> list[str]:
        return [SQLUser.email.key, SQLUser.password_hash.key]

    @safe_repo
    async def get_by_id(
        self, id: str, session: AsyncSession | None = None
    ) -> RepoResp[User | None]:
        async with self._ensure_session(existing_session=session) as session:
            sql_user = await session.get(SQLUser, id)

            if not sql_user:
                return RepoResp(status=RepoStatus.NOT_FOUND)

            user = self._sql_to_user(sql_user=sql_user)
            return RepoResp(data=user)

    @safe_repo
    async def get_by_email(
        self, email: str, session: AsyncSession | None = None
    ) -> RepoResp[User | None]:
        async with self._ensure_session(existing_session=session) as session:
            sql_user = await session.scalar(
                select(SQLUser).where(SQLUser.email == email)
            )

            if not sql_user:
                return RepoResp(status=RepoStatus.NOT_FOUND)

            user = self._sql_to_user(sql_user=sql_user)
            return RepoResp(data=user)

    @safe_repo
    async def create(
        self, user: User, session: AsyncSession | None = None
    ) -> RepoResp[User]:
        async with self._ensure_session(existing_session=session) as session:
            sql_user = self._user_to_sql(user)
            session.add(sql_user)
            await session.flush()
            created_user = self._sql_to_user(sql_user)
            return RepoResp(data=created_user)

    def _sql_to_user(self, sql_user: SQLUser) -> User:
        return User(
            id=sql_user.id,
            email=sql_user.email,
            password_hash=sql_user.password_hash,
            created_at=sql_user.created_at.replace(
                tzinfo=UTC
            ),  # Ensure UTC when using in-memory SQLite
        )

    def _user_to_sql(self, user: User) -> SQLUser:
        return SQLUser(
            id=user.id,
            email=user.email,
            password_hash=user.password_hash,
            created_at=user.created_at,
        )


class AudiosSQLRepo(SQLRepoBase):
    @property
    def _updatable_sql_fields(self) -> list[str]:
        return [
            SQLAudio.title.key,
            SQLAudio.transcription.key,
            SQLAudio.updated_at.key,
        ]

    async def get_by_id_and_user_id(
        self, id: int, user_id: int, session: AsyncSession | None = None
    ) -> RepoResp[Audio]:
        async with self._ensure_session(existing_session=session) as session:
            sql_audio = await session.scalar(
                select(SQLAudio).where(
                    SQLAudio.id == id,
                    SQLAudio.user_id == user_id,
                )
            )

            if not sql_audio:
                return RepoResp(status=RepoStatus.NOT_FOUND)

            audio = self._sql_to_audio(sql_audio=sql_audio)
            return RepoResp(data=audio)

    async def list_by_user_id(
        self,
        user_id: int,
        search: str | None = None,
        order_by: str | None = None,
        order: str | None = None,
        page: int = 0,
        page_size: int = 15,
        session: AsyncSession | None = None
    ) -> RepoResp[list[Audio]]:
        async with self._ensure_session(existing_session=session) as session:
            query = select(SQLAudio).where(SQLAudio.user_id == user_id)
            count_query = select(func.count()).select_from(SQLAudio).where(
                SQLAudio.user_id == user_id
            )

            if search is not None:
                search_filter = or_(
                    SQLAudio.title.ilike(f"%{search}%"),
                    SQLAudio.original_filename.ilike(f"%{search}%"),
                )
                query = query.where(search_filter)
                count_query = count_query.where(search_filter)

            total_audios = await session.scalar(count_query) or 0

            if order_by is not None and order is not None:
                if order_by == 'created_at':
                    if order == 'asc':
                        query = query.order_by(asc(SQLAudio.created_at))
                    elif order == 'desc':
                        query = query.order_by(desc(SQLAudio.created_at))
                elif order_by == 'title':
                    if order == 'asc':
                        query = query.order_by(asc(SQLAudio.title))
                    elif order == 'desc':
                        query = query.order_by(desc(SQLAudio.title))
                elif order_by == 'original_filename':
                    if order == 'asc':
                        query = query.order_by(asc(SQLAudio.original_filename))
                    elif order == 'desc':
                        query = query.order_by(desc(SQLAudio.original_filename))
            query = query.offset(page * page_size)
            query = query.limit(page_size)

            sql_audios = (await session.scalars(query)).all()
            audios = [
                self._sql_to_audio(sql_audio=sql_audio)
                for sql_audio in sql_audios
            ]
            return RepoResp(data=Page(items=audios, total=total_audios))

    @safe_repo
    async def create(
        self, audio: Audio, session: AsyncSession | None = None
    ) -> RepoResp[Audio]:
        async with self._ensure_session(existing_session=session) as session:
            sql_audio = self._audio_to_sql(audio)
            session.add(sql_audio)
            await session.flush()
            created_audio = self._sql_to_audio(sql_audio=sql_audio)
            return RepoResp(data=created_audio)

    @safe_repo
    async def update(
        self,
        audio: Audio,
        session: AsyncSession | None = None,
    ) -> RepoResp[Audio]:
        async with self._ensure_session(existing_session=session) as session:
            new_sql_values = self._audio_to_sql(audio)

            sql_audio = await session.scalar(
                update(SQLAudio)
                .where(
                    SQLAudio.id == audio.id,
                    SQLAudio.user_id == audio.user_id,
                )
                .values({
                    field: getattr(new_sql_values, field)
                    for field in self._updatable_sql_fields
                })
                .returning(SQLAudio)
            )

            if not sql_audio:
                return RepoResp(status=RepoStatus.NOT_FOUND)

            audio = self._sql_to_audio(sql_audio=sql_audio)
            return RepoResp(data=audio)

    @safe_repo
    async def delete_by_id_and_user_id(
        self,
        id: int,
        user_id: int,
        session: AsyncSession | None = None,
    ) -> RepoResp[Audio]:
        async with self._ensure_session(existing_session=session) as session:
            sql_audio = await session.scalar(
                delete(SQLAudio)
                .where(
                    SQLAudio.id == id,
                    SQLAudio.user_id == user_id,
                )
                .returning(SQLAudio)
            )

            if not sql_audio:
                return RepoResp(status=RepoStatus.NOT_FOUND)

            audio = self._sql_to_audio(sql_audio=sql_audio)
            return RepoResp(data=audio)

    def _sql_to_audio(self, sql_audio: SQLAudio) -> Audio:
        return Audio(
            id=sql_audio.id,
            user_id=sql_audio.user_id,
            title=sql_audio.title,
            original_filename=sql_audio.original_filename,
            file=Path(sql_audio.file),
            transcription=sql_audio.transcription,
            created_at=sql_audio.created_at.replace(
                tzinfo=UTC
            ),  # Ensure UTC when using in-memory SQLite
            updated_at=sql_audio.updated_at.replace(
                tzinfo=UTC
            ),  # Ensure UTC when using in-memory SQLite
        )

    def _audio_to_sql(self, audio: Audio) -> SQLAudio:
        return SQLAudio(
            id=audio.id,
            user_id=audio.user_id,
            title=audio.title,
            original_filename=audio.original_filename,
            file=str(audio.file),
            transcription=audio.transcription,
            created_at=audio.created_at,
            updated_at=audio.updated_at,
        )
