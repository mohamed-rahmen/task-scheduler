import pytest
import resource_limits
from resource_limits import ResourceLimits, detect_resource_limits


@pytest.mark.parametrize(
    "processes, threads",
    [(0, 8), (-1, 8), (4, 0), (4, -1)]
)
def test_invalid_resource_limits(processes, threads) -> None:
    with pytest.raises(ValueError):
        ResourceLimits(processes, threads)


@pytest.mark.parametrize(
    "cpu_count, processes, threads",
    [
        (None, 1, 2),
        (1, 1, 2),
        (4, 3, 8),
        (8, 7, 16),
        (64, 8, 32)
    ]
)
def test_detect_resource_limits(
        monkeypatch, cpu_count, processes, threads
) -> None:
    monkeypatch.setattr(
        resource_limits.os,
        "process_cpu_count",
        lambda: cpu_count
    )

    limits = detect_resource_limits()
    assert limits.max_processes == processes
    assert limits.max_threads == threads
