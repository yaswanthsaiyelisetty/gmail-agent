from uuid import UUID

from fastapi import APIRouter, HTTPException, status

from app.api.deps import CurrentUserDep, SessionDep, SettingsDep
from app.schemas.knowledge import (
    KnowledgeChunkResponse,
    KnowledgeCreateResponse,
    KnowledgeDocumentCreate,
    KnowledgeDocumentResponse,
    KnowledgeDocumentUpload,
    KnowledgeSearchRequest,
)
from app.services.gemini import GeminiConfigurationError, GeminiGenerationError
from app.services.knowledge import KnowledgeDocumentParsingError, KnowledgeService

router = APIRouter()


@router.post("/create", response_model=KnowledgeCreateResponse)
async def create_knowledge_document(
    payload: KnowledgeDocumentCreate,
    current_user: CurrentUserDep,
    session: SessionDep,
    settings: SettingsDep,
) -> KnowledgeCreateResponse:
    workspace_id = _require_workspace_id(current_user)
    try:
        return await KnowledgeService(session, settings).create_document(
            workspace_id=workspace_id,
            title=payload.title,
            content_text=payload.content_text,
            category=payload.category,
        )
    except GeminiConfigurationError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Gemini API key is not configured.",
        ) from exc
    except GeminiGenerationError as exc:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(exc)) from exc


@router.post("/upload", response_model=KnowledgeCreateResponse)
async def upload_knowledge_document(
    payload: KnowledgeDocumentUpload,
    current_user: CurrentUserDep,
    session: SessionDep,
    settings: SettingsDep,
) -> KnowledgeCreateResponse:
    workspace_id = _require_workspace_id(current_user)
    try:
        return await KnowledgeService(session, settings).create_uploaded_document(
            workspace_id=workspace_id,
            file_name=payload.file_name,
            content_base64=payload.content_base64,
            title=payload.title,
            category=payload.category,
        )
    except KnowledgeDocumentParsingError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    except GeminiConfigurationError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Gemini API key is not configured.",
        ) from exc
    except GeminiGenerationError as exc:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(exc)) from exc


@router.get("", response_model=list[KnowledgeDocumentResponse])
async def list_knowledge_documents(
    current_user: CurrentUserDep,
    session: SessionDep,
    settings: SettingsDep,
) -> list[KnowledgeDocumentResponse]:
    workspace_id = _require_workspace_id(current_user)
    service = KnowledgeService(session, settings)
    documents = await service.list_documents(workspace_id)
    return [await service.document_response(document) for document in documents]


@router.post("/search", response_model=list[KnowledgeChunkResponse])
async def search_knowledge(
    payload: KnowledgeSearchRequest,
    current_user: CurrentUserDep,
    session: SessionDep,
    settings: SettingsDep,
) -> list[KnowledgeChunkResponse]:
    workspace_id = _require_workspace_id(current_user)
    try:
        return await KnowledgeService(session, settings).search(
            workspace_id=workspace_id,
            query=payload.query,
            limit=payload.limit,
        )
    except GeminiConfigurationError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Gemini API key is not configured.",
        ) from exc
    except GeminiGenerationError as exc:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(exc)) from exc


@router.get("/{document_id}", response_model=KnowledgeDocumentResponse)
async def get_knowledge_document(
    document_id: UUID,
    current_user: CurrentUserDep,
    session: SessionDep,
    settings: SettingsDep,
) -> KnowledgeDocumentResponse:
    workspace_id = _require_workspace_id(current_user)
    service = KnowledgeService(session, settings)
    document = await service.get_document(workspace_id, document_id)
    if document is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found.")
    return await service.document_response(document)


@router.delete("/{document_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_knowledge_document(
    document_id: UUID,
    current_user: CurrentUserDep,
    session: SessionDep,
    settings: SettingsDep,
) -> None:
    workspace_id = _require_workspace_id(current_user)
    deleted = await KnowledgeService(session, settings).delete_document(workspace_id, document_id)
    if not deleted:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found.")


def _require_workspace_id(current_user: CurrentUserDep) -> UUID:
    if current_user.workspace_id is None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Create a workspace before using knowledge base.",
        )
    return current_user.workspace_id
