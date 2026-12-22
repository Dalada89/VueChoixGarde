from collections.abc import Generator
from pathlib import Path

import pytest
from PIL import Image
from PySide6.QtCore import QEvent, QPoint, Qt
from PySide6.QtGui import QAction, QContextMenuEvent, QKeyEvent
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QLabel, QMessageBox, QWidget
from pytestqt.qtbot import QtBot

from vuechoixgarde.bootstrap import create_runtime
from vuechoixgarde.core.slots import Slot, SlotMode
from vuechoixgarde.ui import main_window as main_window_ui
from vuechoixgarde.ui import texts as ui_texts
from vuechoixgarde.ui.main_window import MainWindow
from vuechoixgarde.ui.texts import text


@pytest.fixture
def slot_view_window(
    qtbot: QtBot, tmp_path: Path
) -> Generator[tuple[MainWindow, Path], None, None]:
    source = tmp_path / "source"
    source.mkdir()
    for index in range(1, 4):
        Image.new("RGB", (32, 24), (40 * index, 90, 140)).save(source / f"IMG_{index}.png")
    (source / "Empty").mkdir()

    runtime = create_runtime(tmp_path / "app-data")
    runtime.service.save_preferences(
        reopen_last_folder=False,
        sort_direction="asc",
        global_slot_template=(
            Slot("KeyW", "Sorted", "#FF7B7B", SlotMode.COPY),
            Slot("KeyA", "Alternate", "#77AAFF", SlotMode.COPY),
            Slot("KeyS", "Missing", "#77CC88", SlotMode.COPY),
            Slot("KeyD", "Empty", "#DDBB66", SlotMode.COPY),
            Slot("KeyR", "Moved", "#CC88AA", SlotMode.MOVE),
            Slot("KeyZ", "Undo", "#88BB66", SlotMode.COPY),
        ),
        theme="system",
    )
    window = MainWindow(runtime)

    try:
        window.show()
        window._open_folder(source)
        qtbot.waitUntil(
            lambda: window.view is not None and window.image_view.image is not None,
            timeout=5000,
        )

        for index, name in enumerate(("IMG_1.png", "IMG_2.png")):
            window._navigate_to_image(index)
            qtbot.waitUntil(
                lambda name=name: (
                    window.view is not None and window.view.snapshot.current_name == name
                ),
                timeout=5000,
            )
            QApplication.sendEvent(window, _slot_key())
            qtbot.waitUntil(
                lambda name=name: (
                    not window._slot_operation_pending and (source / "Sorted" / name).is_file()
                ),
                timeout=8000,
            )

        window._slot_pressed(1, "IMG_1.png")
        qtbot.waitUntil(
            lambda: (
                not window._slot_operation_pending
                and (source / "Alternate" / "IMG_1.png").is_file()
            ),
            timeout=8000,
        )
        window._navigate_to_image(2)
        qtbot.waitUntil(
            lambda: window.view is not None and window.view.snapshot.current_name == "IMG_3.png",
            timeout=5000,
        )
        qtbot.waitUntil(
            lambda: (
                window._slot_status_requested is None
                and not window._slot_status_in_flight
                and not window._neighbor_decode_timer.isActive()
            ),
            timeout=5000,
        )
        yield window, source
    finally:
        if not window._ready_to_close:
            window.close()
            qtbot.waitUntil(lambda: window._ready_to_close, timeout=5000)


def _slot_key() -> QKeyEvent:
    return QKeyEvent(
        QEvent.Type.KeyPress,
        Qt.Key.Key_W,
        Qt.KeyboardModifier.NoModifier,
        25,
        0,
        0,
        "w",
        False,
        1,
    )


def _key_event(
    key: Qt.Key,
    *,
    native_scan_code: int,
    key_text: str,
    modifiers: Qt.KeyboardModifier = Qt.KeyboardModifier.NoModifier,
    auto_repeat: bool = False,
) -> QKeyEvent:
    return QKeyEvent(
        QEvent.Type.KeyPress,
        key,
        modifiers,
        native_scan_code,
        0,
        0,
        key_text,
        auto_repeat,
        1,
    )


def _slot_tile(window: MainWindow, index: int) -> QWidget:
    item = window.slot_layout.itemAt(index)
    assert item is not None
    widget = item.widget()
    assert widget is not None
    return widget


