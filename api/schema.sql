CREATE TABLE IF NOT EXISTS jobs (
    job_id TEXT PRIMARY KEY,

    total_images INTEGER NOT NULL
        CHECK (total_images > 0),

    status TEXT NOT NULL DEFAULT 'pending'
        CHECK (status IN (
            'pending', 'running', 'completed', 'failed'
        )),

    completed_images INTEGER NOT NULL DEFAULT 0
        CHECK (completed_images >= 0),

    failed_images INTEGER NOT NULL DEFAULT 0
        CHECK (failed_images >= 0),

    duration DOUBLE PRECISION
        CHECK (duration >= 0 AND duration < 'Infinity'::double precision),

    error TEXT,

    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CHECK (completed_images + failed_images <= total_images),

    CHECK (
        status != 'completed'
        OR (completed_images = total_images AND failed_images = 0)
    )
);

CREATE TABLE IF NOT EXISTS job_requests (
    job_id TEXT PRIMARY KEY
        REFERENCES jobs(job_id) ON DELETE CASCADE,

    source_paths JSONB NOT NULL
        CHECK (jsonb_typeof(source_paths) = 'array')
        CHECK (jsonb_array_length(source_paths) > 0),

    cleanup_input_dir TEXT,

    enqueued_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,

    claimed_by TEXT,

    claimed_at TIMESTAMPTZ,

    CHECK (
        (claimed_by IS NULL) = (claimed_at IS NULL)
    )
);

ALTER TABLE job_requests
    ADD COLUMN IF NOT EXISTS attempt_count INTEGER
        NOT NULL DEFAULT 0 CHECK (attempt_count >= 0),
    ADD COLUMN IF NOT EXISTS max_attempts INTEGER
        NOT NULL DEFAULT 3 CHECK (max_attempts > 0),
    ADD COLUMN IF NOT EXISTS claim_token TEXT,
    ADD COLUMN IF NOT EXISTS lease_until TIMESTAMPTZ,
    ADD COLUMN IF NOT EXISTS result_token TEXT;

ALTER TABLE jobs ADD COLUMN IF NOT EXISTS demo_owner TEXT;
CREATE INDEX IF NOT EXISTS jobs_demo_owner_created_idx
    ON jobs (demo_owner, created_at) WHERE demo_owner IS NOT NULL;
