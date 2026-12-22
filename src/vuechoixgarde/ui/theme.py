"""Application-wide theme definitions and Qt integration."""

from dataclasses import asdict, dataclass
from pathlib import Path
from string import Template
from typing import Literal

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QGuiApplication, QPalette
from PySide6.QtWidgets import QApplication

ThemeName = Literal["system", "light", "dark"]
THEME_NAMES: tuple[ThemeName, ...] = ("system", "light", "dark")
DEFAULT_THEME: ThemeName = "system"


@dataclass(frozen=True)
class ThemeColors:
    window: str
    panel: str
    hover: str
    text: str
    text_dim: str
    border_button: str
    border_input: str
    border_soft: str
    accent: str
    busy: str
    error: str
    focus: str
    handle: str
    track: str


DARK = ThemeColors(
    window="#2B2B2B",
    panel="#383838",
    hover="#4A4A4A",
    text="#F2F2F2",
    text_dim="#B0B0B0",
    border_button="#7A7A7A",
    border_input="#8A8A8A",
    border_soft="#686868",
    accent="#6FA8DC",
    busy="#F2D06B",
    error="#FF8A80",
    focus="#FFFFFF",
    handle="#777777",
    track="#4A4A4A",
)
LIGHT = ThemeColors(
    window="#ECECEC",
    panel="#FFFFFF",
    hover="#DCDCDC",
    text="#1F1F1F",
    text_dim="#5A5A5A",
    border_button="#7A7A7A",
    border_input="#767676",
    border_soft="#B0B0B0",
    accent="#1A5FB4",
    busy="#8A5A00",
    error="#B3261E",
    focus="#000000",
    handle="#A0A0A0",
    track="#D0D0D0",
)

_current: ThemeColors = DARK
_fusion_style_set = False


def resolve_colours(name: ThemeName, system_is_dark: bool | None) -> ThemeColors:
    """Resolve a configured theme name to its concrete colour set."""
    if name == "dark":
        return DARK
    if name == "light":
        return LIGHT
    return DARK if system_is_dark is None or system_is_dark else LIGHT


def render_stylesheet(colours: ThemeColors) -> str:
    """Render the QSS template with the supplied theme colours."""
    path = Path(__file__).parents[1] / "resources" / "theme.qss"
    return Template(path.read_text(encoding="utf-8")).substitute(asdict(colours))


def build_palette(colours: ThemeColors) -> QPalette:
    """Build a Qt palette for the supplied theme colours."""
    palette = QPalette()
    role_colours = (
        (QPalette.ColorRole.Window, colours.window),
        (QPalette.ColorRole.WindowText, colours.text),
        (QPalette.ColorRole.Base, colours.panel),
        (QPalette.ColorRole.AlternateBase, colours.hover),
        (QPalette.ColorRole.Text, colours.text),
        (QPalette.ColorRole.Button, colours.panel),
        (QPalette.ColorRole.ButtonText, colours.text),
        (QPalette.ColorRole.ToolTipBase, colours.panel),
        (QPalette.ColorRole.ToolTipText, colours.text),
        (QPalette.ColorRole.PlaceholderText, colours.text_dim),
        (QPalette.ColorRole.Highlight, colours.accent),
        (QPalette.ColorRole.HighlightedText, "#FFFFFF"),
    )
    for role, colour in role_colours:
        palette.setColor(role, QColor(colour))

    disabled_colour = QColor(colours.text_dim)
    for role in (
        QPalette.ColorRole.WindowText,
        QPalette.ColorRole.Text,
        QPalette.ColorRole.ButtonText,
    ):
        palette.setColor(QPalette.ColorGroup.Disabled, role, disabled_colour)
    return palette


def current_colours() -> ThemeColors:
    """Return the currently applied colour set."""
    return _current


def system_is_dark() -> bool | None:
    """Return the system colour scheme when Qt can determine it."""
    colour_scheme = QGuiApplication.styleHints().colorScheme()
    if colour_scheme == Qt.ColorScheme.Dark:
        return True
    if colour_scheme == Qt.ColorScheme.Light:
        return False
    return None


def apply_theme(name: ThemeName) -> ThemeColors:
    """Apply the selected theme to the running Qt application."""
    application = QApplication.instance()
    if not isinstance(application, QApplication):
        raise RuntimeError("A QApplication instance is required to apply a theme")

    global _current, _fusion_style_set
    colours = resolve_colours(name, system_is_dark())
    if not _fusion_style_set:
        application.setStyle("Fusion")
        _fusion_style_set = True
    application.setPalette(build_palette(colours))
    application.setStyleSheet(render_stylesheet(colours))

    _current = colours
    return colours