def _slot_view_banner(window: MainWindow) -> QWidget | None:
    return window.findChild(QWidget, "slotViewBanner")


def _enter_slot_view(qtbot: QtBot, window: MainWindow, index: int = 0) -> None:
    QTest.mouseClick(_slot_tile(window, index), Qt.MouseButton.LeftButton)
    qtbot.waitUntil(
        lambda: window.view is not None and window.view.snapshot.view_slot == index,
        timeout=5000,
    )


def _move_image_to_r_slot(qtbot: QtBot, window: MainWindow, source: Path) -> None:
    window._navigate_to_image(2)
    qtbot.waitUntil(
        lambda: window.view is not None and window.view.snapshot.current_name == "IMG_3.png",
        timeout=5000,
    )
    QApplication.sendEvent(
        window,
        _key_event(Qt.Key.Key_R, native_scan_code=0x1B, key_text="r"),
    )
    qtbot.waitUntil(
        lambda: (
            not window._slot_operation_pending
            and not (source / "IMG_3.png").exists()
            and (source / "Moved" / "IMG_3.png").is_file()
        ),
        timeout=8000,
    )


def _trigger_context_action(monkeypatch: pytest.MonkeyPatch, tile: QWidget) -> tuple[str, ...]:
    captured_actions: list[tuple[str, ...]] = []

    class NonModalMenu:
        def __init__(self, parent: QWidget) -> None:
            self._parent = parent
            self._actions: list[QAction] = []

        def addAction(self, label: str) -> QAction:  # noqa: N802
            action = QAction(label, self._parent)
            self._actions.append(action)
            return action

        def exec(self, _position: QPoint) -> QAction | None:
            captured_actions.append(tuple(action.text() for action in self._actions))
            if not self._actions:
                return None
            self._actions[0].trigger()
            return self._actions[0]

    monkeypatch.setattr(main_window_ui, "QMenu", NonModalMenu)
    position = tile.rect().center()
    event = QContextMenuEvent(
        QContextMenuEvent.Reason.Mouse,
        position,
        tile.mapToGlobal(position),
    )
    QApplication.sendEvent(tile, event)
    return captured_actions[0]


def test_clicking_slot_tile_opens_slot_view_with_core_progress(
    qtbot: QtBot, slot_view_window: tuple[MainWindow, Path]
) -> None:
    window, _ = slot_view_window

    QTest.mouseClick(_slot_tile(window, 0), Qt.MouseButton.LeftButton)
    qtbot.waitUntil(
        lambda: window.view is not None and window.view.snapshot.view_slot == 0,
        timeout=5000,
    )

    assert window.progress_text.text() == text(
        "progress_with_percent", current=1, total=2, percent=50
    )


def test_clicking_active_slot_tile_leaves_slot_view(
    qtbot: QtBot, slot_view_window: tuple[MainWindow, Path]
) -> None:
    window, _ = slot_view_window

    QTest.mouseClick(_slot_tile(window, 0), Qt.MouseButton.LeftButton)
    qtbot.waitUntil(
        lambda: window.view is not None and window.view.snapshot.view_slot == 0,
        timeout=5000,
    )
    QTest.mouseClick(_slot_tile(window, 0), Qt.MouseButton.LeftButton)
    qtbot.waitUntil(
        lambda: window.view is not None and window.view.snapshot.view_slot is None,
        timeout=5000,
    )


def test_context_menu_has_one_action_to_open_and_leave_slot_view(
    qtbot: QtBot,
    monkeypatch: pytest.MonkeyPatch,
    slot_view_window: tuple[MainWindow, Path],
) -> None:
    monkeypatch.setattr(ui_texts, "_LANGUAGE", "de")
    window, _ = slot_view_window

    open_actions = _trigger_context_action(monkeypatch, _slot_tile(window, 0))
    assert open_actions == ("Nur diesen Ordner anzeigen",)
    qtbot.waitUntil(
        lambda: window.view is not None and window.view.snapshot.view_slot == 0,
        timeout=5000,
    )

    leave_actions = _trigger_context_action(monkeypatch, _slot_tile(window, 0))
    assert leave_actions == ("Alle Bilder anzeigen",)
    qtbot.waitUntil(
        lambda: window.view is not None and window.view.snapshot.view_slot is None,
        timeout=5000,
    )


