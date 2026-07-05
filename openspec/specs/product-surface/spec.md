# product-surface Specification

## Purpose
TBD - created by archiving change complete-perplexica-parity. Update Purpose after archive.
## Requirements
### Requirement: Chat permalinks

Every chat SHALL have a stable `/c/{chat_id}` route from its first submitted query; the home page SHALL redirect into it on submit; and reopening the permalink SHALL render the persisted conversation identically to the live session.

#### Scenario: Home submit lands on the permalink

- **WHEN** a user submits a query from the home page
- **THEN** the browser navigates to `/c/{chat_id}` and streaming renders there

#### Scenario: Permalink reload renders persisted record

- **WHEN** a completed chat's `/c/{chat_id}` URL is opened in a fresh session
- **THEN** the full thread — answers, citations, sources, suggestions, widgets — renders from the persisted record

### Requirement: Research progress and failure attribution

While research runs, the UI SHALL show the current pipeline phase, concrete substeps (what is being searched or read), and a live ETA against the mode's budget; on failure it SHALL attribute the failing stage and elapsed time.

#### Scenario: Live progress with substeps

- **WHEN** the loop is reading a fetched page during a balanced query
- **THEN** the progress view shows the researching phase, the page being read, and time remaining against the ~16s budget

#### Scenario: Failure names the stage

- **WHEN** synthesis fails after retries
- **THEN** the UI reports the failure attributed to the answer stage with elapsed time, and offers retry

### Requirement: Per-answer action bar

Every completed answer SHALL offer: copy (formatted, plain, with-sources), share (creates the `/s/{slug}` link), bookmark, export as Markdown, export as PDF, and text-to-speech playback with pause/resume.

#### Scenario: Copy with sources

- **WHEN** a user copies an answer "with sources"
- **THEN** the clipboard contains the answer text followed by its numbered source URLs

#### Scenario: Export PDF includes references

- **WHEN** a user exports an answer to PDF
- **THEN** the produced document contains the answer and a numbered references section

### Requirement: Citation interaction

Inline `[n]` citation markers SHALL be interactive: activating one opens the sources panel and scrolls to and highlights the corresponding source entry.

#### Scenario: Click a citation

- **WHEN** a user activates the `[3]` marker in an answer
- **THEN** the sources panel opens with source 3 scrolled into view and highlighted

### Requirement: Library view with four tabs

The Library SHALL present Chats, Bookmarks, Archive, and Trash tabs with recency ordering and per-row actions matching the lifecycle (bookmark/unbookmark, archive, trash, restore, purge with confirmation), and Trash rows SHALL show days remaining before purge.

#### Scenario: Reopen from Library

- **WHEN** a user opens a past item from the Chats tab
- **THEN** its `/c/{chat_id}` view loads the full record in one navigation

#### Scenario: Purge requires confirmation

- **WHEN** a user purges a chat from Trash
- **THEN** a confirmation is required before the hard delete executes

### Requirement: Discover page

The Discover page SHALL present curated topic rubrics whose prompt cards submit their query directly into a new chat.

#### Scenario: Discover card starts research

- **WHEN** a user activates a Discover prompt card
- **THEN** a new chat starts at `/c/{chat_id}` researching that prompt

### Requirement: Settings surface

Settings SHALL expose: theme (system/light/dark), default search mode, and per-mode research configuration (iteration cap and time budget with reset-to-default); theme and default mode SHALL persist across sessions.

#### Scenario: Default mode persists

- **WHEN** a user sets the default mode to quality and reloads the app
- **THEN** the composer starts with quality selected

### Requirement: Upload attachment flow

The composer SHALL support attaching PDF/DOCX/TXT files with visible upload states (uploading, processing, ready, error) driven by the upload state machine, and attached files SHALL be visibly associated with the chat whose research can use them.

#### Scenario: Attach and research

- **WHEN** a user attaches a PDF, waits for ready, and asks a question answerable from it
- **THEN** the answer cites content retrieved from that file

### Requirement: Keyboard shortcuts

The `/` key SHALL focus the query composer from anywhere outside an editable field; Enter SHALL submit; Shift+Enter SHALL insert a newline; and the shortcut SHALL be discoverable in the composer.

#### Scenario: Slash focuses the composer

- **WHEN** a user presses `/` while browsing the page
- **THEN** focus moves to the query input without typing the character

