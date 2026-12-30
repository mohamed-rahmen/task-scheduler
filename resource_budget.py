from threading import Condition
from resource_limits import ResourceLimits
from contextlib import contextmanager
from collections.abc import Iterator


class ResourceBudget:

    def __init__(self, limits: ResourceLimits) -> None:
        self._limits = limits
        self._active_processes = 0
        self._active_threads = 0
        self._condition = Condition()

    def _can_reserve(self, execution_method: str, num_workers: int) -> bool:
        if execution_method == "Processes":
            return (
                    self._active_processes + num_workers
                    <= self._limits.max_processes
            )

        if execution_method == "Threads":
            return (
                    self._active_threads + num_workers
                    <= self._limits.max_threads
            )

        return False

    @contextmanager
    def reserve(
            self, execution_method: str, num_workers: int
    ) -> Iterator[None]:

        if not self._limits.allows(execution_method, num_workers):
            raise ValueError("Resource limits exceeded")

        with self._condition:
            self._condition.wait_for(
                lambda: self._can_reserve(execution_method, num_workers)
            )

            if execution_method == "Processes":
                self._active_processes += num_workers
            else:
                self._active_threads += num_workers

        try:
            yield
        finally:
            with self._condition:
                if execution_method == "Processes":
                    self._active_processes -= num_workers
                else:
                    self._active_threads -= num_workers

                self._condition.notify_all()
