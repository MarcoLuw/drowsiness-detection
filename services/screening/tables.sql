CREATE TABLE IF NOT EXISTS checks (
    check_id      TEXT PRIMARY KEY,
    created_at    TEXT NOT NULL,
    result        TEXT NOT NULL,
    reason        TEXT,
    prediction    TEXT,
    p_drowsy      REAL,
    threshold     REAL,
    model         TEXT NOT NULL,
    prompt_method TEXT NOT NULL
);
