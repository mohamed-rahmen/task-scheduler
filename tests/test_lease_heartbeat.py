from threading import Event
from unittest.mock import Mock

import pytest

from api.job_request import JobRequest
from api.lease_heartbeat import LeaseHeartbeat


@pytest.mark.parametrize("renewed", [True, False])
def test_heartbeat_renewal(renewed):
    called = Event()

    queue = Mock()

    request = JobRequest(
        job_id="job-1",
        source_paths=("image.png",),
        cleanup_input_dir=None,
        claimed_by="worker-1",
        claim_token="token-1",
        attempt_count=1,
        max_attempts=3
    )

    def renew(*args):
        called.set()
        return renewed

    queue.renew_lease.side_effect = renew

    heartbeat = LeaseHeartbeat(
        queue,
        request,
        interval_seconds=0.01,
        lease_seconds=30
    )

    with heartbeat:
        assert called.wait(timeout=2)

    queue.renew_lease.assert_any_call(
        "job-1", "token-1", 30
    )

    assert heartbeat.lost == (not renewed)
