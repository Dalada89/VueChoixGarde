from pathlib import Path
from unittest.mock import Mock

from PIL import Image
from PySide6.QtCore import QSize
from PySide6.QtWidgets import QToolButton
from pytestqt.qtbot import QtBot

from vuechoixgarde.bootstrap import create_runtime
from vuechoixgarde.ui import texts
from vuechoixgarde.ui.main_window import MainWindow
from vuechoixgarde.ui.texts import set_language


def _open_two_image_window(qtbot: QtBot, tmp_path: Path) -> MainWindow:
    source = tmp_path / "source"
    source.mkdir(parents=True)
    Image.new("RGB", (640, 480), "red").save(source / "IMG_1.png")
    Image.new("RGB", (640, 480), "blue").save(source / "IMG_2.png")
    window = MainWindow(create_runtime(tmp_path / "app-data"))
    qtbot.addWidget(window)
    window.show()
    window._open_folder(source)
    qtbot.waitUntil(
        lambda: window.view is not None and window.image_view.image is not None,
        timeout=5000,
    )
    return window


def test_top_bar_order_and_settings_menu(qtbot: QtBot, tmp_path: Path) -> None:
    window = _open_two_image_window(qtbot, tmp_path)

    assert window.open_button.x() < window.refresh_button.x()
    assert window.refresh_button.x() < window.profile_label.x()
    assert window.profile_label.x() < window.sort_button.x()
    assert window.sort_button.x() < window.settings_button.x()
    assert window.settings_button.x() < window.help_button.x()
    assert window.help_button.x() < window.image_list_button.x()
    assert not hasattr(window, "reconcile_button")
    assert window.sort_button.icon().isNull()
    assert window.settings_button.popupMode() == QToolButton.ToolButtonPopupMode.InstantPopup
    menu = window.settings_button.menu()
    assert menu is not None
    assert len(menu.actions()) == 2
    window.close()


def test_reconcile_action_enabled_only_with_an_open_folder(qtbot: QtBot, tmp_path: Path) -> None:
    closed_window = MainWindow(create_runtime(tmp_path / "closed-app-data"))
    qtbot.addWidget(closed_window)
    assert not closed_window.reconcile_action.isEnabled()
    closed_window.close()

    opened_window = _open_two_image_window(qtbot, tmp_path / "opened")
    assert opened_window.reconcile_action.isEnabled()
    opened_window.close()


def test_reconcile_action_calls_service(qtbot: QtBot, tmp_path: Path, monkeypatch) -> None:
    window = _open_two_image_window(qtbot, tmp_path)
    reconcile = Mock()
    monkeypatch.setattr(window.runtime.service, "reconcile", reconcile)
    monkeypatch.setattr(window, "_run_file", lambda operation: operation())

    window.reconcile_action.trigger()

    reconcile.assert_called_once_with()
    window.close()


def test_sort_button_text_changes_after_toggle(qtbot: QtBot, tmp_path: Path) -> None:
    window = _open_two_image_window(qtbot, tmp_path)
    initial_text = window.sort_button.text()
    assert initial_text in {"A-Z ↓", "Z-A ↑"}

    window._toggle_sort()
    qtbot.waitUntil(lambda: window.sort_button.text() != initial_text, timeout=5000)

    assert window.sort_button.text() in {"A-Z ↓", "Z-A ↑"}
    assert window.sort_button.toolTip()
    window.close()


def test_icon_buttons_have_tooltips_and_accessible_names(qtbot: QtBot, tmp_path: Path) -> None:
    window = _open_two_image_window(qtbot, tmp_path)

    for button in (
        window.open_button,
        window.refresh_button,
        window.settings_button,
        window.help_button,
        window.image_list_button,
    ):
        assert button.toolTip()
        assert button.accessibleName()
    assert "F5" in window.refresh_button.toolTip()
    assert "F1" in window.help_button.toolTip()
    assert "F2" in window.image_list_button.toolTip()
    assert window.open_button.toolTip()
    assert window.sort_button.toolTip()
    window.close()


def test_theme_switch_recolours_refresh_icon(qtbot: QtBot, tmp_path: Path) -> None:
    window = MainWindow(create_runtime(tmp_path / "app-data"))
    qtbot.addWidget(window)

    window._apply_theme("light")
    light_icon = window.refresh_button.icon().pixmap(QSize(20, 20)).toImage()
    window._apply_theme("dark")
    dark_icon = window.refresh_button.icon().pixmap(QSize(20, 20)).toImage()

    assert light_icon != dark_icon
    window.close()


def test_retranslation_updates_menu_and_button_texts(
    qtbot: QtBot, tmp_path: Path, monkeypatch
) -> None:
    monkeypatch.setattr(texts, "_LANGUAGE", "en")
    window = MainWindow(create_runtime(tmp_path / "app-data"))
    qtbot.addWidget(window)

    for language, open_text, settings_text, reconcile_text in (
        ("en", "Open", "Settings…\tCtrl+,", "Reconcile copy register"),
        ("fr", "Ouvrir", "Paramètres…\tCtrl+,", "Rapprocher le registre des copies"),
    ):
        set_language(language)
        window._retranslate()
        assert window.open_button.text() == open_text
        assert window.settings_action.text() == settings_text
        assert window.reconcile_action.text() == reconcile_text

    set_language("de")
    window._retranslate()
    assert window.open_button.text() == "Öffnen"
    assert window.settings_action.text() == "Einstellungen…\tStrg+,"
    assert window.reconcile_action.text() == "Kopierregister abgleichen"
    window.close()
