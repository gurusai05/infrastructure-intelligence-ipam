BEGIN;

ALTER TABLE validation_events
    ADD COLUMN fingerprint TEXT,
    ADD COLUMN details JSONB NOT NULL DEFAULT '{}'::jsonb,
    ADD COLUMN last_seen_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    ADD COLUMN resolved_at TIMESTAMPTZ,
    ADD COLUMN occurrence_count BIGINT NOT NULL DEFAULT 1;

ALTER TABLE validation_events
    ALTER COLUMN fingerprint SET NOT NULL,
    ALTER COLUMN resolved SET NOT NULL,
    ALTER COLUMN created_at SET NOT NULL;

CREATE UNIQUE INDEX idx_validation_active_fingerprint
    ON validation_events (fingerprint)
    WHERE resolved = FALSE;

COMMIT;
