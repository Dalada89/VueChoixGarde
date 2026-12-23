"""Calculate rounded image-list progress percentages for FR-028."""


def progress_percent(current: int, total: int) -> int:
    """Return the current position as a rounded percentage from 0 to 100."""
    if total <= 0 or current <= 0:
        return 0
    if current >= total:
        return 100
    percentage = (current * 200 + total) // (2 * total)
    return min(99, max(1, percentage))
