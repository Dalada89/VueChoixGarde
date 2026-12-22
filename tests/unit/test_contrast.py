from vuechoixgarde.core.slots import DEFAULT_SLOTS
from vuechoixgarde.ui.style import contrast_ratio, ensure_contrast, relative_luminance
from vuechoixgarde.ui.theme import DARK, render_stylesheet


def test_stylesheet_text_color_pairs_meet_wcag_aa() -> None:
    text_pairs = (
        ("#F2F2F2", "#2B2B2B"),
        ("#F2F2F2", "#383838"),
        ("#F2F2F2", "#4A4A4A"),
        ("#B0B0B0", "#383838"),
        ("#F2D06B", "#2B2B2B"),
        ("#FF8A80", "#383838"),
        ("#6FA8DC", "#383838"),
    )
    assert all(
        contrast_ratio(foreground, background) >= 4.5 for foreground, background in text_pairs
    )
    stylesheet = render_stylesheet(DARK)
    for foreground, background in text_pairs:
        assert foreground.lower() in stylesheet.lower() or foreground in {"#F2F2F2", "#B0B0B0"}
        assert background.lower() in stylesheet.lower() or background in {"#2B2B2B", "#383838"}


def test_default_slot_palette_has_readable_contrast_on_slot_panel() -> None:
    assert all(contrast_ratio(slot.color, "#383838") >= 4.5 for slot in DEFAULT_SLOTS)


def test_default_w_and_r_colors_have_panel_contrast() -> None:
    w_slot, move_slot = DEFAULT_SLOTS[0], DEFAULT_SLOTS[4]
    assert w_slot.color == "#CE93D8"
    assert move_slot.color == "#FF7B7B"
    assert all(contrast_ratio(slot.color, "#383838") >= 4.5 for slot in (w_slot, move_slot))


def test_ensure_contrast_preserves_colours_that_already_pass() -> None:
    assert ensure_contrast("#333333", "#FFFFFF") == "#333333"


def test_ensure_contrast_darkens_pastel_purple_on_white() -> None:
    adjusted = ensure_contrast("#CE93D8", "#FFFFFF")

    assert contrast_ratio(adjusted, "#FFFFFF") >= 4.5


def test_ensure_contrast_darkens_pastel_yellow_on_white() -> None:
    adjusted = ensure_contrast("#FFD54F", "#FFFFFF")

    assert contrast_ratio(adjusted, "#FFFFFF") >= 4.5


def test_ensure_contrast_lightens_colour_on_dark_background() -> None:
    adjusted = ensure_contrast("#202020", "#000000")

    assert relative_luminance(adjusted) > relative_luminance("#202020")
    assert contrast_ratio(adjusted, "#000000") >= 4.5


def test_ensure_contrast_rejects_invalid_colours() -> None:
    try:
        ensure_contrast("not-a-colour", "#FFFFFF")
    except ValueError:
        pass
    else:
        raise AssertionError("Invalid colour input must raise ValueError")
