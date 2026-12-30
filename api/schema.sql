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