from dataclasses import dataclass


@dataclass(frozen=True)
class JobRequest:
    job_id: str
    source_paths: tuple[str, ...]
    cleanup_input_dir: str | None
    claimed_by: str
    claim_token: str
    attempt_count: int
    max_attempts: int
