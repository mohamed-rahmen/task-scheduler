import pytest

from resource_budget import ResourceBudget
from resource_limits import ResourceLimits
from threading import Thread, Event

def test_reserve_resources() -> None:
    budget = ResourceBudget(ResourceLimits(2, 4))
    with budget.reserve("Threads", 4):
        assert not budget._can_reserve("Threads", 1)
        assert budget._can_reserve("Processes", 2)

    assert budget._can_reserve("Threads", 4)


def test_release_after_failure() -> None:
    budget = ResourceBudget(ResourceLimits(2, 4))
    with pytest.raises(RuntimeError):
        with budget.reserve("Threads", 4):
            raise RuntimeError("Execution failed")

    assert budget._can_reserve("Threads", 4)


def test_invalid_reservation() -> None:
    budget = ResourceBudget(ResourceLimits(2, 4))
    with pytest.raises(ValueError):
        with budget.reserve("Processes", 8):
            pass

def test_wait_for_resources(monkeypatch) -> None:
    budget = ResourceBudget(ResourceLimits(2, 4))

    waiting = Event()
    acquired = Event()
    original_check = budget._can_reserve
    def check(method, workers):
        available = original_check(method, workers)

        if not available:
            waiting.set()

        return available

    monkeypatch.setattr(budget, "_can_reserve", check)

    def second_group():
        with budget.reserve("Threads", 2):
            acquired.set()

    thread = Thread(target=second_group, daemon=True)

    with budget.reserve("Threads", 4):
        thread.start()

        assert waiting.wait(timeout=3)
        assert not acquired.is_set()

    assert acquired.wait(timeout=3)

    thread.join(timeout=3)
    assert not thread.is_alive()