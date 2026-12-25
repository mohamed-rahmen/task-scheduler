from enum import Enum


class ProfileMatch(Enum):
    EXACT = "exact"
    APPROXIMATE = "approximate"
    INSUFFICIENT = "insufficient"


def classify_profile_match(num_tasks: int, benchmark_tasks: int, max_gap: float = 0.25) -> ProfileMatch:
    if num_tasks <= 0 or benchmark_tasks <= 0:
        raise ValueError("Number of tasks must be positive")

    if not 0 <= max_gap <= 1:
        raise ValueError("Invalid gap")

    if num_tasks == benchmark_tasks:
        return ProfileMatch.EXACT

    gap = abs(num_tasks - benchmark_tasks) / benchmark_tasks

    if gap <= max_gap:
        return ProfileMatch.APPROXIMATE

    return ProfileMatch.INSUFFICIENT