@pytest.mark.parametrize("index", (2, 3))
def test_unavailable_slot_tile_keeps_main_view_and_reports_reason(
    qtbot: QtBot, slot_view_window: tuple[MainWindow, Path], index: int
) -> None:
    window, _ = slot_view_window
    previous_message = window.statusBar().currentMessage()

    QTest.mouseClick(_slot_tile(window, index), Qt.MouseButton.LeftButton)
    qtbot.waitUntil(
        lambda: (
            bool(window.statusBar().currentMessage())
            and window.statusBar().currentMessage() != previous_message
        ),
        timeout=5000,
    )

    assert window.view is not None
    assert window.view.snapshot.view_slot is None


def test_clicking_another_slot_tile_switches_slot_view_directly(
    qtbot: QtBot, slot_view_window: tuple[MainWindow, Path]
) -> None:
    window, _ = slot_view_window

    QTest.mouseClick(_slot_tile(window, 0), Qt.MouseButton.LeftButton)
    qtbot.waitUntil(
        lambda: window.view is not None and window.view.snapshot.view_slot == 0,
        timeout=5000,
    )
    QTest.mouseClick(_slot_tile(window, 1), Qt.MouseButton.LeftButton)
    qtbot.waitUntil(
        lambda: window.view is not None and window.view.snapshot.view_slot == 1,
        timeout=5000,
    )


def test_slot_view_progress_and_selected_count_follow_active_images(
    qtbot: QtBot, slot_view_window: tuple[MainWindow, Path]
) -> None:
    window, _ = slot_view_window

    _enter_slot_view(qtbot, window)

    assert window.progress.maximum() == 2
    assert window.progress.value() == 1
    assert window.progress_text.text() == text(
        "progress_with_percent", current=1, total=2, percent=50
    )
    qtbot.waitUntil(
        lambda: window.selected_label.text() == text("selected_count", count=2),
        timeout=5000,
    )
    assert window.filename_label.toolTip() == "IMG_1.png"

    window._navigate_to_image(1)
    qtbot.waitUntil(
        lambda: window.view is not None and window.view.snapshot.current_name == "IMG_2.png",
        timeout=5000,
    )

    assert window.progress.value() == 2
    assert window.progress_text.text() == text(
        "progress_with_percent", current=2, total=2, percent=100
    )
    assert window.filename_label.toolTip() == "IMG_2.png"


def test_slot_view_image_panel_lists_active_images_and_keeps_copy_stars(
    qtbot: QtBot, slot_view_window: tuple[MainWindow, Path]
) -> None:
    window, _ = slot_view_window

    _enter_slot_view(qtbot, window)

    model = window.image_list.image_model
    qtbot.waitUntil(
        lambda: bool(model.data(model.index(0, 0), model.SlotColorsRole)),
        timeout=5000,
    )
    image_names = tuple(
        model.data(model.index(row, 0), Qt.ItemDataRole.DisplayRole)
        for row in range(model.rowCount())
    )

    assert model.rowCount() == 2
    assert image_names == ("IMG_1.png", "IMG_2.png")
    assert model.data(model.index(0, 0), model.SlotColorsRole) == (
        "#FF7B7B",
        "#77AAFF",
    )


def test_slot_view_banner_visibility_tracks_view_mode(
    qtbot: QtBot, slot_view_window: tuple[MainWindow, Path]
) -> None:
    window, _ = slot_view_window
    banner = _slot_view_banner(window)
    assert banner is not None
    assert banner.isHidden()

    _enter_slot_view(qtbot, window)
    qtbot.waitUntil(lambda: not banner.isHidden(), timeout=5000)

    QTest.mouseClick(_slot_tile(window, 0), Qt.MouseButton.LeftButton)
    qtbot.waitUntil(
        lambda: window.view is not None and window.view.snapshot.view_slot is None,
        timeout=5000,
    )
    assert banner.isHidden()


def test_slot_view_banner_content_accessibility_and_geometry(
    qtbot: QtBot, slot_view_window: tuple[MainWindow, Path]
) -> None:
    window, _ = slot_view_window
    banner = _slot_view_banner(window)
    assert banner is not None

    _enter_slot_view(qtbot, window)
    qtbot.waitUntil(lambda: not banner.isHidden(), timeout=5000)
    banner_text = " ".join(label.text() for label in banner.findChildren(QLabel))

    assert "W" in banner_text
    assert "Sorted" in banner_text
    assert "2" in banner_text
    assert banner.accessibleName()
    qtbot.waitUntil(
        lambda: banner.geometry().bottom() <= window.image_view.geometry().top(),
        timeout=5000,
    )


