from vuechoixgarde.core.slots import DEFAULT_SLOTS
from vuechoixgarde.ui.style import contrast_ratio, ensure_contrast
from vuechoixgarde.ui.theme import (
    DARK,
    LIGHT,
    THEME_NAMES,
    render_stylesheet,
    resolve_colours,
)


def test_resolve_colours_for_all_theme_and_system_scheme_combinations() -> None:
    for name in THEME_NAMES:
        for system_scheme in (None, False, True):
            colours = resolve_colours(name, system_scheme)
            if name == "system":
                expected = DARK if system_scheme is None or system_scheme else LIGHT
            elif name == "light":
                expected = LIGHT
            else:
                expected = DARK
            assert colours == expected


def test_rendered_stylesheets_contain_no_template_tokens() -> None:
    for colours in (DARK, LIGHT):
        assert "$" not in render_stylesheet(colours)


def test_theme_text_colour_pairs_meet_wcag_aa() -> None:
    pairs = (
        ("text", "window"),
        ("text", "panel"),
        ("text", "hover"),
        ("text_dim", "window"),
        ("text_dim", "panel"),
        ("accent", "panel"),
        ("accent", "window"),
        ("busy", "window"),
        ("error", "panel"),
        ("error", "window"),
    )
    for colours in (DARK, LIGHT):
        for foreground_name, background_name in pairs:
            foreground = getattr(colours, foreground_name)
            background = getattr(colours, background_name)
            assert contrast_ratio(foreground, background) >= 4.5, (
                colours,
                foreground_name,
                background_name,
            )


def test_theme_non_text_indicators_meet_minimum_contrast() -> None:
    for colours in (DARK, LIGHT):
        assert contrast_ratio(colours.border_input, colours.panel) >= 3.0
        assert contrast_ratio(colours.focus, colours.window) >= 3.0


def test_default_slot_colours_meet_contrast_after_display_adjustment() -> None:
    for colours in (DARK, LIGHT):
        for slot in DEFAULT_SLOTS:
            adjusted = ensure_contrast(slot.color, colours.panel)
            assert contrast_ratio(adjusted, colours.panel) >= 4.5
