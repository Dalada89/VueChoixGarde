from pathlib import Path

from PySide6.QtGui import QPalette
from PySide6.QtWidgets import QApplication
from pytestqt.qtbot import QtBot

from vuechoixgarde.bootstrap import create_runtime
from vuechoixgarde.ui.main_window import MainWindow
from vuechoixgarde.ui.settings_dialog import SettingsDialog, SettingsSubmission
from vuechoixgarde.ui.theme import DARK, LIGHT, render_stylesheet


def test_theme_selection_updates_application_palette_without_restart(
    qtbot: QtBot, tmp_path: Path
) -> None:
    runtime = create_runtime(tmp_path / "application-data")
    window = MainWindow(runtime)
    qtbot.addWidget(window)

    try:
        window._apply_theme("light")
        light_icon = window.image_list_button.icon().pixmap(16, 16).toImage()
        application = QApplication.instance()
        assert isinstance(application, QApplication)
        assert (
            QApplication.palette().color(QPalette.ColorRole.Window).name().upper() == LIGHT.window
        )
        assert application.styleSheet() == render_stylesheet(LIGHT)
        assert window.styleSheet() == ""

        window._apply_theme("dark")
        dark_icon = window.image_list_button.icon().pixmap(16, 16).toImage()

        assert QApplication.palette().color(QPalette.ColorRole.Window).name().upper() == DARK.window
        assert application.styleSheet() == render_stylesheet(DARK)
        assert light_icon != dark_icon
    finally:
        window.close()


def test_theme_combo_submits_selected_theme(qtbot: QtBot, tmp_path: Path) -> None:
    runtime = create_runtime(tmp_path / "application-data")
    submissions: list[SettingsSubmission] = []
    dialog = SettingsDialog(
        runtime.service.settings,
        None,
        (),
        runtime.log_directory,
        read_only=False,
        on_save=submissions.append,
        on_profile_action=lambda _action, _profile: None,
    )
    qtbot.addWidget(dialog)

    try:
        assert [
            dialog.theme_combo.itemData(index) for index in range(dialog.theme_combo.count())
        ] == [
            "system",
            "light",
            "dark",
        ]
        dialog.theme_combo.setCurrentIndex(dialog.theme_combo.findData("dark"))
        dialog._save()

        assert len(submissions) == 1
        assert submissions[0].theme == "dark"
        assert dialog.theme_combo.accessibleName()
    finally:
        dialog.reject()
        runtime.shutdown()
