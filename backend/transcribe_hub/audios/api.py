from typing import Literal

from fastapi import (
    APIRouter,
    BackgroundTasks,
    Body,
    Depends,
    File,
    Form,
    HTTPException,
    Path,
    Query,
    UploadFile,
    status,
    Query
)
from fastapi.responses import FileResponse

from transcribe_hub.audios.schemas import (
    CreateAudioInput,
    CreateAudioOutput,
    CreateAudioResp,
    DeleteAudioInput,
    GetAudioByIdInput,
    GetAudioByIdOutput,
    GetAudioByIdResp,
    ListAudiosInput,
    ListAudiosOutput,
    ListAudiosResp,
    TranscribeAudioInput,
    UpdateAudioBody,
    UpdateAudioInput,
    UpdateAudioOutput,
    UpdateAudioResp,
)
from transcribe_hub.audios.usecases import (
    AudioFileInvalidError,
    AudioNotFoundError,
    AudioTitleDuplicatedError,
    AudiosUC,
    CreateAudioError,
    DeleteAudioError,
    GetAudioError,
    ListAudiosError,
    UpdateAudioError,
)
from transcribe_hub.db import DBManager
from transcribe_hub.entities import User
from transcribe_hub.repos import AudiosSQLRepo
from transcribe_hub.security import require_access_token

router = APIRouter(prefix='/api/audios', tags=['Audios'])


@router.post(
    '',
    status_code=status.HTTP_201_CREATED,
    response_model=CreateAudioResp,
)
async def create_audio(
    background_tasks: BackgroundTasks,
    title: str = Form(...),
    file: UploadFile = File(...),
    user: User = Depends(require_access_token),
):
    audios_uc = AudiosUC(audios_repo=AudiosSQLRepo(db_manager=DBManager()))

    try:
        create_audio_output: CreateAudioOutput = await audios_uc.create(
            input=CreateAudioInput(
                user_id=user.id,
                title=title,
                original_filename=file.filename or 'audio',
                file=file.file,
            )
        )

        background_tasks.add_task(
            audios_uc.process_audio,
            input=TranscribeAudioInput(
                id=create_audio_output.id,
                user_id=user.id,
            ),
        )

    except AudioFileInvalidError:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT)

    except AudioTitleDuplicatedError:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail='title already exists')

    except CreateAudioError:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR)

    return CreateAudioResp(
        id=create_audio_output.id,
        title=create_audio_output.title,
        original_filename=create_audio_output.original_filename,
        transcription=create_audio_output.transcription,
        created_at=create_audio_output.created_at,
        updated_at=create_audio_output.updated_at
    )

@router.put('/{id}', status_code=status.HTTP_200_OK, response_model=UpdateAudioResp)
async def update_audio(
    id: int = Path(),
    body: UpdateAudioBody = Body(),
    user: User = Depends(require_access_token),
):
    audios_uc = AudiosUC(audios_repo=AudiosSQLRepo(db_manager=DBManager()))

    try:
        update_audio_output: UpdateAudioOutput = await audios_uc.update(
            input=UpdateAudioInput(id=id, user_id=user.id, title=body.title)
        )

    except AudioNotFoundError:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND)

    except AudioTitleDuplicatedError:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail='title already exists')

    except UpdateAudioError:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR)

    return UpdateAudioResp(
        id=update_audio_output.id,
        title=update_audio_output.title,
        original_filename=update_audio_output.original_filename,
        transcription=update_audio_output.transcription,
        created_at=update_audio_output.created_at,
        updated_at=update_audio_output.updated_at
    )



@router.get('', status_code=status.HTTP_200_OK, response_model=ListAudiosResp)
async def list_audios(
    search: str | None = Query(default=None),
    order_by: Literal['created_at', 'title', 'file'] | None = Query(default=None),
    order: Literal['asc', 'desc'] | None = Query(default=None),
    page: int = Query(default=0, ge=0),
    page_size: int = Query(default=10, ge=1, le=100),
    user: User = Depends(require_access_token)
):
    audios_uc = AudiosUC(
        audios_repo=AudiosSQLRepo(db_manager=DBManager()),
    )

    try:
        list_audios_output: ListAudiosOutput = await audios_uc.list(
            ListAudiosInput(
                user_id=user.id,
                search=search,
                order_by=order_by,
                order=order,
                page=page,
                page_size=page_size
            )
        )

    except ListAudiosError:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR)

    return ListAudiosResp(
        audios=[
            ListAudiosResp.Audio(
                id=audio.id,
                title=audio.title,
                original_filename=audio.original_filename,
                transcription=audio.transcription,
                created_at=audio.created_at,
                updated_at=audio.updated_at
            )
            for audio in list_audios_output.audios
        ],
        total_audios=list_audios_output.total_audios,
        page=list_audios_output.page,
        page_size=list_audios_output.page_size,
        total_pages=list_audios_output.total_pages,
        previous_page=list_audios_output.previous_page,
        next_page=list_audios_output.next_page
    )

@router.get(
    '/{id}',
    status_code=status.HTTP_200_OK,
    response_model=GetAudioByIdResp
)
async def get_audio_by_id(
    id: int = Path(...),
    user: User = Depends(require_access_token),
):
    audios_uc = AudiosUC(audios_repo=AudiosSQLRepo(db_manager=DBManager()))

    try:
        get_audio_output: GetAudioByIdOutput = await audios_uc.get_by_id(input=GetAudioByIdInput(id=id, user_id=user.id))

    except AudioNotFoundError:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND)

    except GetAudioError:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR)

    return GetAudioByIdResp(
        id=get_audio_output.id,
        title=get_audio_output.title,
        original_filename=get_audio_output.original_filename,
        transcription=get_audio_output.transcription,
        created_at=get_audio_output.created_at,
        updated_at=get_audio_output.updated_at
    )

@router.get(
    '/{id}/file',
    status_code=status.HTTP_200_OK,
    response_class=FileResponse
)
async def get_audio_file(
    id: int = Path(...),
    user: User = Depends(require_access_token),
):
    audios_uc = AudiosUC(audios_repo=AudiosSQLRepo(db_manager=DBManager()))

    try:
        get_audio_output: GetAudioByIdOutput = await audios_uc.get_by_id(input=GetAudioByIdInput(id=id, user_id=user.id))

    except AudioNotFoundError:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND)

    except GetAudioError:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR)

    return FileResponse(
        path=get_audio_output.file,
        filename=get_audio_output.original_filename
    )


@router.delete('/{id}', status_code=status.HTTP_204_NO_CONTENT)
async def delete_audio(
    id: int = Path(), user: User = Depends(require_access_token)
):
    audios_uc = AudiosUC(
        audios_repo=AudiosSQLRepo(db_manager=DBManager()),
    )

    try:
        await audios_uc.delete(input=DeleteAudioInput(id=id, user_id=user.id))

    except AudioNotFoundError:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND)

    except DeleteAudioError:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR)