def test_slot_tiles_mark_active_and_dim_inactive_after_status_refresh(
    qtbot: QtBot, slot_view_window: tuple[MainWindow, Path]
) -> None:
    window, _ = slot_view_window

    _enter_slot_view(qtbot, window)
    qtbot.waitUntil(
        lambda: window.selected_label.text() == text("selected_count", count=2),
        timeout=5000,
    )

    assert _slot_tile(window, 0).property("slotViewActive") is True
    for index in range(1, 6):
        assert _slot_tile(window, index).property("slotDim") is True


def test_slot_view_does_not_add_top_toolbar_widgets(
    qtbot: QtBot, slot_view_window: tuple[MainWindow, Path]
) -> None:
    window, _ = slot_view_window
    central_widget = window.centralWidget()
    assert central_widget is not None
    root_layout = central_widget.layout()
    assert root_layout is not None
    upper_item = root_layout.itemAt(0)
    assert upper_item is not None
    upper = upper_item.widget()
    assert upper is not None
    upper_layout = upper.layout()
    assert upper_layout is not None
    toolbar_item = upper_layout.itemAt(0)
    assert toolbar_item is not None
    top_toolbar = toolbar_item.layout()
    assert top_toolbar is not None
    assert top_toolbar.count() == 9

    _enter_slot_view(qtbot, window)

    assert top_toolbar.count() == 9


@pytest.mark.parametrize(
    ("slot_index", "key", "native_scan_code", "key_text", "prepare_copy"),
    [
        (0, Qt.Key.Key_W, 0x19, "w", False),
        (1, Qt.Key.Key_A, 0x26, "a", False),
        (2, Qt.Key.Key_S, 0x27, "s", True),
    ],
)
def test_control_slot_key_opens_and_closes_matching_view(
    qtbot: QtBot,
    slot_view_window: tuple[MainWindow, Path],
    slot_index: int,
    key: Qt.Key,
    native_scan_code: int,
    key_text: str,
    prepare_copy: bool,
) -> None:
    window, source = slot_view_window
    if prepare_copy:
        window._slot_pressed(slot_index, "IMG_3.png")
        qtbot.waitUntil(
            lambda: (
                not window._slot_operation_pending and (source / "Missing" / "IMG_3.png").is_file()
            ),
            timeout=8000,
        )

    event = _key_event(
        key,
        native_scan_code=native_scan_code,
        key_text=key_text,
        modifiers=Qt.KeyboardModifier.ControlModifier,
    )
    QApplication.sendEvent(window, event)
    qtbot.waitUntil(
        lambda: window.view is not None and window.view.snapshot.view_slot == slot_index,
        timeout=5000,
    )

    QApplication.sendEvent(window, event)
    qtbot.waitUntil(
        lambda: window.view is not None and window.view.snapshot.view_slot is None,
        timeout=5000,
    )


def test_escape_leaves_slot_view(qtbot: QtBot, slot_view_window: tuple[MainWindow, Path]) -> None:
    window, _ = slot_view_window
    _enter_slot_view(qtbot, window)

    QApplication.sendEvent(
        window,
        _key_event(Qt.Key.Key_Escape, native_scan_code=0, key_text="\\x1b"),
    )

    qtbot.waitUntil(
        lambda: window.view is not None and window.view.snapshot.view_slot is None,
        timeout=5000,
    )


