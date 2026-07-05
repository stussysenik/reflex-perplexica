"""Upload file ingestion: parsing, chunking, embedding, and storage in SurrealDB."""

from __future__ import annotations

import io

from docx import Document
from pypdf import PdfReader

from reflex_perplexica.brain.llm import embed_texts
from reflex_perplexica.db.repos import chats as chats_repo
from reflex_perplexica.db.repos import uploads as uploads_repo
from reflex_perplexica.models.record import Upload, UploadChunk, UploadStatus


def chunk_text(text: str, chunk_size: int = 1000, overlap: int = 200) -> list[str]:
    """Split text into overlapping chunks of approximately chunk_size characters."""
    if not text:
        return []
    chunks = []
    start = 0
    while start < len(text):
        end = start + chunk_size
        chunks.append(text[start:end])
        # If we reached the end of the text, break
        if end >= len(text):
            break
        start += chunk_size - overlap
    return chunks


def parse_file(filename: str, mime: str, content: bytes) -> str:
    """Parse text content from supported file types (PDF, DOCX, TXT)."""
    ext = filename.split(".")[-1].lower() if "." in filename else ""

    if mime == "application/pdf" or ext == "pdf":
        reader = PdfReader(io.BytesIO(content))
        text_parts = []
        for page in reader.pages:
            text = page.extract_text()
            if text:
                text_parts.append(text)
        return "\n".join(text_parts)

    elif (
        mime == "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
        or ext == "docx"
    ):
        doc = Document(io.BytesIO(content))
        return "\n".join([p.text for p in doc.paragraphs])

    elif mime.startswith("text/") or ext in ("txt", "md"):
        try:
            return content.decode("utf-8")
        except UnicodeDecodeError:
            return content.decode("latin-1")

    else:
        raise ValueError(f"Unsupported file type: {filename} ({mime})")


async def ingest_file(chat_id: str, filename: str, mime: str, content: bytes) -> Upload:
    """Ingest a file: create upload record, parse text, chunk, embed, and store chunks."""
    # Create the initial upload record in database (status="uploading")
    upload = await uploads_repo.create_upload(chat_id, filename, mime)

    try:
        # Set status to processing
        await uploads_repo.set_status(upload.id, UploadStatus.processing)

        # Parse text from file
        text = parse_file(filename, mime, content)
        if not text.strip():
            raise ValueError("No extractable text found in file")

        # Chunk text
        text_chunks = chunk_text(text)
        if not text_chunks:
            raise ValueError("File content resulted in 0 chunks")

        # Generate embeddings in batch
        embeddings = await embed_texts(text_chunks)

        # Create UploadChunk models
        chunks = [
            UploadChunk(
                upload_id=upload.id,
                chat_id=chat_id,
                ordinal=i,
                content=chunk_content,
                embedding=emb,
            )
            for i, (chunk_content, emb) in enumerate(zip(text_chunks, embeddings, strict=True))
        ]

        # Save chunks in bulk
        await uploads_repo.add_chunks(chat_id, upload.id, chunks)

        # Update status to ready
        await uploads_repo.set_status(upload.id, UploadStatus.ready, chunk_count=len(chunks))

        # Associate this upload ID with the chat
        await chats_repo.add_upload_id(chat_id, upload.id)

        # Retrieve and return the updated upload record
        updated_uploads = await uploads_repo.list_uploads(chat_id)
        for u in updated_uploads:
            if u.id == upload.id:
                return u
        return upload

    except Exception as e:
        error_msg = str(e)
        await uploads_repo.set_status(upload.id, UploadStatus.error, error=error_msg)
        upload.status = UploadStatus.error
        upload.error = error_msg
        return upload
