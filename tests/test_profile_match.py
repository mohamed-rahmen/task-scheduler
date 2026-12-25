import pytest

from profile_match import ProfileMatch, classify_profile_match


@pytest.mark.parametrize(
    "num_tasks, benchmark_tasks, expected",
    [
        (16, 16, ProfileMatch.EXACT),
        (15, 16, ProfileMatch.APPROXIMATE),
        (20, 16, ProfileMatch.APPROXIMATE),
        (50, 32, ProfileMatch.INSUFFICIENT),
        (500, 32, ProfileMatch.INSUFFICIENT)
    ]
)
def test_classify_profile_match(
    num_tasks, benchmark_tasks, expected
) -> None:

    assert classify_profile_match(num_tasks, benchmark_tasks) == expected


def test_invalid_task_count() -> None:

    with pytest.raises(ValueError):
        classify_profile_match(0, 16)


def test_invalid_gap() -> None:

    with pytest.raises(ValueError):
        classify_profile_match(15, 16, -0.1)