def test_control_z_undo_precedes_a_z_slot_shortcut(
    qtbot: QtBot,
    slot_view_window: tuple[MainWindow, Path],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    window, _ = slot_view_window
    assert window.view is not None
    current_view = window.view
    undo_calls: list[bool] = []

    def undo() -> object:
        undo_calls.append(True)
        return current_view

    monkeypatch.setattr(window.runtime.service, "undo_last_move", undo)
    QApplication.sendEvent(
        window,
        _key_event(
            Qt.Key.Key_Z,
            native_scan_code=0x34,
            key_text="z",
            modifiers=Qt.KeyboardModifier.ControlModifier,
        ),
    )

    qtbot.waitUntil(lambda: bool(undo_calls), timeout=5000)
    assert window.view is not None
    assert window.view.snapshot.view_slot is None


def test_auto_repeat_control_slot_shortcut_is_ignored(
    qtbot: QtBot, slot_view_window: tuple[MainWindow, Path]
) -> None:
    window, _ = slot_view_window

    QApplication.sendEvent(
        window,
        _key_event(
            Qt.Key.Key_W,
            native_scan_code=0x19,
            key_text="w",
            modifiers=Qt.KeyboardModifier.ControlModifier,
            auto_repeat=True,
        ),
    )
    qtbot.wait(100)

    assert window.view is not None
    assert window.view.snapshot.view_slot is None


@pytest.mark.parametrize(
    "modifiers",
    [
        Qt.KeyboardModifier.MetaModifier,
        Qt.KeyboardModifier.ControlModifier | Qt.KeyboardModifier.MetaModifier,
    ],
)
def test_meta_modifier_combinations_do_not_open_slot_view(
    qtbot: QtBot,
    slot_view_window: tuple[MainWindow, Path],
    modifiers: Qt.KeyboardModifier,
) -> None:
    window, _ = slot_view_window

    QApplication.sendEvent(
        window,
        _key_event(
            Qt.Key.Key_W,
            native_scan_code=0x19,
            key_text="w",
            modifiers=modifiers,
        ),
    )
    qtbot.wait(100)

    assert window.view is not None
    assert window.view.snapshot.view_slot is None


def test_active_copy_slot_key_removes_current_copy_without_changing_source(
    qtbot: QtBot, slot_view_window: tuple[MainWindow, Path]
) -> None:
    window, source = slot_view_window
    source_bytes = (source / "IMG_1.png").read_bytes()
    copy_path = source / "Sorted" / "IMG_1.png"
    _enter_slot_view(qtbot, window)

    QApplication.sendEvent(
        window,
        _key_event(Qt.Key.Key_W, native_scan_code=0x19, key_text="w"),
    )
    qtbot.waitUntil(
        lambda: (
            not window._slot_operation_pending
            and not copy_path.exists()
            and window.view is not None
            and window.view.snapshot.current_name == "IMG_2.png"
        ),
        timeout=8000,
    )

    assert (source / "IMG_1.png").read_bytes() == source_bytes
    assert window.image_list.image_model.rowCount() == 1


def test_active_move_slot_key_returns_image_to_source(
    qtbot: QtBot,
    slot_view_window: tuple[MainWindow, Path],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    window, source = slot_view_window
    monkeypatch.setattr(
        QMessageBox,
        "exec",
        lambda _box: QMessageBox.StandardButton.Cancel.value,
    )
    source_bytes = (source / "IMG_3.png").read_bytes()
    destination_image = source / "Moved" / "IMG_3.png"
    _move_image_to_r_slot(qtbot, window, source)
    _enter_slot_view(qtbot, window, index=4)

    QApplication.sendEvent(
        window,
        _key_event(Qt.Key.Key_R, native_scan_code=0x1B, key_text="r"),
    )
    qtbot.waitUntil(
        lambda: (
            not window._slot_operation_pending
            and (source / "IMG_3.png").is_file()
            and not destination_image.exists()
            and window.view is not None
            and window.view.snapshot.current_name is None
        ),
        timeout=8000,
    )

    assert (source / "IMG_3.png").read_bytes() == source_bytes
    assert window.view is not None and window.view.snapshot.view_slot == 4
    QApplication.sendEvent(
        window,
        _key_event(Qt.Key.Key_Escape, native_scan_code=0, key_text="\\x1b"),
    )
    qtbot.waitUntil(
        lambda: window.view is not None and window.view.snapshot.view_slot is None,
        timeout=5000,
    )
    assert window.image_list.image_model.rowCount() == 3


def test_other_slot_key_does_not_change_files_from_active_slot_view(
    qtbot: QtBot,
    slot_view_window: tuple[MainWindow, Path],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    window, source = slot_view_window
    monkeypatch.setattr(
        QMessageBox,
        "exec",
        lambda _box: QMessageBox.StandardButton.Cancel.value,
    )
    _enter_slot_view(qtbot, window)
    qtbot.waitUntil(
        lambda: window.selected_label.text() == text("selected_count", count=2),
        timeout=5000,
    )
    previous_message = window.statusBar().currentMessage()
    source_files = {path.name: path.read_bytes() for path in source.iterdir() if path.is_file()}

    QApplication.sendEvent(
        window,
        _key_event(Qt.Key.Key_R, native_scan_code=0x1B, key_text="r"),
    )
    qtbot.waitUntil(
        lambda: window.statusBar().currentMessage() != previous_message,
        timeout=5000,
    )

    assert window.view is not None and window.view.snapshot.view_slot == 0
    assert {
        path.name: path.read_bytes() for path in source.iterdir() if path.is_file()
    } == source_files
    assert not (source / "Moved").exists()


def test_removing_last_copy_keeps_empty_slot_view_until_escape(
    qtbot: QtBot, slot_view_window: tuple[MainWindow, Path]
) -> None:
    window, source = slot_view_window
    _enter_slot_view(qtbot, window)

    for name, next_name in (("IMG_1.png", "IMG_2.png"), ("IMG_2.png", None)):
        qtbot.waitUntil(
            lambda name=name: window.view is not None and window.view.snapshot.current_name == name,
            timeout=5000,
        )
        QApplication.sendEvent(
            window,
            _key_event(Qt.Key.Key_W, native_scan_code=0x19, key_text="w"),
        )
        qtbot.waitUntil(
            lambda next_name=next_name: (
                not window._slot_operation_pending
                and window.view is not None
                and window.view.snapshot.current_name == next_name
            ),
            timeout=8000,
        )

    assert window.view is not None and window.view.snapshot.view_slot == 0
    assert window.image_view.message == text("slot_view_empty")
    QApplication.sendEvent(
        window,
        _key_event(Qt.Key.Key_Escape, native_scan_code=0, key_text="\\x1b"),
    )
    qtbot.waitUntil(
        lambda: window.view is not None and window.view.snapshot.view_slot is None,
        timeout=5000,
    )
    assert (source / "IMG_1.png").is_file()
    assert (source / "IMG_2.png").is_file()


def test_control_z_after_main_view_move_restores_source_while_in_slot_view(
    qtbot: QtBot, slot_view_window: tuple[MainWindow, Path]
) -> None:
    window, source = slot_view_window
    _move_image_to_r_slot(qtbot, window, source)
    _enter_slot_view(qtbot, window)

    QApplication.sendEvent(
        window,
        _key_event(
            Qt.Key.Key_Z,
            native_scan_code=0x34,
            key_text="z",
            modifiers=Qt.KeyboardModifier.ControlModifier,
        ),
    )
    qtbot.waitUntil(
        lambda: (
            not window._slot_operation_pending
            and (source / "IMG_3.png").is_file()
            and not (source / "Moved" / "IMG_3.png").exists()
            and window.view is not None
            and "IMG_3.png" in window.view.snapshot.scan.images
        ),
        timeout=8000,
    )

    assert window.view is not None and window.view.snapshot.view_slot == 0
    assert window.image_list.image_model.rowCount() == 2


def test_control_z_undoes_copy_removal_in_slot_view(
    qtbot: QtBot, slot_view_window: tuple[MainWindow, Path]
) -> None:
    window, source = slot_view_window
    copy_path = source / "Sorted" / "IMG_1.png"
    _enter_slot_view(qtbot, window)

    QApplication.sendEvent(
        window,
        _key_event(Qt.Key.Key_W, native_scan_code=0x19, key_text="w"),
    )
    qtbot.waitUntil(
        lambda: (
            not window._slot_operation_pending
            and not copy_path.exists()
            and window.view is not None
            and window.view.snapshot.current_name == "IMG_2.png"
        ),
        timeout=8000,
    )
    QApplication.sendEvent(
        window,
        _key_event(
            Qt.Key.Key_Z,
            native_scan_code=0x34,
            key_text="z",
            modifiers=Qt.KeyboardModifier.ControlModifier,
        ),
    )
    qtbot.waitUntil(
        lambda: (
            copy_path.is_file()
            and window.view is not None
            and window.view.snapshot.current_name == "IMG_1.png"
            and window.view.snapshot.image_count == 2
        ),
        timeout=8000,
    )

    assert window.view is not None and window.view.snapshot.view_slot == 0
    assert window.image_list.image_model.rowCount() == 2


def test_control_z_undoes_move_return_in_slot_view(
    qtbot: QtBot, slot_view_window: tuple[MainWindow, Path]
) -> None:
    window, source = slot_view_window
    destination_image = source / "Moved" / "IMG_3.png"
    _move_image_to_r_slot(qtbot, window, source)
    _enter_slot_view(qtbot, window, index=4)
    assert window.view is not None
    returned_view = window.runtime.service.remove_from_move_slot("IMG_3.png")
    window._apply_view(returned_view)
    qtbot.waitUntil(
        lambda: (
            (source / "IMG_3.png").is_file()
            and not destination_image.exists()
            and window.view is not None
            and window.view.snapshot.current_name is None
        ),
        timeout=8000,
    )

    QApplication.sendEvent(
        window,
        _key_event(
            Qt.Key.Key_Z,
            native_scan_code=0x34,
            key_text="z",
            modifiers=Qt.KeyboardModifier.ControlModifier,
        ),
    )
    qtbot.waitUntil(
        lambda: (
            not (source / "IMG_3.png").exists()
            and destination_image.is_file()
            and window.view is not None
            and window.view.snapshot.view_slot == 4
            and window.view.snapshot.current_name == "IMG_3.png"
        ),
        timeout=8000,
    )

    assert window.image_list.image_model.rowCount() == 1


def test_modified_copy_removal_is_not_undoable(
    qtbot: QtBot,
    slot_view_window: tuple[MainWindow, Path],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    window, source = slot_view_window
    copy_path = source / "Sorted" / "IMG_1.png"
    copy_path.write_bytes(b"modified copy")
    confirmations: list[bool] = []

    def accept_confirmation(_box: QMessageBox) -> int:
        confirmations.append(True)
        return QMessageBox.StandardButton.Yes.value

    monkeypatch.setattr(QMessageBox, "exec", accept_confirmation)
    _enter_slot_view(qtbot, window)
    QApplication.sendEvent(
        window,
        _key_event(Qt.Key.Key_W, native_scan_code=0x19, key_text="w"),
    )
    qtbot.waitUntil(
        lambda: (
            not window._slot_operation_pending
            and not copy_path.exists()
            and window.view is not None
            and window.view.snapshot.current_name == "IMG_2.png"
        ),
        timeout=8000,
    )
    QApplication.sendEvent(
        window,
        _key_event(
            Qt.Key.Key_Z,
            native_scan_code=0x34,
            key_text="z",
            modifiers=Qt.KeyboardModifier.ControlModifier,
        ),
    )
    qtbot.wait(100)

    assert confirmations
    assert not copy_path.exists()
    assert window.view is not None and window.view.snapshot.current_name == "IMG_2.png"


def test_f2_and_arrows_keep_working_in_slot_view(
    qtbot: QtBot, slot_view_window: tuple[MainWindow, Path]
) -> None:
    window, _ = slot_view_window
    _enter_slot_view(qtbot, window)

    initial_visibility = window.image_list_dock.isVisible()
    QTest.keyClick(window, Qt.Key.Key_F2)
    assert window.image_list_dock.isVisible() is not initial_visibility
    QTest.keyClick(window, Qt.Key.Key_Right)
    qtbot.waitUntil(
        lambda: window.view is not None and window.view.snapshot.current_name == "IMG_2.png",
        timeout=5000,
    )
    QTest.keyClick(window, Qt.Key.Key_F2)

    assert window.image_list_dock.isVisible() is initial_visibility


def test_leaving_slot_view_restores_source_list_and_previous_filename(
    qtbot: QtBot, slot_view_window: tuple[MainWindow, Path]
) -> None:
    window, _ = slot_view_window

    _enter_slot_view(qtbot, window)
    QTest.mouseClick(_slot_tile(window, 0), Qt.MouseButton.LeftButton)
    qtbot.waitUntil(
        lambda: window.view is not None and window.view.snapshot.view_slot is None,
        timeout=5000,
    )

    model = window.image_list.image_model
    image_names = tuple(
        model.data(model.index(row, 0), Qt.ItemDataRole.DisplayRole)
        for row in range(model.rowCount())
    )

    assert model.rowCount() == 3
    assert image_names == ("IMG_1.png", "IMG_2.png", "IMG_3.png")
    assert window.filename_label.toolTip() == "IMG_3.png"
