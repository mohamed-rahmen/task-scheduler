import pytest

from api.repository_factory import create_job_repository
from api.job_store import JobStore
from api.postgres_job_store import PostgresJobStore


@pytest.mark.parametrize("backend, expected", [
    ("memory", JobStore),
    ("postgres", PostgresJobStore)
])
def test_create_repository(backend, expected):
    assert isinstance(create_job_repository(backend), expected)


def test_invalid_repository():
    with pytest.raises(ValueError):
        create_job_repository("unknown")
