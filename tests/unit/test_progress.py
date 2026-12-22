import pytest

from vuechoixgarde.core.progress import progress_percent


@pytest.mark.parametrize(
    ("current", "total", "expected"),
    [
        (0, 0, 0),
        (0, 10, 0),
        (1, 272, 1),
        (136, 272, 50),
        (271, 272, 99),
        (272, 272, 100),
        (1, 1, 100),
        (5, 3, 100),
        (-1, 272, 0),
        (1, -1, 0),
        (-1, -2, 0),
    ],
)
def test_progress_percent_handles_boundaries_and_rounding(
    current: int, total: int, expected: int
) -> None:
    assert progress_percent(current, total) == expected


def test_progress_percent_is_monotone_for_a_fixed_total() -> None:
    values = [progress_percent(current, 272) for current in range(273)]

    assert values == sorted(values)
