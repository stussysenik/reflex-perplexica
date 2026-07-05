## ADDED Requirements

### Requirement: Durable research record

The system SHALL persist every research interaction to Postgres via typed models — the
chat, its messages, response blocks, and cited sources — and these records SHALL survive
application restarts and redeploys.

#### Scenario: Record survives restart

- **WHEN** a completed research answer is saved and the application is restarted
- **THEN** the chat, its messages, response blocks, and sources are still retrievable and
  render identically in the Library

#### Scenario: Sources persist with the message

- **WHEN** an answer with citations is persisted
- **THEN** each cited source is stored and linked to the message that referenced it

### Requirement: Uploaded file processing and search

Uploaded files (PDF, DOCX, TXT) SHALL be chunked and embedded, with embeddings stored
for similarity search, so `uploads_search` can retrieve relevant chunks.

#### Scenario: Uploaded PDF becomes searchable

- **WHEN** a user uploads a PDF and later submits a query answerable from it
- **THEN** `uploads_search` returns relevant chunks from that file to the research loop

### Requirement: Exportable sovereign record

The research record SHALL be exportable to a portable JSON representation containing the
query, cited answer, and sources, independent of the rendering framework.

#### Scenario: Export a completed research record

- **WHEN** a user exports a completed chat
- **THEN** the system produces a JSON document containing the query, answer blocks, and
  source list that can be re-imported or read without the application

### Requirement: Library of past research

Past research SHALL be listable and reopenable from a Library view, ordered by recency.

#### Scenario: Reopen from Library

- **WHEN** a user opens a past item from the Library
- **THEN** the full research record loads and displays its answer and sources in a single
  navigation
