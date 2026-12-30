CREATE TABLE IF NOT EXISTS cases (
    check_id      TEXT PRIMARY KEY,
    created_at    TEXT NOT NULL,
    status        TEXT NOT NULL CHECK (status IN ('pending', 'allowed', 'denied')),
    p_drowsy      REAL NOT NULL,
    threshold     REAL NOT NULL,
    eyes          TEXT NOT NULL,
    mouth         TEXT NOT NULL,
    head          TEXT NOT NULL,
    justification TEXT NOT NULL,
    uncertainty   TEXT NOT NULL,
    decided_at    TEXT
);
