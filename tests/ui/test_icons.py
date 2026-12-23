import pytest
from PySide6.QtCore import QSize
from PySide6.QtGui import QIcon, QPixmap
from PySide6.QtWidgets import QApplication

ICON_NAMES = (
    "folder-open",
    "refresh-cw",
    "settings",
    "circle-help",
    "panel-right-open",
    "panel-right-close",
)
_THEME_COLOUR = "#123456"
_DISABLED_COLOUR = "#789ABC"
_OTHER_THEME_COLOUR = "#FEDCBA"


def _visible_colours(pixmap: QPixmap) -> set[str]:
    image = pixmap.toImage()
    return {
        image.pixelColor(x, y).name().upper()
        for x in range(image.width())
        for y in range(image.height())
        if image.pixelColor(x, y).alpha() > 0
    }


@pytest.mark.parametrize("name", ICON_NAMES)
def test_lucide_icon_renders_with_requested_colour(name: str, qapp: QApplication) -> None:
    from vuechoixgarde.ui.icons import lucide_icon

    icon = lucide_icon(name, _THEME_COLOUR, _DISABLED_COLOUR)
    qapp.processEvents()
    pixmap = icon.pixmap(QSize(20, 20))

    assert not icon.isNull()
    assert not pixmap.isNull()
    colours = _visible_colours(pixmap)
    assert _THEME_COLOUR in colours
    assert _OTHER_THEME_COLOUR not in colours


def test_lucide_icon_disabled_mode_uses_disabled_colour(qapp: QApplication) -> None:
    from vuechoixgarde.ui.icons import lucide_icon

    icon = lucide_icon("refresh-cw", _THEME_COLOUR, _DISABLED_COLOUR)
    qapp.processEvents()
    normal = icon.pixmap(QSize(20, 20), QIcon.Mode.Normal)
    disabled = icon.pixmap(QSize(20, 20), QIcon.Mode.Disabled)

    assert normal.toImage() != disabled.toImage()
    assert _DISABLED_COLOUR in _visible_colours(disabled)


def test_lucide_icon_unknown_name_raises_file_not_found(qapp: QApplication) -> None:
    from vuechoixgarde.ui.icons import lucide_icon

    unknown_name = "not-a-real-lucide-icon"

    with pytest.raises(FileNotFoundError, match=unknown_name):
        lucide_icon(unknown_name, _THEME_COLOUR, _DISABLED_COLOUR)
