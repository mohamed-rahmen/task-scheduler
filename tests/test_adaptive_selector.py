from benchmark_result import BenchmarkResult
from adaptive_selector import select_fastest, select_balanced
import pytest

def test_select_fastest() -> None:

    result1 = BenchmarkResult("CPU-bound", 32, "Processes", 4, 8.0, 1.04)
    result2 = BenchmarkResult("CPU-bound", 32, "Processes", 8, 8.0, 1.0)

    results = [result1, result2]

    assert select_fastest(results, "CPU-bound", 32) is result2


def test_select_balanced() -> None:

    result1 = BenchmarkResult("CPU-bound", 32, "Processes", 2, 8.0, 1.3)
    result2 = BenchmarkResult("CPU-bound", 32, "Processes", 4, 8.0, 1.04)
    result3 = BenchmarkResult("CPU-bound", 32, "Processes", 8, 8.0, 1.0)

    results = [result1, result2, result3]

    assert select_balanced(results, "CPU-bound", 32) is result2


def test_matching_results() -> None:

    correct = BenchmarkResult("CPU-bound", 4, "Processes", 4, 4.0, 1.0)
    wrong_type = BenchmarkResult("IO-bound", 4, "Threads", 4, 4.0, 0.5)
    wrong_count = BenchmarkResult("CPU-bound", 16, "Processes", 4, 4.0, 0.5)
    too_many_workers = BenchmarkResult("CPU-bound", 4, "Threads", 8, 4.0, 0.5)

    results = [correct, wrong_type, wrong_count, too_many_workers]

    assert select_fastest(results, "CPU-bound", 4) is correct

def test_no_matching_results() -> None:

    with pytest.raises(ValueError):
        select_balanced([], "CPU-bound", 32)


def test_custom_tolerance() -> None:

    result1 = BenchmarkResult("CPU-bound", 32, "Processes", 4, 8.0, 1.08)
    result2 = BenchmarkResult("CPU-bound", 32, "Processes", 8, 8.0, 1.0)

    results = [result1, result2]

    assert select_balanced(results, "CPU-bound", 32, 0.05) is result2
    assert select_balanced(results, "CPU-bound", 32, 0.10) is result1

def test_nearest_task_count() -> None:

    result1 = BenchmarkResult("CPU-bound", 4, "Threads", 2, 2.0, 1.0)
    result2 = BenchmarkResult("CPU-bound", 16, "Processes", 4, 8.0, 2.0)
    result3 = BenchmarkResult("CPU-bound", 32, "Processes", 4, 16.0, 4.0)
    results = [result1, result2, result3]
    assert select_balanced(results, "CPU-bound", 15) is result2

def test_nearest_worker_limit() -> None:

    result1 = BenchmarkResult("CPU-bound", 4, "Threads", 2, 2.0, 1.0)
    result2 = BenchmarkResult("CPU-bound", 4, "Processes", 4, 2.0, 0.5)
    results = [result1, result2]
    assert select_balanced(results, "CPU-bound", 3) is result1


def test_equal_workers_choose_faster() -> None:

    result1 = BenchmarkResult("CPU-bound", 16, "Threads", 4, 8.0, 2.08)
    result2 = BenchmarkResult("CPU-bound", 16, "Processes", 4, 8.0, 2.0)

    results = [result1, result2]

    assert select_balanced(results, "CPU-bound", 15) is result2

def test_nearest_equal_distance() -> None:

    result1 = BenchmarkResult("CPU-bound", 4, "Threads", 2, 2.0, 1.0)
    result2 = BenchmarkResult("CPU-bound", 16, "Processes", 4, 8.0, 2.0)

    results = [result1, result2]

    assert select_balanced(results, "CPU-bound", 10) is result1