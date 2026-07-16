from __future__ import annotations

import base64
import binascii
import csv
import io
import json
import math
import re
import zipfile
import zlib
from dataclasses import dataclass
from pathlib import Path
from typing import Any
from uuid import UUID, uuid4
from xml.etree import ElementTree

from sqlalchemy import delete, select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.models.knowledge_document import KnowledgeDocument, KnowledgeDocumentStatus
from app.schemas.knowledge import (
    KnowledgeChunkResponse,
    KnowledgeCreateResponse,
    KnowledgeDocumentResponse,
)
from app.services.gemini import GeminiConfigurationError, GeminiGenerationError, GeminiService

MAX_UPLOAD_BYTES = 5_000_000
SUPPORTED_UPLOAD_EXTENSIONS = {".txt", ".md", ".markdown", ".csv", ".docx", ".pdf"}


class KnowledgeDocumentParsingError(Exception):
    """Raised when an uploaded knowledge document cannot be converted into text."""


@dataclass(slots=True)
class KnowledgeService:
    session: AsyncSession
    settings: Settings

    async def create_document(
        self,
        *,
        workspace_id: UUID,
        title: str,
        content_text: str,
        category: str | None,
        file_name: str | None = None,
        file_url: str | None = None,
    ) -> KnowledgeCreateResponse:
        document = KnowledgeDocument(
            workspace_id=workspace_id,
            title=title,
            file_name=file_name,
            file_url=file_url,
            content_text=normalize_text(content_text),
            category=category,
            status=KnowledgeDocumentStatus.ACTIVE.value,
        )
        self.session.add(document)
        await self.session.flush()

        chunks = split_text(document.content_text)
        gemini = GeminiService(self.settings)
        for index, chunk in enumerate(chunks):
            embedding = await gemini.embed_text(chunk)
            await self._insert_chunk(
                document_id=document.id,
                workspace_id=workspace_id,
                chunk_text=chunk,
                embedding=embedding,
                metadata={"chunk_index": index, "source_title": title},
            )

        await self.session.commit()
        await self.session.refresh(document)
        return KnowledgeCreateResponse(
            document=await self.document_response(document),
            chunk_count=len(chunks),
        )

    async def create_uploaded_document(
        self,
        *,
        workspace_id: UUID,
        file_name: str,
        content_base64: str,
        title: str | None,
        category: str | None,
    ) -> KnowledgeCreateResponse:
        file_bytes = decode_uploaded_file(content_base64)
        content_text = extract_uploaded_text(file_name=file_name, file_bytes=file_bytes)
        document_title = normalize_upload_title(title=title, file_name=file_name)
        return await self.create_document(
            workspace_id=workspace_id,
            title=document_title,
            content_text=content_text,
            category=category,
            file_name=file_name,
        )

    async def list_documents(self, workspace_id: UUID) -> list[KnowledgeDocument]:
        result = await self.session.execute(
            select(KnowledgeDocument)
            .where(KnowledgeDocument.workspace_id == workspace_id)
            .order_by(KnowledgeDocument.created_at.desc())
        )
        return list(result.scalars().all())

    async def get_document(self, workspace_id: UUID, document_id: UUID) -> KnowledgeDocument | None:
        result = await self.session.execute(
            select(KnowledgeDocument).where(
                KnowledgeDocument.workspace_id == workspace_id,
                KnowledgeDocument.id == document_id,
            )
        )
        return result.scalar_one_or_none()

    async def delete_document(self, workspace_id: UUID, document_id: UUID) -> bool:
        result = await self.session.execute(
            delete(KnowledgeDocument)
            .where(
                KnowledgeDocument.workspace_id == workspace_id,
                KnowledgeDocument.id == document_id,
            )
            .returning(KnowledgeDocument.id)
        )
        await self.session.commit()
        return result.scalar_one_or_none() is not None

    async def search(
        self,
        *,
        workspace_id: UUID,
        query: str,
        limit: int,
    ) -> list[KnowledgeChunkResponse]:
        chunk_total = await self.count_chunks(workspace_id)
        if chunk_total == 0:
            return []

        embedding = await GeminiService(self.settings).embed_text(query)
        result = await self.session.execute(
            text(
                """
                SELECT
                    kc.id,
                    kc.document_id,
                    kd.title AS document_title,
                    kc.chunk_text,
                    kc.metadata,
                    1 - (kc.embedding <=> CAST(:embedding AS vector)) AS similarity
                FROM knowledge_chunks kc
                JOIN knowledge_documents kd ON kd.id = kc.document_id
                WHERE kc.workspace_id = :workspace_id
                  AND kd.status = 'active'
                ORDER BY kc.embedding <=> CAST(:embedding AS vector)
                LIMIT :limit
                """
            ),
            {
                "workspace_id": workspace_id,
                "embedding": vector_literal(embedding),
                "limit": limit,
            },
        )
        rows = result.mappings().all()
        return [
            KnowledgeChunkResponse(
                id=row["id"],
                document_id=row["document_id"],
                document_title=str(row["document_title"]),
                chunk_text=str(row["chunk_text"]),
                similarity=float(row["similarity"]),
                metadata=dict(row["metadata"] or {}),
            )
            for row in rows
        ]

    async def document_response(self, document: KnowledgeDocument) -> KnowledgeDocumentResponse:
        chunk_count = await self.count_document_chunks(document.id)
        return KnowledgeDocumentResponse.model_validate(document).model_copy(
            update={"chunk_count": chunk_count}
        )

    async def count_chunks(self, workspace_id: UUID) -> int:
        result = await self.session.execute(
            text("SELECT count(*) FROM knowledge_chunks WHERE workspace_id = :workspace_id"),
            {"workspace_id": workspace_id},
        )
        return int(result.scalar_one())

    async def count_document_chunks(self, document_id: UUID) -> int:
        result = await self.session.execute(
            text("SELECT count(*) FROM knowledge_chunks WHERE document_id = :document_id"),
            {"document_id": document_id},
        )
        return int(result.scalar_one())

    async def _insert_chunk(
        self,
        *,
        document_id: UUID,
        workspace_id: UUID,
        chunk_text: str,
        embedding: list[float],
        metadata: dict[str, Any],
    ) -> None:
        await self.session.execute(
            text(
                """
                INSERT INTO knowledge_chunks
                    (id, document_id, workspace_id, chunk_text, embedding, metadata)
                VALUES
                    (:id, :document_id, :workspace_id, :chunk_text,
                     CAST(:embedding AS vector), CAST(:metadata AS jsonb))
                """
            ),
            {
                "id": uuid4(),
                "document_id": document_id,
                "workspace_id": workspace_id,
                "chunk_text": chunk_text,
                "embedding": vector_literal(embedding),
                "metadata": json.dumps(metadata),
            },
        )


