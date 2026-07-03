-- Sovereign application record. Applied idempotently at startup by db/client.py.
-- SCHEMAFULL tables pin the shape; FLEXIBLE fields hold the typed-block JSON whose
-- inner shape is owned by the Pydantic models (models/blocks.py), not the DB.

-- ── chat ────────────────────────────────────────────────────────────────────
DEFINE TABLE IF NOT EXISTS chat SCHEMAFULL;
DEFINE FIELD IF NOT EXISTS title ON chat TYPE string DEFAULT "";
DEFINE FIELD IF NOT EXISTS mode ON chat TYPE string DEFAULT "balanced";
DEFINE FIELD IF NOT EXISTS upload_ids ON chat TYPE array<string> DEFAULT [];
DEFINE FIELD IF NOT EXISTS created_at ON chat TYPE datetime DEFAULT time::now();
DEFINE FIELD IF NOT EXISTS updated_at ON chat TYPE datetime DEFAULT time::now() VALUE time::now();
-- Library lifecycle — nullable, one timestamp per transition.
DEFINE FIELD IF NOT EXISTS bookmarked_at ON chat TYPE option<datetime>;
DEFINE FIELD IF NOT EXISTS archived_at ON chat TYPE option<datetime>;
DEFINE FIELD IF NOT EXISTS trashed_at ON chat TYPE option<datetime>;
DEFINE INDEX IF NOT EXISTS chat_updated ON chat FIELDS updated_at;

-- ── message ─────────────────────────────────────────────────────────────────
DEFINE TABLE IF NOT EXISTS message SCHEMAFULL;
DEFINE FIELD IF NOT EXISTS chat ON message TYPE record<chat>;
DEFINE FIELD IF NOT EXISTS role ON message TYPE string ASSERT $value IN ["user", "assistant"];
DEFINE FIELD IF NOT EXISTS query ON message TYPE string DEFAULT "";
DEFINE FIELD IF NOT EXISTS blocks ON message FLEXIBLE TYPE array DEFAULT [];
DEFINE FIELD IF NOT EXISTS sources ON message FLEXIBLE TYPE array DEFAULT [];
DEFINE FIELD IF NOT EXISTS created_at ON message TYPE datetime DEFAULT time::now();
DEFINE INDEX IF NOT EXISTS message_chat ON message FIELDS chat;

-- ── upload ──────────────────────────────────────────────────────────────────
DEFINE TABLE IF NOT EXISTS upload SCHEMAFULL;
DEFINE FIELD IF NOT EXISTS chat ON upload TYPE record<chat>;
DEFINE FIELD IF NOT EXISTS filename ON upload TYPE string;
DEFINE FIELD IF NOT EXISTS mime ON upload TYPE string;
DEFINE FIELD IF NOT EXISTS status ON upload TYPE string DEFAULT "uploading";
DEFINE FIELD IF NOT EXISTS chunk_count ON upload TYPE int DEFAULT 0;
DEFINE FIELD IF NOT EXISTS error ON upload TYPE string DEFAULT "";
DEFINE FIELD IF NOT EXISTS created_at ON upload TYPE datetime DEFAULT time::now();
DEFINE INDEX IF NOT EXISTS upload_chat ON upload FIELDS chat;

-- ── upload_chunk (vector-searchable) ────────────────────────────────────────
DEFINE TABLE IF NOT EXISTS upload_chunk SCHEMAFULL;
DEFINE FIELD IF NOT EXISTS upload ON upload_chunk TYPE record<upload>;
DEFINE FIELD IF NOT EXISTS chat ON upload_chunk TYPE record<chat>;
DEFINE FIELD IF NOT EXISTS ordinal ON upload_chunk TYPE int;
DEFINE FIELD IF NOT EXISTS content ON upload_chunk TYPE string;
DEFINE FIELD IF NOT EXISTS embedding ON upload_chunk TYPE array<float>;
-- HNSW approximate-NN index for cosine KNN (`<|k|>`) over 1024-dim embeddings.
DEFINE INDEX IF NOT EXISTS chunk_hnsw ON upload_chunk
    FIELDS embedding HNSW DIMENSION 1024 DIST COSINE TYPE F32;
DEFINE INDEX IF NOT EXISTS chunk_chat ON upload_chunk FIELDS chat;

-- ── shared_link ─────────────────────────────────────────────────────────────
DEFINE TABLE IF NOT EXISTS shared_link SCHEMAFULL;
DEFINE FIELD IF NOT EXISTS chat ON shared_link TYPE record<chat>;
DEFINE FIELD IF NOT EXISTS message ON shared_link TYPE record<message>;
DEFINE FIELD IF NOT EXISTS created_at ON shared_link TYPE datetime DEFAULT time::now();

-- ── mode_config ─────────────────────────────────────────────────────────────
DEFINE TABLE IF NOT EXISTS mode_config SCHEMAFULL;
DEFINE FIELD IF NOT EXISTS max_iterations ON mode_config TYPE int;
DEFINE FIELD IF NOT EXISTS time_budget_ms ON mode_config TYPE int;

-- Seed reference defaults only when absent — preserves Settings edits across
-- restarts (schema re-applies every startup).
IF (SELECT VALUE id FROM ONLY mode_config:speed) IS NONE {
    CREATE mode_config:speed SET max_iterations = 2, time_budget_ms = 7000;
};
IF (SELECT VALUE id FROM ONLY mode_config:balanced) IS NONE {
    CREATE mode_config:balanced SET max_iterations = 6, time_budget_ms = 16000;
};
IF (SELECT VALUE id FROM ONLY mode_config:quality) IS NONE {
    CREATE mode_config:quality SET max_iterations = 25, time_budget_ms = 35000;
};
