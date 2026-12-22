"""Pure colour-contrast helpers for UI accessibility checks."""


def contrast_ratio(foreground: str, background: str) -> float:
    """Return the WCAG contrast ratio of two ``#RRGGBB`` colours."""
    first = relative_luminance(foreground)
    second = relative_luminance(background)
    lighter, darker = max(first, second), min(first, second)
    return (lighter + 0.05) / (darker + 0.05)


def relative_luminance(colour: str) -> float:
    """Return the WCAG relative luminance of a ``#RRGGBB`` colour."""
    channels = tuple(channel / 255 for channel in _channels(colour))
    linear = tuple(
        channel / 12.92 if channel <= 0.04045 else ((channel + 0.055) / 1.055) ** 2.4
        for channel in channels
    )
    return sum(
        weight * channel for weight, channel in zip((0.2126, 0.7152, 0.0722), linear, strict=True)
    )


def ensure_contrast(foreground: str, background: str, minimum: float = 4.5) -> str:
    """Adjust a colour towards the nearest contrast extreme when required."""
    channels = _channels(foreground)
    background_luminance = relative_luminance(background)
    if contrast_ratio(foreground, background) >= minimum:
        return _format_colour(channels)

    target = 0 if background_luminance > 0.5 else 255
    candidate = channels
    for percentage in range(5, 101, 5):
        fraction = percentage / 100
        candidate = (
            round(channels[0] + (target - channels[0]) * fraction),
            round(channels[1] + (target - channels[1]) * fraction),
            round(channels[2] + (target - channels[2]) * fraction),
        )
        adjusted = _format_colour(candidate)
        if contrast_ratio(adjusted, background) >= minimum:
            return adjusted
    return _format_colour(candidate)


def _channels(colour: str) -> tuple[int, int, int]:
    value = colour.removeprefix("#")
    if len(value) != 6:
        raise ValueError("colours must use #RRGGBB notation")
    try:
        return int(value[0:2], 16), int(value[2:4], 16), int(value[4:6], 16)
    except ValueError as error:
        raise ValueError("colours must use #RRGGBB notation") from error


def _format_colour(channels: tuple[int, int, int]) -> str:
    return f"#{channels[0]:02X}{channels[1]:02X}{channels[2]:02X}"