def normalize_text(value: str) -> str:
    compacted = re.sub(r"[ \t]+", " ", value)
    compacted = re.sub(r"\n{3,}", "\n\n", compacted)
    return compacted.strip()


def normalize_upload_title(*, title: str | None, file_name: str) -> str:
    if title and title.strip():
        return title.strip()
    inferred_title = Path(file_name).stem.replace("_", " ").replace("-", " ").strip()
    return inferred_title or file_name


def decode_uploaded_file(content_base64: str) -> bytes:
    encoded_content = content_base64.strip()
    if encoded_content.startswith("data:") and "," in encoded_content:
        encoded_content = encoded_content.split(",", maxsplit=1)[1]
    try:
        file_bytes = base64.b64decode(encoded_content, validate=True)
    except (binascii.Error, ValueError) as exc:
        raise KnowledgeDocumentParsingError("Uploaded file payload is not valid base64.") from exc

    if not file_bytes:
        raise KnowledgeDocumentParsingError("Uploaded file is empty.")
    if len(file_bytes) > MAX_UPLOAD_BYTES:
        raise KnowledgeDocumentParsingError(
            "Uploaded file is too large. Maximum local size is 5 MB."
        )
    return file_bytes


def extract_uploaded_text(*, file_name: str, file_bytes: bytes) -> str:
    extension = Path(file_name).suffix.lower()
    if extension not in SUPPORTED_UPLOAD_EXTENSIONS:
        supported = ", ".join(sorted(SUPPORTED_UPLOAD_EXTENSIONS))
        raise KnowledgeDocumentParsingError(
            f"Unsupported file type. Supported local files: {supported}."
        )

    if extension in {".txt", ".md", ".markdown"}:
        text_value = decode_text_bytes(file_bytes)
    elif extension == ".csv":
        text_value = extract_csv_text(file_bytes)
    elif extension == ".docx":
        text_value = extract_docx_text(file_bytes)
    else:
        text_value = extract_pdf_text(file_bytes)

    normalized = normalize_text(text_value)
    if len(normalized) < 20:
        raise KnowledgeDocumentParsingError(
            "Could not extract enough readable text from this file. Try a text-based document."
        )
    if len(normalized) > 250_000:
        return normalized[:250_000]
    return normalized


def decode_text_bytes(file_bytes: bytes) -> str:
    for encoding in ("utf-8-sig", "utf-8", "cp1252", "latin-1"):
        try:
            return file_bytes.decode(encoding)
        except UnicodeDecodeError:
            continue
    return file_bytes.decode("utf-8", errors="replace")


def extract_csv_text(file_bytes: bytes) -> str:
    decoded = decode_text_bytes(file_bytes)
    rows: list[str] = []
    reader = csv.reader(io.StringIO(decoded))
    for row in reader:
        cleaned_cells = [cell.strip() for cell in row if cell.strip()]
        if cleaned_cells:
            rows.append(" | ".join(cleaned_cells))
    return "\n".join(rows)


