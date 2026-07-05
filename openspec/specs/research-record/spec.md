# research-record Specification

## Purpose
TBD - created by archiving change complete-perplexica-parity. Update Purpose after archive.
## Requirements
### Requirement: SurrealDB sovereign record

The system SHALL persist every research interaction — chats, messages, response blocks, and cited sources — to the project's self-hosted SurrealDB instance via typed Pydantic models, and these records SHALL survive application restarts and redeploys.

#### Scenario: Record survives restart

- **WHEN** a completed research answer is saved and the application is restarted
- **THEN** the chat, its messages, response blocks, and sources are still retrievable and render identically from persisted data

#### Scenario: SurrealQL is confined to the repository layer

- **WHEN** any module outside `reflex_perplexica/db/` needs persisted data
- **THEN** it obtains it through a repository function returning Pydantic models, never by issuing SurrealQL directly

### Requirement: Versioned schema applied idempotently

The SurrealDB schema SHALL be defined in a version-controlled `schema.surql` (SCHEMAFULL tables for chats, messages, uploads, upload chunks, shared links, and mode configs) and SHALL be applied idempotently at application startup so a fresh database self-initializes.

#### Scenario: Fresh database self-initializes

- **WHEN** the application starts against an empty SurrealDB instance
- **THEN** all tables, fields, and indexes are created and the app serves requests without manual schema steps

### Requirement: Uploaded file processing and vector search

Uploaded files (PDF, DOCX, TXT) SHALL be parsed and chunked, each chunk embedded and stored in SurrealDB under an HNSW cosine vector index, so `uploads_search` retrieves the most relevant chunks by KNN similarity.

#### Scenario: Uploaded PDF becomes searchable

- **WHEN** a user uploads a PDF and later submits a query answerable from it
- **THEN** `uploads_search` returns that file's most similar chunks via the vector index to the research loop

#### Scenario: Unsupported file type is rejected

- **WHEN** a user attempts to upload a file that is not PDF, DOCX, or TXT
- **THEN** the upload is rejected with a clear message and nothing is persisted

### Requirement: Library lifecycle with timed purge

Chats SHALL support bookmark, archive, trash, and restore transitions recorded as nullable timestamps, and trashed chats SHALL be hard-deleted automatically 30 days after trashing, with the remaining days surfaced to the user before purge.

#### Scenario: Trash then restore

- **WHEN** a user trashes a chat and then restores it from the Trash tab
- **THEN** the chat returns to the active list with its full content intact

#### Scenario: Expired trash is purged

- **WHEN** a chat's `trashed_at` is more than 30 days old
- **THEN** the purge job hard-deletes the chat and its messages, and it no longer appears anywhere

### Requirement: Shared links

A completed message SHALL be shareable via a generated unique slug, and the share SHALL render read-only without requiring the application session that created it.

#### Scenario: Share a completed answer

- **WHEN** a user shares an answer
- **THEN** a `/s/{slug}` link is created that renders the query, answer, and sources read-only

### Requirement: Exportable sovereign record

The research record SHALL be exportable to a portable JSON representation containing the query, typed answer blocks, and sources, and that JSON SHALL be re-importable to reconstruct the chat.

#### Scenario: Export/import round-trip

- **WHEN** a user exports a completed chat to JSON and re-imports it
- **THEN** the reconstructed chat renders the same answer blocks and sources as the original

