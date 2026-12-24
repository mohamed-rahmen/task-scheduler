from benchmark_result import BenchmarkResult
from benchmark_storage import (
    save_benchmark_results,
    load_benchmark_results
)

def test_save_and_load_results(tmp_path) -> None:

    results = [
        BenchmarkResult("CPU-bound", 32, "Processes", 4, 8.0, 2.0),
        BenchmarkResult("IO-bound", 16, "Threads", 8, 4.0, 0.5)
    ]
    file_path = str(tmp_path / "results.json")
    save_benchmark_results(results, file_path)
    loaded_results = load_benchmark_results(file_path)
    assert loaded_results == results