def extract_docx_text(file_bytes: bytes) -> str:
    try:
        with zipfile.ZipFile(io.BytesIO(file_bytes)) as document_zip:
            xml_names = [
                name
                for name in document_zip.namelist()
                if name == "word/document.xml"
                or name.startswith("word/header")
                or name.startswith("word/footer")
            ]
            if not xml_names:
                raise KnowledgeDocumentParsingError(
                    "DOCX file does not contain readable document XML."
                )

            parts: list[str] = []
            for xml_name in xml_names:
                parts.append(extract_docx_xml_text(document_zip.read(xml_name)))
            return "\n".join(parts)
    except zipfile.BadZipFile as exc:
        raise KnowledgeDocumentParsingError(
            "Uploaded DOCX file is not a valid DOCX archive."
        ) from exc


def extract_docx_xml_text(xml_bytes: bytes) -> str:
    try:
        root = ElementTree.fromstring(xml_bytes)  # noqa: S314
    except ElementTree.ParseError as exc:
        raise KnowledgeDocumentParsingError("DOCX XML could not be parsed.") from exc

    pieces: list[str] = []
    for element in root.iter():
        tag = element.tag.rsplit("}", maxsplit=1)[-1]
        if tag == "t" and element.text:
            pieces.append(element.text)
        elif tag in {"tab", "br", "cr", "p"}:
            pieces.append("\n")
    return " ".join(pieces)


def extract_pdf_text(file_bytes: bytes) -> str:
    text_parts: list[str] = []
    for stream in extract_pdf_streams(file_bytes):
        text_parts.extend(extract_pdf_literal_strings(stream))

    if not text_parts:
        text_parts.extend(extract_pdf_literal_strings(file_bytes))
    if not text_parts:
        raise KnowledgeDocumentParsingError(
            "Could not extract PDF text locally. Try a text-based PDF, DOCX, TXT, MD, or CSV file."
        )
    return "\n".join(text_parts)


def extract_pdf_streams(file_bytes: bytes) -> list[bytes]:
    streams: list[bytes] = []
    for match in re.finditer(rb"stream\r?\n(.*?)\r?\nendstream", file_bytes, flags=re.DOTALL):
        stream = match.group(1).strip(b"\r\n")
        dictionary_prefix = file_bytes[max(0, match.start() - 1000) : match.start()]
        if b"/FlateDecode" in dictionary_prefix:
            try:
                streams.append(zlib.decompress(stream))
            except zlib.error:
                streams.append(stream)
        else:
            streams.append(stream)
    return streams


def extract_pdf_literal_strings(value: bytes) -> list[str]:
    strings: list[str] = []
    for match in re.finditer(rb"\((?:\\.|[^\\)])*\)", value, flags=re.DOTALL):
        decoded = decode_pdf_literal(match.group(0))
        if decoded.strip() and not decoded.strip().startswith("/"):
            strings.append(decoded.strip())
    return strings


def decode_pdf_literal(raw_literal: bytes) -> str:
    raw = raw_literal[1:-1]
    output = bytearray()
    index = 0
    escape_map = {
        ord("n"): ord("\n"),
        ord("r"): ord("\r"),
        ord("t"): ord("\t"),
        ord("b"): ord("\b"),
        ord("f"): ord("\f"),
    }
    while index < len(raw):
        current = raw[index]
        if current != ord("\\"):
            output.append(current)
            index += 1
            continue

        index += 1
        if index >= len(raw):
            break
        escaped = raw[index]
        if escaped in escape_map:
            output.append(escape_map[escaped])
            index += 1
        elif escaped in b"\r\n":
            while index < len(raw) and raw[index] in b"\r\n":
                index += 1
        elif escaped in b"01234567":
            octal_digits = bytearray([escaped])
            index += 1
            for _ in range(2):
                if index < len(raw) and raw[index] in b"01234567":
                    octal_digits.append(raw[index])
                    index += 1
            output.append(int(octal_digits.decode("ascii"), 8))
        else:
            output.append(escaped)
            index += 1

    try:
        return output.decode("utf-8")
    except UnicodeDecodeError:
        return output.decode("latin-1", errors="ignore")


def split_text(value: str, *, chunk_size: int = 1200, overlap: int = 150) -> list[str]:
    normalized = normalize_text(value)
    if len(normalized) <= chunk_size:
        return [normalized]

    chunks: list[str] = []
    start = 0
    while start < len(normalized):
        end = min(start + chunk_size, len(normalized))
        if end < len(normalized):
            paragraph_break = normalized.rfind("\n\n", start, end)
            sentence_break = normalized.rfind(". ", start, end)
            split_at = max(paragraph_break, sentence_break)
            if split_at > start + 300:
                end = split_at + 1
        chunk = normalized[start:end].strip()
        if chunk:
            chunks.append(chunk)
        if end >= len(normalized):
            break
        start = max(0, end - overlap)
    return chunks


def vector_literal(embedding: list[float]) -> str:
    return "[" + ",".join(f"{value:.8f}" for value in embedding) + "]"


def normalize_embedding(values: list[float]) -> list[float]:
    magnitude = math.sqrt(sum(value * value for value in values))
    if magnitude == 0:
        return values
    return [value / magnitude for value in values]


def map_embedding_error(exc: Exception) -> Exception:
    if isinstance(exc, GeminiConfigurationError | GeminiGenerationError):
        return exc
    return GeminiGenerationError("Could not generate knowledge embedding.")
