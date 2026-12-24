import json
from dataclasses import asdict
from benchmark_result import BenchmarkResult


def save_benchmark_results(results: list[BenchmarkResult], file_path: str) -> None:
    data = []
    for result in results:
        data.append(asdict(result))
    with open(file_path, "w", encoding="utf-8") as file:
        json.dump(data, file, indent=4)

def load_benchmark_results(file_path: str) -> list[BenchmarkResult]:
    with open(file_path, "r", encoding="utf-8") as file:
        data = json.load(file)
    results = []
    for item in data:
        results.append(BenchmarkResult(**item))
    return results