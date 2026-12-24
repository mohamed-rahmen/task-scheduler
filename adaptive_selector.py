from benchmark_result import BenchmarkResult


def _matching_results(results: list[BenchmarkResult], workload: str, num_tasks: int) -> list[BenchmarkResult]:
    matching = []
    for result in results:
        if (result.workload == workload
                and result.num_tasks == num_tasks
                and result.num_workers <= num_tasks):
            matching.append(result)
    if not matching:
        raise ValueError("No matching benchmark results")
    return matching


def select_fastest(results: list[BenchmarkResult], workload: str, num_tasks: int) -> BenchmarkResult:
    return select_balanced(results, workload, num_tasks, tolerance=0.0)


def select_balanced(results: list[BenchmarkResult], workload: str, num_tasks: int,
                    tolerance: float = 0.05) -> BenchmarkResult:
    if not 0 <= tolerance <= 1:
        raise ValueError("Invalid tolerance")

    matching = _matching_results(results, workload, num_tasks)

    fastest = min(matching, key=lambda result: result.duration)

    max_duration = fastest.duration * (1 + tolerance)

    candidates = []

    for result in matching:
        if result.duration <= max_duration:
            candidates.append(result)

    return min(
        candidates,
        key=lambda result: (result.num_workers, result.duration)
    )
