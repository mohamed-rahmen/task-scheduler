import logging

from threading import Event, Thread

from api.job_request import JobRequest
from api.postgres_job_queue import PostgresJobQueue

logger = logging.getLogger(__name__)


class LeaseHeartbeat:

    def __init__(
            self,
            queue: PostgresJobQueue,
            request: JobRequest,
            interval_seconds: float = 5,
            lease_seconds: int = 30
    ):
        if not 0 < interval_seconds < lease_seconds:
            raise ValueError("Invalid heartbeat interval")

        self._queue = queue
        self._request = request
        self._interval = interval_seconds
        self._lease_seconds = lease_seconds

        self._stop = Event()
        self._lost = Event()

        self._thread = Thread(
            target=self._run,
            daemon=True
        )

    @property
    def lost(self) -> bool:
        return self._lost.is_set()

    def _run(self):
        while not self._stop.wait(self._interval):

            try:
                renewed = self._queue.renew_lease(
                    self._request.job_id,
                    self._request.claim_token,
                    self._lease_seconds
                )

                if not renewed:
                    self._lost.set()
                    return

            except Exception:
                logger.exception("Heartbeat failed")
                self._lost.set()
                return

    def __enter__(self):
        self._thread.start()
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        self._stop.set()
        self._thread.join()
