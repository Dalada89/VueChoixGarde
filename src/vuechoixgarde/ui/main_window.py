"""Minimal keyboard-driven Qt main window for image review and safe slot toggling."""

import sys
from collections.abc import Callable
from pathlib import Path
from typing import TypeVar, cast, override

from PySide6.QtCore import (
    QCoreApplication,
    QEvent,
    QLibraryInfo,
    QObject,
    QPoint,
    QSize,
    Qt,
    QTimer,
    QTranslator,
)
from PySide6.QtGui import (
    QCloseEvent,
    QFontMetrics,
    QGuiApplication,
    QImage,
    QKeyEvent,
    QKeySequence,
    QResizeEvent,
    QShortcut,
)
from PySide6.QtWidgets import (
    QApplication,
    QDialog,
    QDialogButtonBox,
    QDockWidget,
    QFileDialog,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMenu,
    QMessageBox,
    QProgressBar,
    QSizePolicy,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from vuechoixgarde.app.results import (
    FolderDeletionCase,
    FolderDeletionCheck,
    FolderDeletionResult,
    FolderDeletionStatus,
    FolderManagementError,
    FolderManagementReason,
    SlotState,
    SlotViewError,
    UseCaseStatus,
)
from vuechoixgarde.app.service import (
    PartialSettingsSaveError,
    ProfileSummary,
    SessionView,
    SlotStatusResult,
)
from vuechoixgarde.app.toggle import TogglePlan, ToggleResult
from vuechoixgarde.bootstrap import Runtime
from vuechoixgarde.core.comparison import comparison_key
from vuechoixgarde.core.folder_names import FolderNameError, validate_folder_name
from vuechoixgarde.core.keys import displayed_key_label, update_learned_key_labels
from vuechoixgarde.core.navigation import NavigationDirection
from vuechoixgarde.core.progress import progress_percent
from vuechoixgarde.core.slots import SlotMode
from vuechoixgarde.core.sorting import sort_names
from vuechoixgarde.imaging.cache import DecodedImageCache
from vuechoixgarde.imaging.size import full_resolution_decode_bounds, screen_decode_bounds
from vuechoixgarde.ports.errors import ImageDecodeError, ImageDecodeErrorReason
from vuechoixgarde.ports.imaging import DecodedImage
from vuechoixgarde.ports.log import LogEvent, LogLevel
from vuechoixgarde.ports.models import Settings
from vuechoixgarde.ui import theme
from vuechoixgarde.ui.help_dialog import HelpDialog
from vuechoixgarde.ui.icons import lucide_icon
from vuechoixgarde.ui.image_list import ImageListPanel
from vuechoixgarde.ui.image_view import ImageView
from vuechoixgarde.ui.keyboard import (
    is_image_list_toggle_key,
    is_slot_view_shortcut,
    is_zoom_reset_event,
    keyboard_event_data,
    main_window_key_filter_enabled,
    zoom_factor_from_event,
)
from vuechoixgarde.ui.settings_dialog import SettingsDialog, SettingsSubmission
from vuechoixgarde.ui.slot_tile import SlotTile
from vuechoixgarde.ui.sound import SoundPlayer
from vuechoixgarde.ui.style import ensure_contrast
from vuechoixgarde.ui.texts import set_language, text
from vuechoixgarde.ui.workers import WorkerPools

_Result = TypeVar("_Result")


_STATE_PRESENTATION = {
    SlotState.NO_DESTINATION: ("○", "state_none"),
    SlotState.READY: ("·", "state_ready"),
    SlotState.CHECKING: ("◌", "state_checking"),
    SlotState.SELECTED: ("★", "state_selected"),
    SlotState.MODIFIED: ("!", "state_modified"),
    SlotState.CONFLICT: ("⚠", "state_conflict"),
    SlotState.FAULTY: ("x", "state_faulty"),
}
_SLOT_VIEW_ERROR_TEXT = {
    SlotViewError.NO_FOLDER: "slot_view_error_no_folder",
    SlotViewError.FOLDER_MISSING: "slot_view_error_missing",
    SlotViewError.EMPTY: "slot_view_error_empty",
    SlotViewError.BUSY: "slot_view_error_busy",
}
_DECODE_TEXT = {
    ImageDecodeErrorReason.MISSING: "decode_missing",
    ImageDecodeErrorReason.UNSUPPORTED: "decode_unsupported",
    ImageDecodeErrorReason.CORRUPT: "decode_corrupt",
    ImageDecodeErrorReason.TOO_LARGE: "decode_too_large",
    ImageDecodeErrorReason.HEIC_UNAVAILABLE: "decode_heic_unavailable",
}


class _ElidingLabel(QLabel):
    """Display an elided slot name while retaining full accessible and tooltip text."""

    def __init__(self, value: str) -> None:
        super().__init__()
        self._full_text = ""
        self.setFullText(value)

    def setFullText(self, value: str) -> None:  # noqa: N802
        self._full_text = value
        self.setAccessibleName(value)
        self.setToolTip(value)
        self._update_elided_text()

    @override
    def resizeEvent(self, event: QResizeEvent) -> None:
        super().resizeEvent(event)
        self._update_elided_text()

    def _update_elided_text(self) -> None:
        self.setText(
            QFontMetrics(self.font()).elidedText(
                self._full_text,
                Qt.TextElideMode.ElideMiddle,
                max(0, self.contentsRect().width()),
            )
        )


_NAME_ERROR_TEXT = {
    FolderNameError.EMPTY: "name_empty",
    FolderNameError.ONLY_SPACES_AND_DOTS: "name_spaces_dots",
    FolderNameError.DOT_SEGMENT: "name_dot_segment",
    FolderNameError.ABSOLUTE_PATH: "name_absolute",
    FolderNameError.PATH_SEPARATOR: "name_separator",
    FolderNameError.INVALID_CHARACTER: "name_character",
    FolderNameError.TRAILING_SPACE_OR_DOT: "name_trailing",
    FolderNameError.RESERVED_DEVICE_NAME: "name_reserved",
}


class MainWindow(QMainWindow):
    """Review images, navigate without wrapping and run slot actions off the UI thread."""

    def __init__(self, runtime: Runtime) -> None:
        super().__init__()
        self.runtime = runtime
        self._theme_name: theme.ThemeName = theme.DEFAULT_THEME
        self._system_scheme_signal_connected = False
        set_language(runtime.settings.language)
        self.workers = WorkerPools()
        self.cache = DecodedImageCache(max_entries=5, max_bytes=256 * 1024 * 1024)
        self.sound_player = SoundPlayer(self)
        self.view: SessionView | None = None
        self._pending_operations = 0
        self._slot_operation_pending = False
        self._slot_feedback_timer = QTimer(self)
        self._slot_feedback_timer.setSingleShot(True)
        self._slot_feedback_timer.timeout.connect(lambda: self.statusBar().setStyleSheet(""))
        self._slot_status_in_flight = False
        self._slot_status_requested: SessionView | None = None
        self._navigation_in_flight = False
        self._queued_navigation: list[NavigationDirection] = []
        self._full_resolution_request: tuple[Path, int] | None = None
        self._full_resolution_cache: tuple[Path, DecodedImage] | None = None
        self._neighbor_decode_timer = QTimer(self)
        self._neighbor_decode_timer.setSingleShot(True)
        self._neighbor_decode_timer.setInterval(150)
        self._neighbor_decode_timer.timeout.connect(self._decode_neighbors)
        self._neighbor_decode_generation = 0
        self._neighbor_decode_paths: tuple[Path, ...] = ()
        self._image_list_active_images: tuple[str, ...] | None = None
        self._image_list_view_slot: int | None = None
        self._image_list_descending: bool | None = None
        self._image_list_names: tuple[str, ...] = ()
        self._closing = False
        self._ready_to_close = False
        self._shutdown_started = False
        self._last_direction = NavigationDirection.NEXT
        self._close_busy_timer = QTimer(self)
        self._close_busy_timer.setSingleShot(True)
        self._close_busy_timer.setInterval(1000)
        self._close_busy_timer.timeout.connect(lambda: self.busy_label.show())
        self._build_ui()
        self.image_view.zoom_changed.connect(self._on_zoom_changed)
        application = QApplication.instance()
        if application is not None:
            application.installEventFilter(self)
        self._load_qt_translation(runtime.settings.language)
        self.settings_shortcut = QShortcut(QKeySequence("Ctrl+,"), self)
        self.settings_shortcut.activated.connect(
            lambda: self._open_settings() if main_window_key_filter_enabled() else None
        )
        self.open_shortcut = QShortcut(QKeySequence.StandardKey.Open, self)
        self.open_shortcut.activated.connect(
            lambda: self._choose_folder() if main_window_key_filter_enabled() else None
        )
        self.setWindowTitle(text("app_title"))
        self.setMinimumSize(1000, 650)
        self.resize(1100, 760)
        self._apply_theme(runtime.settings.theme)
        QGuiApplication.styleHints().colorSchemeChanged.connect(self._on_system_scheme_changed)
        self._system_scheme_signal_connected = True
        self._set_open_state(False)
        if runtime.settings.reopen_last_folder and runtime.settings.last_folder:
            QTimer.singleShot(
                0, lambda: self._open_folder(Path(runtime.settings.last_folder or ""))
            )

    def _build_ui(self) -> None:
        root = QWidget(self)
        layout = QVBoxLayout(root)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        upper = QWidget()
        upper_layout = QVBoxLayout(upper)
        upper_layout.setContentsMargins(12, 12, 12, 10)
        upper_layout.setSpacing(10)

        top = QHBoxLayout()
        self.open_button = QToolButton()
        self.open_button.setText(text("open_folder_short"))
        self.open_button.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
        self.open_button.clicked.connect(self._choose_folder)
        top.addWidget(self.open_button)
        self.refresh_button = QToolButton()
        self.refresh_button.clicked.connect(lambda: self._run_file(self.runtime.service.refresh))
        top.addWidget(self.refresh_button)

        separator = QFrame()
        separator.setObjectName("toolSeparator")
        separator.setFrameShape(QFrame.Shape.VLine)
        top.addWidget(separator)

        self.profile_label = QLabel(text("empty"))
        self.profile_label.setMinimumWidth(160)
        self.profile_label.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        top.addWidget(self.profile_label, 1)
        self.sort_button = QToolButton()
        self.sort_button.setText(text("sort_ascending_short"))
        self.sort_button.clicked.connect(self._toggle_sort)
        top.addWidget(self.sort_button)

        separator = QFrame()
        separator.setObjectName("toolSeparator")
        separator.setFrameShape(QFrame.Shape.VLine)
        top.addWidget(separator)

        self.settings_button = QToolButton()
        self.settings_button.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
        self.settings_menu = QMenu(self)
        self.settings_action = self.settings_menu.addAction(text("settings_menu_item"))
        self.settings_action.triggered.connect(self._open_settings)
        self.reconcile_action = self.settings_menu.addAction(text("reconcile_menu_item"))
        self.reconcile_action.triggered.connect(
            lambda: self._run_file(self.runtime.service.reconcile)
        )
        self.settings_button.setMenu(self.settings_menu)
        top.addWidget(self.settings_button)
        self.help_button = QToolButton()
        self.help_button.clicked.connect(self._show_help)
        top.addWidget(self.help_button)
        self.image_list_button = QToolButton()
        self.image_list_button.clicked.connect(self._toggle_image_list)
        top.addWidget(self.image_list_button)

        for button in (
            self.open_button,
            self.refresh_button,
            self.sort_button,
            self.settings_button,
            self.help_button,
            self.image_list_button,
        ):
            button.setIconSize(QSize(20, 20))
            button.setMinimumHeight(32)
            button.setAutoRaise(False)
        upper_layout.addLayout(top)

        self.slot_view_banner = QFrame()
        self.slot_view_banner.setObjectName("slotViewBanner")
        self.slot_view_banner.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        banner_layout = QHBoxLayout(self.slot_view_banner)
        banner_layout.setContentsMargins(10, 6, 10, 6)
        banner_layout.setSpacing(8)
        self.slot_view_banner_stripe = QFrame()
        self.slot_view_banner_stripe.setFixedWidth(6)
        banner_layout.addWidget(self.slot_view_banner_stripe)
        banner_text_layout = QVBoxLayout()
        banner_text_layout.setContentsMargins(0, 0, 0, 0)
        banner_text_layout.setSpacing(2)
        self.slot_view_banner_text = QLabel()
        self.slot_view_banner_text.setObjectName("slotViewBannerText")
        self.slot_view_banner_text.setWordWrap(True)
        banner_text_layout.addWidget(self.slot_view_banner_text)
        self.slot_view_banner_hint = QLabel()
        self.slot_view_banner_hint.setObjectName("slotViewBannerHint")
        self.slot_view_banner_hint.setWordWrap(True)
        banner_text_layout.addWidget(self.slot_view_banner_hint)
        banner_layout.addLayout(banner_text_layout, 1)
        self.slot_view_banner.hide()
        upper_layout.addWidget(self.slot_view_banner)

        self.image_view = ImageView(text("empty"))
        self.image_view.setAccessibleName(text("image_accessible"))
        self.image_view.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        upper_layout.addWidget(self.image_view, 1)

        layout.addWidget(upper, 1)

        self.progress = QProgressBar()
        self.progress.setObjectName("progressStrip")
        self.progress.setTextVisible(False)
        self.progress.setFixedHeight(3)
        self.progress.setAccessibleName(text("progress_accessible"))
        self.progress.setRange(0, 100)
        self.progress.setValue(0)
        self.progress.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        layout.addWidget(self.progress)

        lower = QWidget()
        lower_layout = QVBoxLayout(lower)
        lower_layout.setContentsMargins(12, 8, 12, 12)
        lower_layout.setSpacing(10)
        info = QHBoxLayout()
        info.setSpacing(16)
        self.filename_label = QLabel(text("filename"))
        self.filename_label.setMinimumWidth(120)
        self.filename_label.setSizePolicy(
            QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred
        )
        info.addWidget(self.filename_label, 1)
        separator = QFrame()
        separator.setFrameShape(QFrame.Shape.VLine)
        separator.setFrameShadow(QFrame.Shadow.Plain)
        separator.setObjectName("infoSeparator")
        info.addWidget(separator)
        self.star_label = QLabel("★")
        self.star_label.setAccessibleName(text("selected_accessible"))
        self.star_label.hide()
        info.addWidget(self.star_label)
        self.selected_label = QLabel(text("selected_count", count=0))
        info.addWidget(self.selected_label)
        self.progress_text = QLabel(text("progress_with_percent", current=0, total=0, percent=0))
        self.progress_text.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        info.addWidget(self.progress_text)
        lower_layout.addLayout(info)

        self.slot_panel = QFrame()
        self.slot_panel.setObjectName("panel")
        self.slot_layout = QGridLayout(self.slot_panel)
        self.slot_layout.setContentsMargins(8, 8, 8, 8)
        self.slot_layout.setHorizontalSpacing(8)
        self.slot_layout.setVerticalSpacing(6)
        lower_layout.addWidget(self.slot_panel)
        self.busy_label = QLabel(text("busy"))
        self.busy_label.setObjectName("busyLabel")
        self.busy_label.hide()
        lower_layout.addWidget(self.busy_label)
        layout.addWidget(lower)
        self.setCentralWidget(root)
        self.image_list = ImageListPanel(self)
        self.image_list.image_requested.connect(self._navigate_to_image)
        self.image_list_dock = QDockWidget(self)
        self.image_list_dock.setObjectName("imageListDock")
        self.image_list_dock.setAccessibleName("F2")
        self.image_list_dock.setFeatures(QDockWidget.DockWidgetFeature.NoDockWidgetFeatures)
        self.image_list_dock.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.image_list_dock.setWidget(self.image_list)
        self.addDockWidget(Qt.DockWidgetArea.RightDockWidgetArea, self.image_list_dock)
        self.image_list_dock.hide()
        self.image_list_dock.visibilityChanged.connect(self._sync_image_list_button)
        self._sync_image_list_button(False)
        self.profile_label.setAccessibleName(text("current_profile"))
        self.open_button.setAccessibleName(text("open_folder"))
        self.open_button.setToolTip(text("open_folder_tooltip"))
        self.sort_button.setAccessibleName(text("sort_ascending"))
        self.sort_button.setToolTip(text("sort_tooltip_ascending"))
        self.refresh_button.setAccessibleName(text("refresh"))
        self.refresh_button.setToolTip(text("refresh_tooltip"))
        self.settings_button.setAccessibleName(text("settings"))
        self.settings_button.setToolTip(text("settings_menu_tooltip"))
        self.reconcile_action.setToolTip(text("reconcile_tooltip"))
        self.reconcile_action.setStatusTip(text("reconcile_tooltip"))
        self.help_button.setAccessibleName(text("help"))
        self.help_button.setToolTip(text("help_tooltip"))
        self.filename_label.setAccessibleName(text("filename"))
        self.selected_label.setAccessibleName(text("selected_count", count=0))
        self.progress_text.setAccessibleName(
            text("progress_with_percent", current=0, total=0, percent=0)
        )

    def _set_open_state(self, opened: bool) -> None:
        self.sort_button.setEnabled(opened)
        self.refresh_button.setEnabled(opened)
        self.reconcile_action.setEnabled(opened and self.runtime.register_available)

    def _load_qt_translation(self, language: str) -> None:
        application = QApplication.instance()
        if application is None:
            return
        translator = getattr(self, "_qt_translator", None)
        if translator is not None:
            application.removeTranslator(translator)
        self._qt_translator = None
        if language == "en":
            return
        directories = [Path(QLibraryInfo.path(QLibraryInfo.LibraryPath.TranslationsPath))]
        bundle_root = getattr(sys, "_MEIPASS", None)
        if bundle_root is not None:
            directories.extend(
                (
                    Path(bundle_root) / "PySide6" / "Qt" / "translations",
                    Path(bundle_root) / "translations",
                )
            )
        directories.append(
            Path(QCoreApplication.applicationDirPath()) / "PySide6" / "Qt" / "translations"
        )
        for directory in directories:
            translator = QTranslator(self)
            if translator.load(f"qtbase_{language}", str(directory)):
                application.installTranslator(translator)
                self._qt_translator = translator
                return

    def _retranslate(self) -> None:
        self.setWindowTitle(text("app_title"))
        descending = self.view.snapshot.descending if self.view is not None else False
        self.open_button.setText(text("open_folder_short"))
        self.sort_button.setText(
            text("sort_descending_short" if descending else "sort_ascending_short")
        )
        self.settings_action.setText(text("settings_menu_item"))
        self.reconcile_action.setText(text("reconcile_menu_item"))
        self.open_button.setToolTip(text("open_folder_tooltip"))
        self.sort_button.setToolTip(
            text("sort_tooltip_descending" if descending else "sort_tooltip_ascending")
        )
        self.refresh_button.setToolTip(text("refresh_tooltip"))
        self.settings_button.setToolTip(text("settings_menu_tooltip"))
        self.reconcile_action.setToolTip(text("reconcile_tooltip"))
        self.reconcile_action.setStatusTip(text("reconcile_tooltip"))
        self.help_button.setToolTip(text("help_tooltip"))
        self._sync_image_list_button(self.image_list_dock.isVisible())
        self.busy_label.setText(text("busy"))
        self.profile_label.setAccessibleName(text("current_profile"))
        self.open_button.setAccessibleName(text("open_folder"))
        self.sort_button.setAccessibleName(
            text("sort_descending" if descending else "sort_ascending")
        )
        self.refresh_button.setAccessibleName(text("refresh"))
        self.settings_button.setAccessibleName(text("settings"))
        self.help_button.setAccessibleName(text("help"))
        self.star_label.setAccessibleName(text("selected_accessible"))
        self.image_view.setAccessibleName(text("image_accessible"))
        self.filename_label.setAccessibleName(text("filename"))
        self.selected_label.setAccessibleName(text("selected_count", count=0))
        self.progress_text.setAccessibleName(
            text("progress_with_percent", current=0, total=0, percent=0)
        )
        self.progress.setAccessibleName(text("progress_accessible"))
        if self.view is not None:
            self._apply_view(self.view)
        else:
            self.profile_label.setText(text("empty"))
            self.profile_label.setToolTip("")
            self.image_view.set_message(text("empty"))
            self.filename_label.setText(text("filename"))
            self.filename_label.setToolTip("")
            self.selected_label.setText(text("selected_count", count=0))
            self.progress_text.setText(text("progress_with_percent", current=0, total=0, percent=0))
            self.progress.setValue(0)
            self.star_label.hide()

    def _choose_folder(self) -> None:
        folder = QFileDialog.getExistingDirectory(self, text("open_dialog_title"))
        if folder:
            self._open_folder(Path(folder))

    def _apply_theme(self, name: str) -> None:
        selected_name = (
            cast(theme.ThemeName, name) if name in theme.THEME_NAMES else theme.DEFAULT_THEME
        )
        theme.apply_theme(selected_name)
        self._theme_name = selected_name
        self._refresh_icons()
        if self.view is not None:
            self._apply_view(self.view)

    def _refresh_icons(self) -> None:
        colours = theme.current_colours()
        self.open_button.setIcon(lucide_icon("folder-open", colours.text, colours.text_dim))
        self.refresh_button.setIcon(lucide_icon("refresh-cw", colours.text, colours.text_dim))
        self.settings_button.setIcon(lucide_icon("settings", colours.text, colours.text_dim))
        self.help_button.setIcon(lucide_icon("circle-help", colours.text, colours.text_dim))
        self._sync_image_list_button(self.image_list_dock.isVisible())

    def _on_system_scheme_changed(self, *_: object) -> None:
        if self._theme_name == "system":
            self._apply_theme("system")

    def _sync_image_list_button(self, expanded: bool) -> None:
        colours = theme.current_colours()
        icon_name = "panel-right-close" if expanded else "panel-right-open"
        self.image_list_button.setIcon(lucide_icon(icon_name, colours.text, colours.text_dim))
        self.image_list_button.setProperty("panelExpanded", expanded)
        self.image_list_button.setToolTip(text("image_list_toggle_tooltip"))
        self.image_list_button.setAccessibleName(text("image_list_toggle_accessible"))

    def _toggle_image_list(self) -> None:
        self.image_list_dock.setVisible(not self.image_list_dock.isVisible())

    def _navigate_to_image(self, index: int) -> None:
        if self.view is not None:
            self._run_file(lambda: self.runtime.service.navigate_to(index))

    def _open_folder(self, path: Path) -> None:
        self._run_file(lambda: self.runtime.service.open_folder(path))

    def _show_help(self) -> None:
        HelpDialog(self.view, self).exec()

    def _open_settings(self) -> None:
        if self._pending_operations or self._slot_operation_pending:
            self.statusBar().showMessage(text("settings_busy"), 2500)
            return
        if self.runtime.register_available:
            self._run_file(self.runtime.service.profile_catalog, self._show_settings)
        else:
            self._show_settings((), None)

    def _show_settings(self, profiles: tuple[ProfileSummary, ...], error: Exception | None) -> None:
        if error is not None:
            self._show_error(error)
            return
        current_profile = (
            self.view.snapshot.profile
            if self.runtime.register_available and self.view is not None
            else None
        )
        dialog: SettingsDialog

        def save_preferences(submission: SettingsSubmission) -> None:
            def save() -> tuple[SessionView | None, Settings, Exception | None]:
                try:
                    view = self.runtime.service.save_settings_and_profile_slots(
                        reopen_last_folder=submission.reopen_last_folder,
                        sort_direction=submission.sort_direction,
                        language=submission.language,
                        sound_enabled=submission.sound_enabled,
                        theme=submission.theme,
                        global_slot_template=submission.global_slot_template,
                        profile_slots=submission.profile_slots,
                        learned_key_labels=submission.learned_key_labels,
                        renames=submission.renames,
                    )
                    return view, self.runtime.service.settings, None
                except Exception as error:
                    return None, self.runtime.service.settings, error

            def saved(
                value: tuple[SessionView | None, Settings, Exception | None],
                _error: Exception | None,
            ) -> None:
                view, settings, error = value
                if error is not None:
                    dialog.set_busy(False)
                    if isinstance(error, FolderManagementError):
                        if error.reason is FolderManagementReason.MODE_CHANGE_BLOCKED:
                            dialog.set_message(
                                text(
                                    "slot_mode_change_blocked",
                                    name=error.destination_name or "",
                                )
                            )
                            return
                        reason_text = {
                            FolderManagementReason.NAME_OCCUPIED: "rename_name_occupied",
                            FolderManagementReason.INVALID_NAME: "rename_invalid_name",
                            FolderManagementReason.OLD_FOLDER_FAULTY: "rename_old_faulty",
                            FolderManagementReason.RENAME_FAILED: "rename_failed",
                            FolderManagementReason.ROLLBACK_FAILED: "rename_rollback_failed",
                            FolderManagementReason.RECOVERY_FAILED: "rename_recovery_failed",
                            FolderManagementReason.UNAVAILABLE: "rename_unavailable",
                        }.get(error.reason, "rename_failed")
                        dialog.set_message(
                            text(
                                reason_text,
                                old=error.old_name or "",
                                new=error.new_name or "",
                            )
                        )
                    else:
                        dialog.set_message(
                            text("partial_settings_save_failed")
                            if isinstance(error, PartialSettingsSaveError)
                            else text("settings_save_failed")
                        )
                        self._show_error(error)
                    return
                self._apply_theme(submission.theme)
                set_language(settings.language)
                self._load_qt_translation(settings.language)
                self._retranslate()
                if view is not None:
                    self._apply_view(view)
                dialog.accept()
                if view is not None and view.renamed:
                    message = "; ".join(
                        text("destination_folder_renamed", old=old, new=new)
                        for old, new in view.renamed
                    )
                    self.statusBar().showMessage(message, 3500)
                else:
                    self.statusBar().showMessage(text("settings_saved"), 2500)

            self._run_file(save, saved)

        def request_destination_delete(slot_index: int) -> None:
            dialog.set_busy(True)

            def inspect() -> tuple[FolderDeletionCheck | None, Exception | None]:
                try:
                    return self.runtime.service.inspect_destination_folder(slot_index), None
                except Exception as error:
                    return None, error

            def inspected(
                value: tuple[FolderDeletionCheck | None, Exception | None],
                _error: Exception | None,
            ) -> None:
                dialog.set_busy(False)
                check, error = value
                if error is not None:
                    self._show_folder_management_error(dialog, error)
                elif check is not None:
                    confirm_and_delete(check)

            self._run_file(inspect, inspected)

        def confirm_and_delete(check: FolderDeletionCheck) -> None:
            if not self._ask_folder_delete_confirmation(dialog, check):
                return

            dialog.set_busy(True)

            def delete() -> tuple[
                FolderDeletionResult | None, SessionView | None, Exception | None
            ]:
                try:
                    result = self.runtime.service.delete_destination_folder(check.slot_index, check)
                    return result, self.runtime.service.current_view(), None
                except Exception as error:
                    return None, None, error

            def deleted(
                value: tuple[FolderDeletionResult | None, SessionView | None, Exception | None],
                _error: Exception | None,
            ) -> None:
                dialog.set_busy(False)
                result, view, error = value
                if error is not None:
                    self._show_folder_management_error(dialog, error)
                    return
                if result is None:
                    return
                if result.status is FolderDeletionStatus.CHECK_CHANGED:
                    self.statusBar().showMessage(text("delete_folder_check_changed"), 4000)
                    confirm_and_delete(result.check)
                    return
                if view is not None:
                    self._apply_view(view)
                    dialog.update_profile(view.snapshot.profile)
                if result.status is FolderDeletionStatus.DELETED:
                    self.statusBar().showMessage(
                        text(
                            "delete_folder_done",
                            name=result.check.folder_name,
                            count=result.deleted_count,
                        ),
                        3500,
                    )
                elif result.status is FolderDeletionStatus.REMOVED_INFO:
                    self.statusBar().showMessage(
                        text("delete_folder_info_removed", name=result.check.folder_name), 3500
                    )
                elif result.status is FolderDeletionStatus.DETACHED:
                    QMessageBox.warning(
                        dialog,
                        text("delete_folder_title"),
                        text("delete_folder_foreign_warning", name=result.check.folder_name),
                    )
                elif result.status is FolderDeletionStatus.PARTIAL:
                    QMessageBox.warning(
                        dialog,
                        text("delete_folder_title"),
                        text(
                            "delete_folder_partial",
                            name=result.check.folder_name,
                            count=result.deleted_count,
                        ),
                    )

            self._run_file(delete, deleted)

        def profile_action(action: str, profile_id: str | None) -> None:
            def update() -> tuple[
                tuple[ProfileSummary, ...] | None, SessionView | None, Exception | None
            ]:
                try:
                    service = self.runtime.service
                    if action == "save_profile_as_template":
                        service.save_profile_as_template()
                    elif action == "reset_global_template":
                        service.reset_global_template()
                    elif action == "reset_current_profile":
                        service.reset_profile_to_template()
                    elif action == "assign_orphan" and profile_id is not None:
                        service.reassign_orphan(profile_id)
                    elif action == "delete_profile" and profile_id is not None:
                        service.delete_profile(profile_id)
                    return service.profile_catalog(), service.current_view(), None
                except Exception as error:
                    return None, None, error

            def updated(
                value: tuple[
                    tuple[ProfileSummary, ...] | None, SessionView | None, Exception | None
                ],
                _error: Exception | None,
            ) -> None:
                updated_profiles, view, error = value
                dialog.set_busy(False)
                if error is not None:
                    dialog.set_message(text("profile_action_failed"))
                    self._show_error(error)
                    return
                if view is not None:
                    self._apply_view(view)
                if updated_profiles is not None:
                    dialog.refresh_profiles(updated_profiles)
                dialog.set_message(text("profile_action_done"))
                self.statusBar().showMessage(text("profile_action_done"), 3000)

            self._run_file(update, updated)

        dialog = SettingsDialog(
            self.runtime.service.settings,
            current_profile,
            profiles,
            self.runtime.log_directory,
            read_only=not self.runtime.settings_writable,
            on_save=save_preferences,
            on_profile_action=profile_action,
            on_delete_request=request_destination_delete,
            parent=self,
        )
        dialog.exec()

    def _toggle_sort(self) -> None:
        if self.view is None:
            return
        descending = not self.view.snapshot.descending
        self._run_file(lambda: self.runtime.service.set_sort_direction(descending))

    def _run_file(
        self,
        function: Callable[[], _Result],
        callback: Callable[[_Result, Exception | None], None] | None = None,
    ) -> None:
        if self._closing:
            return
        self._pending_operations += 1
        self.busy_label.hide()
        self._close_busy_timer.start()

        def finished(result: object, error: Exception | None) -> None:
            self._pending_operations = max(0, self._pending_operations - 1)
            if self._pending_operations == 0:
                self._close_busy_timer.stop()
                self.busy_label.hide()
            if self._closing:
                return
            if error is not None:
                self._show_error(error)
                if self._slot_operation_pending:
                    self._finish_slot_action()
                return
            if isinstance(result, SessionView):
                self._apply_view(result)
            if callback is not None:
                callback(cast(_Result, result), error)

        self.workers.file_operations.submit(cast(Callable[[], object], function), finished)

    def _apply_view(self, view: SessionView) -> None:
        self.view = view
        snapshot = view.snapshot
        self._set_open_state(True)
        active_slot = (
            snapshot.profile.slots[snapshot.view_slot] if snapshot.view_slot is not None else None
        )
        if active_slot is None:
            self.slot_view_banner.hide()
            self.slot_view_banner.setAccessibleName("")
            self.image_view.set_accent_color(None)
        else:
            key_label = (
                displayed_key_label(
                    active_slot.key_position, dict(view.settings.learned_key_labels)
                )
                or "?"
            )
            destination_name = active_slot.destination_name or text("no_name")
            banner_text = text(
                "slot_view_banner",
                key=key_label,
                name=destination_name,
                count=snapshot.image_count,
            )
            banner_hint = text("slot_view_banner_hint", key=key_label)
            self.slot_view_banner_text.setText(banner_text)
            self.slot_view_banner_hint.setText(banner_hint)
            banner_colour = ensure_contrast(active_slot.color, theme.current_colours().panel)
            self.slot_view_banner_stripe.setStyleSheet(f"background-color: {banner_colour};")
            self.slot_view_banner.setAccessibleName(f"{banner_text}. {banner_hint}")
            self.slot_view_banner.show()
            self.image_view.set_accent_color(active_slot.color)
        active_images = snapshot.active_images
        if (
            active_images != self._image_list_active_images
            or snapshot.view_slot != self._image_list_view_slot
            or snapshot.descending != self._image_list_descending
        ):
            self._image_list_names = tuple(
                sort_names(active_images, descending=snapshot.descending)
            )
            self._image_list_active_images = active_images
            self._image_list_view_slot = snapshot.view_slot
            self._image_list_descending = snapshot.descending
            self.image_list.set_images(self._image_list_names)
        current_index = snapshot.image_index - 1 if snapshot.current_name is not None else None
        self.image_list.set_current_index(current_index)
        self.profile_label.setText(Path(snapshot.source_path).name or snapshot.source_path)
        self.profile_label.setToolTip(text("source_folder", path=snapshot.source_path))
        self.sort_button.setText(
            text("sort_descending_short" if snapshot.descending else "sort_ascending_short")
        )
        self.sort_button.setAccessibleName(
            text("sort_descending" if snapshot.descending else "sort_ascending")
        )
        self.sort_button.setToolTip(
            text("sort_tooltip_descending" if snapshot.descending else "sort_tooltip_ascending")
        )
        self.sort_button.setEnabled(self.runtime.settings_writable)
        current_name = snapshot.current_name
        progress_current = snapshot.image_index if current_name is not None else 0
        self.progress_text.setText(
            text(
                "progress_with_percent",
                current=progress_current,
                total=snapshot.image_count,
                percent=progress_percent(progress_current, snapshot.image_count),
            )
        )
        self.progress.setRange(0, max(1, snapshot.image_count))
        self.progress.setValue(progress_current)
        if current_name is None:
            self.filename_label.setText(text("filename"))
            self.filename_label.setToolTip("")
            self.selected_label.setText(text("selected_count", count=view.selected_image_count))
            self.star_label.hide()
            self.image_view.set_image(None)
            self.image_view.set_message(
                text("slot_view_empty") if snapshot.view_slot is not None else text("empty_folder")
            )
        else:
            metrics = QFontMetrics(self.filename_label.font())
            display_name = metrics.elidedText(
                current_name, Qt.TextElideMode.ElideMiddle, max(80, self.filename_label.width())
            )
            self.filename_label.setText(display_name)
            self.filename_label.setToolTip(current_name)
            self.selected_label.setText(text("selected_count", count=view.selected_image_count))
            self.star_label.setVisible(SlotState.SELECTED in view.slot_states)
            self._request_neighborhood(view)
        if snapshot.recovery_pending or snapshot.checking:
            self.statusBar().showMessage(text("checking"))
        elif snapshot.boundary_reached:
            cue = (
                "boundary"
                if self._last_direction is NavigationDirection.NEXT
                else "previous_boundary"
            )
            self.statusBar().showMessage(text(cue), 1800)
        if view.warning is not None:
            self.statusBar().showMessage(text(view.warning), 5000)
        self.selected_label.setAccessibleName(self.selected_label.text())
        self.progress_text.setAccessibleName(self.progress_text.text())
        self._render_slots(view)
        self._schedule_slot_status(view)

    def _schedule_slot_status(self, view: SessionView) -> None:
        self._slot_status_requested = view
        self._neighbor_decode_timer.start()

    def _dispatch_slot_status(self) -> None:
        if self._closing or self._slot_status_in_flight or self._slot_status_requested is None:
            return
        view, self._slot_status_requested = self._slot_status_requested, None
        if self.view is None or view.generation != self.view.generation:
            return
        self._slot_status_in_flight = True

        def load() -> tuple[SlotStatusResult | None, str | None]:
            try:
                return (
                    self.runtime.service.slot_status(view.snapshot.current_name, view.generation),
                    None,
                )
            except Exception:
                return None, "slot_status_failed"

        self._run_file(load, self._slot_status_finished)

    def _slot_status_finished(
        self, value: tuple[SlotStatusResult | None, str | None], _error: Exception | None
    ) -> None:
        self._slot_status_in_flight = False
        result, warning = value
        view = self.view
        if (
            result is not None
            and view is not None
            and result.generation == view.generation
            and result.image_name == view.snapshot.current_name
            and len(result.slot_states) == len(view.snapshot.profile.slots)
        ):
            self.view = SessionView(
                view.snapshot,
                result.slot_states,
                result.selected_image_count,
                view.settings,
                view.generation,
                result.warning,
            )
            self.image_list.set_slot_info(result.image_slot_info)
            self.selected_label.setText(text("selected_count", count=result.selected_image_count))
            self.star_label.setVisible(SlotState.SELECTED in result.slot_states)
            self._render_slots(self.view)
            warning = result.warning
        if warning is not None:
            self.statusBar().showMessage(text(warning), 5000)
        if self._slot_status_requested is not None and not self._neighbor_decode_timer.isActive():
            QTimer.singleShot(0, self._dispatch_slot_status)

    def _render_slots(self, view: SessionView) -> None:
        while self.slot_layout.count():
            item = self.slot_layout.takeAt(0)
            if item is not None:
                widget = item.widget()
                if widget is not None:
                    widget.deleteLater()
        snapshot = view.snapshot
        labels = dict(view.settings.learned_key_labels)
        for index, slot in enumerate(snapshot.profile.slots):
            container = SlotTile(index)
            is_active = snapshot.view_slot == index
            container.setProperty("slotViewActive", is_active)
            container.setProperty("slotDim", snapshot.view_slot is not None and not is_active)
            style = container.style()
            style.unpolish(container)
            style.polish(container)
            container.clicked.connect(self._slot_tile_clicked)
            container.context_requested.connect(self._slot_tile_menu)
            row = QHBoxLayout(container)
            row.setContentsMargins(4, 2, 4, 2)
            stripe = QFrame()
            stripe.setObjectName("slotStripe")
            stripe.setFixedWidth(6)
            stripe_colour = ensure_contrast(slot.color, theme.current_colours().panel)
            stripe.setStyleSheet(f"background-color: {stripe_colour};")
            row.addWidget(stripe)
            key_label = displayed_key_label(slot.key_position, labels) or "?"
            container.setToolTip(text("slot_view_tile_tooltip", key=key_label))
            key_widget = QLabel(key_label)
            key_widget.setObjectName("keyLabel")
            key_widget.setMinimumWidth(24)
            row.addWidget(key_widget)
            name_widget = _ElidingLabel(slot.destination_name or "—")
            name_widget.setObjectName("slotName")
            name_widget.setMinimumWidth(0)
            row.addWidget(name_widget, 1)
            state = view.slot_states[index]
            symbol, label_key = _STATE_PRESENTATION[state]
            state_text = text(label_key)
            state_widget = QLabel(f"{symbol} {state_text}")
            state_widget.setObjectName("slotState")
            state_widget.setAccessibleName(
                text(
                    "slot_accessible",
                    key=key_label,
                    name=slot.destination_name or text("no_name"),
                    state=state_text,
                )
            )
            row.addWidget(state_widget)
            columns = 6
            self.slot_layout.addWidget(container, index // columns, index % columns)
        slot_actions_enabled = self.runtime.register_available and not self._slot_operation_pending
        self.slot_panel.setEnabled(slot_actions_enabled)

    def _slot_tile_clicked(self, slot_index: int) -> None:
        if self.view is None:
            self.statusBar().showMessage(text("slot_view_error_no_folder"), 5000)
            return
        if self.view.snapshot.view_slot == slot_index:
            self._leave_slot_view()
            return
        self._open_slot_view(slot_index)

    def _open_slot_view(self, slot_index: int) -> None:
        if self.view is None:
            self.statusBar().showMessage(text("slot_view_error_no_folder"), 5000)
            return

        def show_error(result: SessionView, _error: Exception | None) -> None:
            slot_view_error = result.slot_view_error
            if slot_view_error is None:
                return
            message_key = _SLOT_VIEW_ERROR_TEXT[slot_view_error]
            self.statusBar().showMessage(text(message_key), 5000)

        self._run_file(
            lambda: self.runtime.service.enter_slot_view(slot_index),
            show_error,
        )

    def _leave_slot_view(self) -> None:
        if self.view is None:
            self.statusBar().showMessage(text("slot_view_error_no_folder"), 5000)
            return

        def show_error(result: SessionView, _error: Exception | None) -> None:
            slot_view_error = result.slot_view_error
            if slot_view_error is None:
                return
            message_key = _SLOT_VIEW_ERROR_TEXT[slot_view_error]
            self.statusBar().showMessage(text(message_key), 5000)

        self._run_file(self.runtime.service.leave_slot_view, show_error)

    def _slot_tile_menu(self, slot_index: int, position: QPoint) -> None:
        is_active = self.view is not None and self.view.snapshot.view_slot == slot_index
        action_key = "slot_view_menu_leave" if is_active else "slot_view_menu_open"
        menu = QMenu(self)
        action = menu.addAction(text(action_key))
        action.triggered.connect(lambda _checked=False: self._slot_tile_clicked(slot_index))
        menu.exec(position)

    def _request_neighborhood(self, view: SessionView) -> None:
        snapshot = view.snapshot
        current_name = snapshot.current_name
        self._neighbor_decode_timer.stop()
        self._neighbor_decode_paths = ()
        if current_name is None:
            self.cache.clear()
            self.image_view.set_image(None)
            self.image_view.set_message(text("empty_folder"))
            return
        ordered = sort_names(snapshot.active_images, descending=snapshot.descending)
        try:
            index = ordered.index(current_name)
        except ValueError:
            self.image_view.set_message(text("decode_missing"))
            return
        names = ordered[max(0, index - 2) : index + 3]
        image_root = Path(snapshot.image_root)
        paths = tuple(image_root / name for name in names)
        generation = self.cache.begin_generation(paths)
        self._full_resolution_request = None
        self._full_resolution_cache = None
        current_path = image_root / current_name
        cached = self.cache.get(current_path)
        if cached is not None:
            self._show_decoded(cached)
        else:
            self.image_view.set_image(None)
            self.image_view.set_message(text("busy"))
        self._request_decode(current_path, generation)
        self._neighbor_decode_generation = generation
        self._neighbor_decode_paths = tuple(path for path in paths if path != current_path)
        self._neighbor_decode_timer.start()

    def _decode_neighbors(self) -> None:
        generation = self._neighbor_decode_generation
        paths, self._neighbor_decode_paths = self._neighbor_decode_paths, ()
        if not self._closing and generation == self.cache.generation:
            for path in paths:
                self._request_decode(path, generation)
        if not self._closing and self._slot_status_requested is not None:
            self._dispatch_slot_status()

    def _request_decode(self, path: Path, generation: int) -> None:
        if self.cache.get(path) is not None:
            return
        decoder = self.runtime.decoder
        max_width, max_height = self._decode_bounds()

        def decode() -> DecodedImage:
            return decoder.decode(path, max_width, max_height)

        self.workers.image_decoding.submit(
            decode,
            lambda result, error: self._decode_finished(path, generation, result, error),
            should_run=lambda: generation == self.cache.generation,
        )

    def _decode_bounds(self) -> tuple[int, int]:
        screens = QApplication.screens()
        if not screens:
            return screen_decode_bounds(
                max(1, self.image_view.width()),
                max(1, self.image_view.height()),
                max(1.0, self.devicePixelRatioF()),
            )
        width = max(screen.geometry().width() for screen in screens)
        height = max(screen.geometry().height() for screen in screens)
        ratio = max(screen.devicePixelRatio() for screen in screens)
        return screen_decode_bounds(width, height, ratio)

    def _decode_finished(
        self, path: Path, generation: int, result: object, error: Exception | None
    ) -> None:
        if result is None and error is None:
            return
        if self._closing or generation != self.cache.generation:
            return
        current_path = self.view.snapshot.current_path if self.view is not None else None
        if error is not None:
            if path == current_path:
                self.image_view.set_image(None)
                self.image_view.set_message(_decode_message(error))
            return
        if isinstance(result, DecodedImage):
            self.cache.put(path, generation, result)
            if path == current_path:
                self._show_decoded(result)

    def _on_zoom_changed(self, scale: float) -> None:
        if scale <= 1.5 or self.view is None or self.image_view.image is None:
            return
        snapshot = self.view.snapshot
        path = snapshot.current_path
        if path is None:
            return
        generation = self.cache.generation
        request = (path, generation)
        if self._full_resolution_cache is not None and self._full_resolution_cache[0] == path:
            self.image_view.set_full_resolution_image(
                _qimage_from_decoded(self._full_resolution_cache[1])
            )
            return
        if self._full_resolution_request == request:
            return
        self._full_resolution_request = request
        decoder = self.runtime.decoder
        max_width, max_height = full_resolution_decode_bounds()

        def decode() -> DecodedImage:
            decode_full_resolution = getattr(decoder, "decode_full_resolution", None)
            if callable(decode_full_resolution):
                return cast(DecodedImage, decode_full_resolution(path))
            return decoder.decode(path, max_width, max_height)

        self.workers.image_decoding.submit(
            decode,
            lambda result, error: self._full_resolution_decode_finished(
                path, generation, result, error
            ),
            should_run=lambda: generation == self.cache.generation,
        )

    def _full_resolution_decode_finished(
        self, path: Path, generation: int, result: object, error: Exception | None
    ) -> None:
        if error is not None or self._closing or generation != self.cache.generation:
            return
        current_path = self.view.snapshot.current_path if self.view is not None else None
        if path != current_path or not isinstance(result, DecodedImage):
            return
        self._full_resolution_cache = (path, result)
        self.image_view.set_full_resolution_image(_qimage_from_decoded(result))

    def _show_decoded(self, image: DecodedImage) -> None:
        self.image_view.set_image(_qimage_from_decoded(image))

    def _slot_pressed(self, slot_index: int, image_name: str) -> None:
        if self._slot_operation_pending:
            self.statusBar().showMessage(text("busy_slot"), 1200)
            return
        if not self.runtime.register_available:
            return
        if self.view is not None and self.view.snapshot.view_slot is not None:
            active_slot_index = self.view.snapshot.view_slot
            slot = self.view.snapshot.profile.slots[slot_index]
            if slot_index != active_slot_index:
                key = (
                    displayed_key_label(
                        slot.key_position, dict(self.view.settings.learned_key_labels)
                    )
                    or "?"
                )
                self.statusBar().showMessage(text("slot_view_other_slot", key=key), 1200)
                return
            if slot.mode is SlotMode.MOVE:
                self._slot_operation_pending = True
                self._run_file(
                    lambda: self.runtime.service.remove_from_move_slot(image_name),
                    lambda view, error: self._handle_move_slot_return(view, error, slot_index),
                )
                return
        self._slot_operation_pending = True
        self._run_file(
            lambda: self.runtime.service.plan_slot(image_name, slot_index),
            lambda result, _: self._handle_plan(result, image_name, slot_index),
        )

    def _handle_plan(self, plan: TogglePlan, image_name: str, slot_index: int) -> None:
        if plan.status is UseCaseStatus.NAME_REQUIRED:
            name = self._ask_destination_name(slot_index)
            if name is None:
                self._finish_slot_action()
                return
            self._run_file(
                lambda: self.runtime.service.name_slot_and_plan(image_name, slot_index, name),
                lambda result, _: self._handle_plan(result, image_name, slot_index),
            )
            return
        if plan.status is UseCaseStatus.MODIFIED_CONFIRMATION_REQUIRED:
            self._ask_modified_confirmation(plan)
            return
        if plan.status not in {UseCaseStatus.OK, UseCaseStatus.CONFLICT}:
            self._show_error(RuntimeError(plan.detail or plan.status.value))
            self._finish_slot_action()
            return
        self._run_execute(plan, confirmed_modified=False)

    def _run_execute(self, plan: TogglePlan, *, confirmed_modified: bool) -> None:
        self._run_file(
            lambda: self.runtime.service.execute_plan(plan, confirmed_modified=confirmed_modified),
            lambda result, _: self._handle_toggle_result(result, plan),
        )

    def _handle_toggle_result(
        self, value: tuple[ToggleResult, SessionView], plan: TogglePlan
    ) -> None:
        result, view = value
        self._apply_view(view)
        if result.status is UseCaseStatus.MODIFIED_CONFIRMATION_REQUIRED:
            self._ask_modified_confirmation(plan, names=result.conflict_names)
            return
        if result.status is UseCaseStatus.OK:
            slot = view.snapshot.profile.slots[plan.slot_index]
            key = (
                displayed_key_label(slot.key_position, dict(view.settings.learned_key_labels))
                or "?"
            )
            was_added = result.action is not None and result.action.value == "toggle_on"
            key_name = "added" if was_added else "removed"
            if was_added and view.settings.sound_enabled:
                self.sound_player.play_added()
            message_key = "move_success" if was_added and slot.mode is SlotMode.MOVE else key_name
            self.statusBar().showMessage(
                text(message_key, key=key, name=slot.destination_name or ""), 2200
            )
            if was_added and slot.mode is SlotMode.MOVE:
                status_colour = ensure_contrast(slot.color, theme.current_colours().window)
                self.statusBar().setStyleSheet(f"color: {status_colour};")
                self._slot_feedback_timer.start(2200)
        elif result.status is UseCaseStatus.BUSY:
            self.statusBar().showMessage(text("busy_slot"), 1200)
        else:
            details = ", ".join(result.conflict_names) or result.error_reason or result.status.value
            title_key = (
                "conflict_title" if result.status is UseCaseStatus.CONFLICT else "error_title"
            )
            box = QMessageBox(self)
            box.setIcon(QMessageBox.Icon.Warning)
            box.setWindowTitle(text(title_key))
            box.setText(text(title_key))
            informative = (
                text("conflict_message", names=details)
                if result.status is UseCaseStatus.CONFLICT
                else text("operation_error", details=details.replace("_", " "))
            )
            box.setInformativeText(informative)
            box.setDetailedText(details)
            box.exec()
        self._finish_slot_action()

    def _handle_move_slot_return(
        self, view: SessionView, error: Exception | None, slot_index: int
    ) -> None:
        if error is not None:
            self._show_error(error)
        else:
            self._apply_view(view)
            slot = view.snapshot.profile.slots[slot_index]
            key = (
                displayed_key_label(slot.key_position, dict(view.settings.learned_key_labels))
                or "?"
            )
            self.statusBar().showMessage(
                text("removed", key=key, name=slot.destination_name or ""), 2200
            )
            status_colour = ensure_contrast(slot.color, theme.current_colours().window)
            self.statusBar().setStyleSheet(f"color: {status_colour};")
            self._slot_feedback_timer.start(2200)
        self._finish_slot_action()

    def _handle_undo_result(self, view: SessionView, previous_image_count: int) -> None:
        if view.snapshot.image_count > previous_image_count:
            self.statusBar().showMessage(
                text("undo_success", name=view.snapshot.current_name or ""), 2200
            )

    def _ask_modified_confirmation(self, plan: TogglePlan, *, names: tuple[str, ...] = ()) -> None:
        affected = names or tuple(
            target.classification.actual_name or target.source_name
            for target in plan.targets
            if target.classification.file_class.value == "modified"
        )
        box = QMessageBox(self)
        box.setIcon(QMessageBox.Icon.Warning)
        box.setWindowTitle(text("modified_title"))
        box.setText(text("modified_prompt"))
        box.setDetailedText("\n".join(affected))
        box.setStandardButtons(QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.Cancel)
        box.setDefaultButton(QMessageBox.StandardButton.Cancel)
        if box.exec() == QMessageBox.StandardButton.Yes:
            self._run_execute(plan, confirmed_modified=True)
        else:
            self._finish_slot_action()

    def _ask_destination_name(self, slot_index: int) -> str | None:
        dialog = QDialog(self)
        dialog.setWindowTitle(text("name_dialog_title"))
        layout = QVBoxLayout(dialog)
        layout.addWidget(QLabel(text("name_prompt")))
        editor = QLineEdit(dialog)
        layout.addWidget(editor)
        validation = QLabel(dialog)
        validation.setObjectName("validationMessage")
        layout.addWidget(validation)
        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel,
            parent=dialog,
        )
        layout.addWidget(buttons)
        accept_button = buttons.button(QDialogButtonBox.StandardButton.Ok)
        if accept_button is None:
            raise RuntimeError("name dialog did not create its confirmation button")
        accept_button.setEnabled(False)

        def validate(value: str) -> None:
            issue = validate_folder_name(value)
            snapshot = self.view.snapshot if self.view is not None else None
            duplicate = snapshot is not None and any(
                index != slot_index
                and slot.destination_name is not None
                and comparison_key(slot.destination_name) == comparison_key(value)
                for index, slot in enumerate(snapshot.profile.slots)
            )
            message = (
                text(_NAME_ERROR_TEXT[issue])
                if issue is not None
                else text("name_duplicate")
                if duplicate
                else ""
            )
            validation.setText(message)
            accept_button.setEnabled(issue is None and not duplicate)

        editor.textChanged.connect(validate)
        buttons.accepted.connect(dialog.accept)
        buttons.rejected.connect(dialog.reject)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            return editor.text()
        return None

    def _finish_slot_action(self) -> None:
        self._slot_operation_pending = False
        if self.view is not None:
            self._render_slots(self.view)

    def _ask_folder_delete_confirmation(self, parent: QWidget, check: FolderDeletionCheck) -> bool:
        box = QMessageBox(parent)
        box.setTextFormat(Qt.TextFormat.PlainText)
        box.setWindowTitle(text("delete_folder_title"))
        if check.case is FolderDeletionCase.DELETABLE:
            box.setIcon(QMessageBox.Icon.Question)
            box.setText(
                text(
                    "delete_folder_confirm_deletable",
                    name=check.folder_name,
                    count=len(check.managed_names),
                )
            )
            yes_key = "delete_folder_yes_delete"
        elif check.case is FolderDeletionCase.MISSING:
            box.setIcon(QMessageBox.Icon.Question)
            box.setText(text("delete_folder_confirm_missing", name=check.folder_name))
            yes_key = "delete_folder_yes_detach"
        elif check.case is FolderDeletionCase.FAULTY:
            box.setIcon(QMessageBox.Icon.Warning)
            box.setText(text("delete_folder_confirm_faulty", name=check.folder_name))
            yes_key = "delete_folder_yes_detach"
        else:
            box.setIcon(QMessageBox.Icon.Warning)
            box.setText(text("delete_folder_title"))
            shown_names = ", ".join(check.foreign_names[:10])
            if len(check.foreign_names) > 10:
                shown_names = text(
                    "delete_folder_names_more",
                    names=shown_names,
                    count=len(check.foreign_names) - 10,
                )
            box.setInformativeText(
                text(
                    "delete_folder_confirm_foreign",
                    name=check.folder_name,
                    count=len(check.foreign_names),
                    names=shown_names,
                )
            )
            yes_key = "delete_folder_yes_detach"
        box.setStandardButtons(QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.Cancel)
        yes_button = box.button(QMessageBox.StandardButton.Yes)
        cancel_button = box.button(QMessageBox.StandardButton.Cancel)
        if yes_button is not None:
            yes_button.setText(text(yes_key))
        if cancel_button is not None:
            cancel_button.setText(text("cancel"))
        box.setDefaultButton(QMessageBox.StandardButton.Cancel)
        box.setEscapeButton(QMessageBox.StandardButton.Cancel)
        return box.exec() == QMessageBox.StandardButton.Yes

    def _show_folder_management_error(self, dialog: SettingsDialog, error: Exception) -> None:
        if not isinstance(error, FolderManagementError):
            self._show_error(error)
            return
        reason_text = {
            FolderManagementReason.NAME_OCCUPIED: "rename_name_occupied",
            FolderManagementReason.INVALID_NAME: "rename_invalid_name",
            FolderManagementReason.OLD_FOLDER_FAULTY: "rename_old_faulty",
            FolderManagementReason.RENAME_FAILED: "rename_failed",
            FolderManagementReason.ROLLBACK_FAILED: "rename_rollback_failed",
            FolderManagementReason.RECOVERY_FAILED: "rename_recovery_failed",
            FolderManagementReason.UNAVAILABLE: "folder_management_unavailable",
        }.get(error.reason, "rename_failed")
        dialog.set_busy(False)
        dialog.set_message(text(reason_text, old=error.old_name or "", new=error.new_name or ""))

    def _show_error(self, error: Exception) -> None:
        box = QMessageBox(self)
        box.setIcon(QMessageBox.Icon.Critical)
        box.setWindowTitle(text("error_title"))
        box.setText(text("error_title"))
        reason = getattr(error, "reason", None)
        path = getattr(error, "path", None)
        if isinstance(error, ImageDecodeError):
            summary = text(_DECODE_TEXT.get(error.reason, "decode_generic"))
        elif isinstance(path, Path):
            reason_text = str(reason or error).replace("_", " ")
            summary = f"{reason_text}: {path.name}"
        else:
            summary = str(error).replace("_", " ")
        box.setInformativeText(summary)
        box.setDetailedText(str(error))
        box.exec()

    def _queue_navigation(self, direction: NavigationDirection) -> None:
        self._last_direction = direction
        if self._navigation_in_flight:
            self._queued_navigation.append(direction)
            return
        self._navigation_in_flight = True
        self._run_file(
            lambda: self.runtime.service.navigate(direction),
            self._navigation_finished,
        )

    def _navigation_finished(self, _view: SessionView, _error: Exception | None) -> None:
        self._navigation_in_flight = False
        if not self._queued_navigation or self._closing:
            return
        directions = tuple(self._queued_navigation)
        self._queued_navigation.clear()
        self._navigation_in_flight = True
        self._run_file(
            lambda: self.runtime.service.navigate_batch(directions),
            self._navigation_finished,
        )

    @override
    def eventFilter(self, watched: QObject, event: QEvent) -> bool:
        if (
            isinstance(watched, QWidget)
            and (watched is self or self.isAncestorOf(watched))
            and isinstance(event, QKeyEvent)
            and event.type() == QEvent.Type.KeyPress
            and event.key() in (Qt.Key.Key_Right, Qt.Key.Key_Left)
            and not event.modifiers()
            and self.view is not None
            and main_window_key_filter_enabled()
        ):
            direction = (
                NavigationDirection.NEXT
                if event.key() == Qt.Key.Key_Right
                else NavigationDirection.PREVIOUS
            )
            self._queue_navigation(direction)
            event.accept()
            return True
        return super().eventFilter(watched, event)

    @override
    def keyPressEvent(self, event: QKeyEvent) -> None:
        if not main_window_key_filter_enabled():
            super().keyPressEvent(event)
            return
        if event.key() == Qt.Key.Key_Z and event.modifiers() == Qt.KeyboardModifier.ControlModifier:
            if self.view is not None:
                previous_image_count = self.view.snapshot.image_count
                self._run_file(
                    self.runtime.service.undo_last_move,
                    lambda view, _: self._handle_undo_result(view, previous_image_count),
                )
            event.accept()
            return
        if (
            event.key() == Qt.Key.Key_Escape
            and not event.modifiers()
            and not event.isAutoRepeat()
            and self.view is not None
            and self.view.snapshot.view_slot is not None
        ):
            self._leave_slot_view()
            event.accept()
            return
        if is_slot_view_shortcut(event.modifiers(), event.isAutoRepeat()):
            shortcut_data = keyboard_event_data(event)
            if self.view is not None and shortcut_data.position is not None:
                for index, slot in enumerate(self.view.snapshot.profile.slots):
                    if slot.key_position == shortcut_data.position:
                        if self._slot_operation_pending:
                            self.statusBar().showMessage(text("busy_slot"), 1200)
                        else:
                            self._slot_tile_clicked(index)
                        event.accept()
                        return
        if (
            event.key() in (Qt.Key.Key_Right, Qt.Key.Key_Left)
            and not event.modifiers()
            and self.view is not None
        ):
            direction = (
                NavigationDirection.NEXT
                if event.key() == Qt.Key.Key_Right
                else NavigationDirection.PREVIOUS
            )
            self._queue_navigation(direction)
            event.accept()
            return
        if is_image_list_toggle_key(event):
            self._toggle_image_list()
            event.accept()
            return
        if event.key() == Qt.Key.Key_F1 and not event.modifiers():
            self._show_help()
            event.accept()
            return
        if event.key() == Qt.Key.Key_F5 and not event.modifiers() and self.view is not None:
            self._run_file(self.runtime.service.refresh)
            event.accept()
            return
        if is_zoom_reset_event(event):
            self.image_view.reset_zoom()
            event.accept()
            return
        event_data = keyboard_event_data(event)
        zoom_factor = zoom_factor_from_event(event)
        if (
            zoom_factor is not None
            and event_data.position is not None
            and not event_data.auto_repeat
            and self.view is not None
        ):
            for index, slot in enumerate(self.view.snapshot.profile.slots):
                if slot.key_position == event_data.position:
                    current_name = self.view.snapshot.current_name
                    if current_name is not None:
                        self._slot_pressed(index, current_name)
                    event.accept()
                    return
        if event_data.position is not None and event_data.triggers_slot:
            if self.runtime.settings_writable and self.view is not None:
                labels = dict(self.view.settings.learned_key_labels)
                updated_labels = update_learned_key_labels(
                    labels, event_data.position, event_data.text, modifier_active=False
                )
                if dict(updated_labels) != labels:
                    self._run_file(
                        lambda: self.runtime.service.learn_key(
                            event_data.position or "",
                            event_data.text,
                            modifier_active=False,
                        ),
                        lambda view, _error: self._apply_view(view) if view is not None else None,
                    )
            if self.view is not None:
                for index, slot in enumerate(self.view.snapshot.profile.slots):
                    if slot.key_position == event_data.position:
                        current_name = self.view.snapshot.current_name
                        if current_name is not None:
                            self._slot_pressed(index, current_name)
                        break
            event.accept()
            return
        if zoom_factor is not None:
            self.image_view.zoom_by(zoom_factor)
            event.accept()
            return
        super().keyPressEvent(event)

    @override
    def closeEvent(self, event: QCloseEvent) -> None:
        if self._ready_to_close:
            if self._system_scheme_signal_connected:
                QGuiApplication.styleHints().colorSchemeChanged.disconnect(
                    self._on_system_scheme_changed
                )
                self._system_scheme_signal_connected = False
            self.cache.clear()
            self.workers.shutdown()
            event.accept()
            return
        event.ignore()
        if self._shutdown_started:
            return
        self._closing = True
        self._shutdown_started = True
        self.busy_label.setText(text("busy"))
        self.busy_label.show()
        self.workers.file_operations.submit(self.runtime.shutdown, self._shutdown_complete)

    def _shutdown_complete(self, _result: object, error: Exception | None) -> None:
        if error is not None:
            self.runtime.logger.log(LogLevel.ERROR, LogEvent.ERROR, "shutdown failed")
        self._ready_to_close = True
        self.workers.shutdown()
        self.close()


def _qimage_from_decoded(image: DecodedImage) -> QImage:
    pixel_format = QImage.Format.Format_RGBA8888 if image.has_alpha else QImage.Format.Format_RGB888
    channels = 4 if image.has_alpha else 3
    return QImage(
        image.data,
        image.width,
        image.height,
        image.width * channels,
        pixel_format,
    ).copy()


def _decode_message(error: Exception) -> str:
    if isinstance(error, ImageDecodeError):
        return text(_DECODE_TEXT.get(error.reason, "decode_generic"))
    return text("decode_generic")
