"""Qt-free session orchestration and settings/profile use cases."""

import contextlib
import hashlib
import json
from dataclasses import dataclass, replace
from enum import StrEnum
from pathlib import Path
from uuid import uuid4

from vuechoixgarde.app.keys import learn_key_label
from vuechoixgarde.app.recovery import recover_folder_renames, recover_operations
from vuechoixgarde.app.results import (
    FolderDeletionCase,
    FolderDeletionCheck,
    FolderDeletionResult,
    FolderDeletionStatus,
    FolderManagementError,
    FolderManagementReason,
    FolderRename,
    ReconcileItem,
    SessionSnapshot,
    SlotState,
    SlotViewError,
    UseCaseStatus,
)
from vuechoixgarde.app.session import FolderSession
from vuechoixgarde.app.toggle import TogglePlan, ToggleResult, execute_toggle, plan_toggle
from vuechoixgarde.core.comparison import comparison_key
from vuechoixgarde.core.destination import destination_folder_key
from vuechoixgarde.core.folder_names import validate_folder_name
from vuechoixgarde.core.navigation import (
    NavigationDirection,
    change_sort_direction,
    create_navigation,
    refresh_navigation,
)
from vuechoixgarde.core.sidecars import sidecars_for_image
from vuechoixgarde.core.slot_view import plan_move_back
from vuechoixgarde.core.slots import DEFAULT_SLOTS, Slot, SlotMode, validate_slot_profile
from vuechoixgarde.core.toggle import FileClass, ToggleAction
from vuechoixgarde.ports.clock import Clock
from vuechoixgarde.ports.errors import FileSystemError, FileSystemErrorReason
from vuechoixgarde.ports.filesystem import FileSystemPort, SourceFolderScanner
from vuechoixgarde.ports.lock import FolderLockFactory
from vuechoixgarde.ports.log import EventLogger, LogEvent, LogLevel
from vuechoixgarde.ports.models import (
    CopyRecord,
    DestinationStatus,
    EntryKind,
    FileFingerprint,
    FolderRenameRecord,
    FolderRenameState,
    ProfileRecord,
    Settings,
)
from vuechoixgarde.ports.settings import SettingsStore
from vuechoixgarde.ports.state import StateStore


class PartialSettingsSaveError(RuntimeError):
    """Preferences failed after profile slots had already been committed."""


@dataclass(frozen=True)
class ProfileSummary:
    """Profile information with a worker-computed source-folder existence flag."""

    profile: ProfileRecord
    folder_exists: bool


@dataclass(frozen=True)
class SessionView:
    """Immutable lightweight presentation data returned after session operations."""

    snapshot: SessionSnapshot
    slot_states: tuple[SlotState, ...]
    selected_image_count: int
    settings: Settings
    generation: int = 0
    warning: str | None = None
    renamed: tuple[tuple[str, str], ...] = ()
    slot_view_error: SlotViewError | None = None


@dataclass(frozen=True)
class SlotStatusResult:
    """Asynchronous slot-status response tagged to the image and view generation."""

    image_name: str | None
    generation: int
    slot_states: tuple[SlotState, ...]
    selected_image_count: int
    warning: str | None = None
    image_slot_info: tuple[tuple[tuple[str, str], ...], ...] = ()


class _UndoKind(StrEnum):
    MOVE = "move"
    COPY_REMOVED = "copy_removed"
    MOVE_RETURNED = "move_returned"


@dataclass(frozen=True)
class _UndoEntry:
    source_root: Path
    destination_folder: Path
    image_name: str
    move_names: tuple[str, ...]
    copy_names: tuple[str, ...]
    kind: _UndoKind = _UndoKind.MOVE
    fingerprints: tuple[FileFingerprint, ...] = ()
    slot_index: int | None = None
    source_names: tuple[str, ...] = ()


class SessionService:
    """Own a FolderSession; call every method only on the single file-operation worker."""

    def __init__(
        self,
        scanner: SourceFolderScanner,
        filesystem: FileSystemPort,
        state_store: StateStore,
        settings_store: SettingsStore,
        lock_factory: FolderLockFactory,
        settings: Settings,
        register_available: bool,
        settings_writable: bool,
        clock: Clock,
        logger: EventLogger,
    ) -> None:
        self.scanner = scanner
        self.filesystem = filesystem
        self.state_store = state_store
        self.settings_store = settings_store
        self.lock_factory = lock_factory
        self.settings = settings
        self.register_available = register_available
        self.settings_writable = settings_writable
        self.clock = clock
        self.logger = logger
        self.session: FolderSession | None = None
        self._view_generation = 0
        self.warning: str | None = None
        self._undo_stack: list[_UndoEntry] = []

    def open_folder(self, path: Path) -> SessionView:
        """Open and lock a folder, replacing the prior session only after success."""
        if self.session is not None and self.session.source_path == path.resolve():
            return self._view()
        replacement = FolderSession.open(
            path,
            self.scanner,
            self.filesystem,
            self.state_store,
            self.settings_store,
            self.settings,
            self.lock_factory,
            register_available=self.register_available,
            logger=self.logger,
        )
        previous = self.session
        self._undo_stack.clear()
        self.session = replacement
        if previous is not None:
            previous.close()
        self.warning = None
        if self.settings_writable:
            updated = _settings_with(
                self.settings,
                last_folder=str(replacement.source_path),
            )
            try:
                self.settings_store.save(updated)
            except Exception:
                self.warning = "settings_save_failed"
                self._log_warning("last-folder setting could not be saved")
            else:
                self.settings = updated
                self.session.settings = updated
        return self._view()

    def navigate(self, direction: NavigationDirection) -> SessionView:
        self._require_session().navigate(direction)
        return self._view()

    def navigate_batch(self, directions: tuple[NavigationDirection, ...]) -> SessionView:
        """Apply a coalesced set of pending navigation keys before building one view."""
        session = self._require_session()
        for direction in directions:
            session.navigate(direction)
        return self._view()

    def navigate_to(self, index: int) -> SessionView:
        """Select an image by its zero-based position in the current sorted list."""
        self._require_session().navigate_to(index)
        return self._view()

    def enter_slot_view(self, slot_index: int) -> SessionView:
        """Display the supported images assigned to one destination slot."""
        session = self._require_session()
        if not 0 <= slot_index < len(session.profile.slots):
            raise IndexError(slot_index)
        slot = session.profile.slots[slot_index]
        destination_name = slot.destination_name
        if destination_name is None:
            return self._view(slot_view_error=SlotViewError.NO_FOLDER)

        if not session.gate.try_acquire():
            return self._view(slot_view_error=SlotViewError.BUSY)
        try:
            destination_folder = session.source_path / destination_name
            try:
                destination_images = self.filesystem.list_destination_images(
                    session.source_path, destination_folder
                )
            except FileSystemError as error:
                if error.reason is FileSystemErrorReason.DESTINATION_FILE:
                    return self._view(slot_view_error=SlotViewError.FOLDER_MISSING)
                raise

            if slot.mode is SlotMode.MOVE:
                names = destination_images
            else:
                destination_key = comparison_key(str(destination_folder))
                verified_keys = {
                    comparison_key(item.record.destination_name)
                    for item in session.reconciled
                    if item.file_class is FileClass.VERIFIED
                    and comparison_key(item.record.destination_folder) == destination_key
                }
                names = tuple(
                    name for name in destination_images if comparison_key(name) in verified_keys
                )
            if not names:
                return self._view(slot_view_error=SlotViewError.EMPTY)

            session.view_slot = slot_index
            session.view_navigation = create_navigation(
                names,
                current=session.navigation.current,
                descending=session.navigation.descending,
            )
            session.boundary_reached = False
        finally:
            session.gate.release()
        return self._view()

    def leave_slot_view(self) -> SessionView:
        """Return to the unchanged source-folder navigation."""
        session = self._require_session()
        if not session.gate.try_acquire():
            return self._view(slot_view_error=SlotViewError.BUSY)
        try:
            session.view_slot = None
            session.view_navigation = None
            session.boundary_reached = False
        finally:
            session.gate.release()
        return self._view()

    def remove_from_move_slot(self, image_name: str) -> SessionView:
        """Return the current image and its unshared sidecars to the source folder."""
        session = self._require_session()
        slot_index = session.view_slot
        if slot_index is None or session.profile.slots[slot_index].mode is not SlotMode.MOVE:
            raise RuntimeError("a Move slot view is not active")
        if session.active_navigation.current != image_name:
            raise ValueError("image is not current in the active Move slot")
        slot = session.profile.slots[slot_index]
        if slot.destination_name is None:
            raise RuntimeError("active Move slot has no destination folder")
        if not session.gate.try_acquire():
            raise RuntimeError("another file operation is in progress")
        try:
            destination = session.source_path / slot.destination_name
            destination_names = self.filesystem.list_destination_names(
                session.source_path, destination
            )
            source_scan = self.scanner.scan_source_folder(session.source_path)
            source_names = (*source_scan.images, *source_scan.sidecar_candidates)
            plan = plan_move_back(image_name, destination_names, source_names)
            names = (*plan.move_names, *plan.copy_names)
            fingerprints = tuple(
                self.filesystem.fingerprint_file(session.source_path, destination / name)
                for name in names
            )
            self.filesystem.undo_move_file_group(
                session.source_path,
                destination,
                plan.move_names,
                plan.copy_names,
                fingerprints,
            )
            self._undo_stack.append(
                _UndoEntry(
                    session.source_path,
                    destination,
                    image_name,
                    plan.move_names,
                    plan.copy_names,
                    _UndoKind.MOVE_RETURNED,
                    fingerprints,
                )
            )
            with contextlib.suppress(Exception):
                self.logger.log(
                    LogLevel.INFO,
                    LogEvent.COPY,
                    "Move slot contents returned to source",
                    operation_kind="MOVE_RETURNED",
                    count=len(names),
                )
            session.refresh()
            if self.register_available and not session.recovery_pending:
                session.reconcile(automatic=True, acquire_gate=False)
            self._refresh_active_move_view(session)
        finally:
            session.gate.release()
        return self._view()

    def refresh(self) -> SessionView:
        session = self._require_session()
        session.refresh()
        if self.register_available and not session.recovery_pending:
            session.reconcile(automatic=True)
        self._refresh_active_slot_view(session)
        return self._view()

    def set_sort_direction(self, descending: bool) -> SessionView:
        self._require_session().set_sort_direction(descending=descending)
        self.settings = self._require_session().settings
        return self._view()

    def reconcile(self) -> SessionView:
        session = self._require_session()
        if not session.reconcile(automatic=False):
            raise RuntimeError("another file operation is in progress")
        return self._view()

    def plan_slot(self, image_name: str, slot_index: int) -> TogglePlan:
        session = self._require_session()
        return plan_toggle(
            session.profile,
            session.source_path,
            image_name,
            slot_index,
            self.scanner,
            self.filesystem,
            self.state_store,
            register_available=self.register_available,
        )

    def name_slot_and_plan(self, image_name: str, slot_index: int, name: str) -> TogglePlan:
        session = self._require_session()
        session.set_destination_name(slot_index, name)
        return self.plan_slot(image_name, slot_index)

    def execute_plan(
        self, plan: TogglePlan, *, confirmed_modified: bool
    ) -> tuple[ToggleResult, SessionView]:
        session = self._require_session()
        if session.view_slot is not None and plan.slot_index != session.view_slot:
            return (
                ToggleResult(
                    status=UseCaseStatus.CONFLICT,
                    action=plan.action,
                    error_reason="slot_view_other_slot",
                ),
                self._view(),
            )
        result = execute_toggle(
            plan,
            session.profile,
            self.scanner,
            self.filesystem,
            self.state_store,
            self.clock,
            session.gate,
            confirmed_modified=confirmed_modified,
            register_available=self.register_available,
            logger=self.logger,
        )
        if result.status is UseCaseStatus.MODIFIED_CONFIRMATION_REQUIRED:
            session.reconcile(automatic=False)
        elif result.status is UseCaseStatus.OK and result.action is ToggleAction.TOGGLE_ON:
            slot = session.profile.slots[plan.slot_index]
            if slot.mode is SlotMode.MOVE:
                self._remember_move_for_undo(session, plan, result)
                return result, self.refresh()
            self._mark_new_copies_verified(session, plan, result)
        elif (
            result.status is UseCaseStatus.OK
            and result.action is ToggleAction.TOGGLE_OFF
            and 0 <= plan.slot_index < len(session.profile.slots)
            and session.profile.slots[plan.slot_index].mode is SlotMode.COPY
        ):
            if not confirmed_modified:
                self._remember_copy_removal_for_undo(session, plan, result)
            if self.register_available and not session.recovery_pending:
                session.reconcile(automatic=True)
            if session.view_slot == plan.slot_index:
                self._refresh_active_copy_view(session)
            return result, self._view()
        return result, self._view()

    def undo_last_move(self) -> SessionView:
        """Undo the newest reversible operation in this folder session."""
        session = self._require_session()
        if not self._undo_stack:
            return self._view()
        entry = self._undo_stack[-1]
        if entry.source_root != session.source_path:
            self._undo_stack.clear()
            return self._view()
        if entry.kind is _UndoKind.COPY_REMOVED:
            return self._undo_copy_removal(session, entry)
        if not session.gate.try_acquire():
            raise RuntimeError("another file operation is in progress")
        try:
            names = (*entry.move_names, *entry.copy_names)
            if entry.kind is _UndoKind.MOVE_RETURNED:
                if len(entry.fingerprints) != len(names):
                    raise FileSystemError(FileSystemErrorReason.INVALID_NAME)
                for name, expected in zip(names, entry.fingerprints, strict=True):
                    current = self.filesystem.fingerprint_file(
                        entry.source_root, entry.source_root / name
                    )
                    if (current.size, current.sha256) != (expected.size, expected.sha256):
                        raise FileSystemError(
                            FileSystemErrorReason.FILE_CHANGED,
                            path=entry.source_root / name,
                        )
                self.filesystem.move_file_group(
                    entry.source_root,
                    entry.destination_folder,
                    entry.move_names,
                    entry.copy_names,
                )
            else:
                fingerprints = tuple(
                    self.filesystem.fingerprint_file(
                        entry.source_root, entry.destination_folder / name
                    )
                    for name in names
                )
                self.filesystem.undo_move_file_group(
                    entry.source_root,
                    entry.destination_folder,
                    entry.move_names,
                    entry.copy_names,
                    fingerprints,
                )
            self._undo_stack.pop()
            session.refresh()
            if self.register_available and not session.recovery_pending:
                session.reconcile(automatic=True, acquire_gate=False)
            self._refresh_active_slot_view(session)
            if entry.image_name in session.active_navigation.images:
                session.navigate_to(session.active_navigation.images.index(entry.image_name))
        finally:
            session.gate.release()
        return self._view()

    def _undo_copy_removal(self, session: FolderSession, entry: _UndoEntry) -> SessionView:
        if len(entry.source_names) != len(entry.fingerprints):
            raise FileSystemError(FileSystemErrorReason.INVALID_NAME)
        for name, expected in zip(entry.source_names, entry.fingerprints, strict=True):
            current = self.filesystem.fingerprint_file(entry.source_root, entry.source_root / name)
            if (current.size, current.sha256) != (expected.size, expected.sha256):
                raise FileSystemError(
                    FileSystemErrorReason.FILE_CHANGED,
                    path=entry.source_root / name,
                )
        slot_index = entry.slot_index
        if slot_index is None or not 0 <= slot_index < len(session.profile.slots):
            raise FileSystemError(FileSystemErrorReason.NAME_CONFLICT)
        slot = session.profile.slots[slot_index]
        if (
            slot.mode is not SlotMode.COPY
            or slot.destination_name is None
            or session.source_path / slot.destination_name != entry.destination_folder
        ):
            raise FileSystemError(FileSystemErrorReason.NAME_CONFLICT)
        plan = self.plan_slot(entry.image_name, slot_index)
        if plan.status is not UseCaseStatus.OK or plan.action is not ToggleAction.TOGGLE_ON:
            raise FileSystemError(
                FileSystemErrorReason.NAME_CONFLICT,
                path=entry.destination_folder / entry.image_name,
            )
        result, _view = self.execute_plan(plan, confirmed_modified=False)
        if result.status is UseCaseStatus.BUSY:
            raise RuntimeError("another file operation is in progress")
        if result.status is not UseCaseStatus.OK or result.action is not ToggleAction.TOGGLE_ON:
            reason = (
                FileSystemErrorReason.NAME_CONFLICT
                if result.status is UseCaseStatus.CONFLICT
                else FileSystemErrorReason.FILE_CHANGED
            )
            raise FileSystemError(reason, path=entry.destination_folder / entry.image_name)
        self._undo_stack.pop()
        session.refresh()
        if self.register_available and not session.recovery_pending:
            session.reconcile(automatic=True)
        self._refresh_active_slot_view(session)
        if entry.image_name in session.active_navigation.images:
            session.navigate_to(session.active_navigation.images.index(entry.image_name))
        return self._view()

    def _remember_copy_removal_for_undo(
        self, session: FolderSession, plan: TogglePlan, result: ToggleResult
    ) -> None:
        if plan.destination_name is None or not result.changed_files:
            return
        changed_keys = {comparison_key(name) for name in result.changed_files}
        targets = {comparison_key(target.source_name): target for target in plan.targets}
        source_names = tuple(
            target.source_name
            for target in plan.targets
            if comparison_key(target.source_name) in changed_keys
        )
        if len(source_names) != len(changed_keys):
            return
        fingerprints: list[FileFingerprint] = []
        for name in source_names:
            target = targets[comparison_key(name)]
            record = target.classification.record
            if target.classification.file_class is not FileClass.VERIFIED or record is None:
                return
            try:
                fingerprint = self.filesystem.fingerprint_file(
                    session.source_path, session.source_path / name
                )
            except Exception:
                return
            if (fingerprint.size, fingerprint.sha256) != (record.size, record.sha256):
                return
            fingerprints.append(fingerprint)
        destination_folder = plan.destination_folder or session.source_path / plan.destination_name
        self._undo_stack.append(
            _UndoEntry(
                session.source_path,
                destination_folder,
                plan.image_name,
                (),
                (),
                _UndoKind.COPY_REMOVED,
                tuple(fingerprints),
                plan.slot_index,
                source_names,
            )
        )

    def _remember_move_for_undo(
        self, session: FolderSession, plan: TogglePlan, result: ToggleResult
    ) -> None:
        if plan.destination_name is None:
            return
        shared_sidecar_names = {
            comparison_key(sidecar_name)
            for other_image in plan.source_images
            if comparison_key(other_image) != comparison_key(plan.image_name)
            for sidecar_name in sidecars_for_image(other_image, plan.source_sidecars)
        }
        copy_names = tuple(
            name for name in result.changed_files if comparison_key(name) in shared_sidecar_names
        )
        move_names = tuple(
            name
            for name in result.changed_files
            if comparison_key(name) not in shared_sidecar_names
        )
        self._undo_stack.append(
            _UndoEntry(
                session.source_path,
                plan.destination_folder or session.source_path / plan.destination_name,
                plan.image_name,
                move_names,
                copy_names,
            )
        )

    def _refresh_active_move_view(self, session: FolderSession) -> None:
        """Refresh the active Move slot after a return or its undo."""
        slot_index = session.view_slot
        if slot_index is None:
            return
        slot = session.profile.slots[slot_index]
        if slot.mode is not SlotMode.MOVE:
            return
        names: tuple[str, ...] = ()
        if slot.destination_name is not None:
            names = self.filesystem.list_destination_images(
                session.source_path, session.source_path / slot.destination_name
            )
        session.active_navigation = refresh_navigation(session.active_navigation, names)
        session.boundary_reached = False

    def _refresh_active_slot_view(self, session: FolderSession) -> None:
        slot_index = session.view_slot
        if slot_index is None:
            return
        if session.profile.slots[slot_index].mode is SlotMode.MOVE:
            self._refresh_active_move_view(session)
        else:
            self._refresh_active_copy_view(session)

    def _refresh_active_copy_view(self, session: FolderSession) -> None:
        """Refresh the current Copy slot after a successful removal."""
        slot_index = session.view_slot
        if slot_index is None:
            return
        slot = session.profile.slots[slot_index]
        destination_name = slot.destination_name
        names: tuple[str, ...] = ()
        if destination_name is not None:
            destination_folder = session.source_path / destination_name
            try:
                destination_images = self.filesystem.list_destination_images(
                    session.source_path, destination_folder
                )
            except FileSystemError as error:
                if error.reason is not FileSystemErrorReason.DESTINATION_FILE:
                    raise
                destination_images = ()
            destination_key = comparison_key(str(destination_folder))
            verified_keys = {
                comparison_key(item.record.destination_name)
                for item in session.reconciled
                if item.file_class is FileClass.VERIFIED
                and comparison_key(item.record.destination_folder) == destination_key
            }
            names = tuple(
                name for name in destination_images if comparison_key(name) in verified_keys
            )
        if session.view_navigation is None:
            raise RuntimeError("active Copy slot has no navigation state")
        session.view_navigation = refresh_navigation(session.view_navigation, names)
        session.boundary_reached = False

    def _mark_new_copies_verified(
        self, session: FolderSession, plan: TogglePlan, result: ToggleResult
    ) -> None:
        if plan.destination_name is None:
            return
        destination_folder = plan.destination_folder or session.source_path / plan.destination_name
        try:
            records = self.state_store.copy_records(session.profile.id, str(destination_folder))
        except Exception:
            self._log_warning("new managed copies could not be verified for the image list")
            return
        changed_names = set(result.changed_files)
        added = tuple(
            ReconcileItem(record, FileClass.VERIFIED)
            for record in records
            if record.destination_name in changed_names
        )
        if not added:
            return
        added_keys = {
            (item.record.destination_folder, item.record.destination_name) for item in added
        }
        session.reconciled = (
            tuple(
                item
                for item in session.reconciled
                if (item.record.destination_folder, item.record.destination_name) not in added_keys
            )
            + added
        )

    def learn_key(self, position: str, value: str, *, modifier_active: bool) -> SessionView | None:
        """Persist a newly learned key label and say whether visible slot labels changed."""
        if not self.settings_writable:
            return None
        previous = self.settings.learned_key_labels
        updated = learn_key_label(
            self.settings,
            self.settings_store,
            position,
            value,
            modifier_active=modifier_active,
        )
        changed = updated.learned_key_labels != previous
        self.settings = updated
        if self.session is not None:
            self.session.settings = self.settings
        return self._view() if changed and self.session is not None else None

    def current_view(self) -> SessionView | None:
        """Return a cheap view of the current folder, if one is open."""
        return self._view() if self.session is not None else None

    def slot_status(self, image_name: str | None, generation: int) -> SlotStatusResult:
        """Compute potentially expensive slot status and selection count on the file worker."""
        session = self._require_session()
        if generation != self._view_generation or session.active_navigation.current != image_name:
            return SlotStatusResult(image_name, generation, (), 0)
        warning: str | None = None
        try:
            states = session.slot_states(image_name)
            if session.slot_status_warning:
                warning = "slot_status_failed"
        except Exception:
            states = tuple(SlotState.FAULTY for _ in session.profile.slots)
            warning = "slot_status_failed"
            self._log_warning("slot state lookup failed")
        if session.view_slot is not None:
            active_states = list(states)
            active_states[session.view_slot] = SlotState.SELECTED
            states = tuple(active_states)
        active_images = session.active_navigation.images
        selected = len(active_images) if session.view_slot is not None else 0
        image_slot_info = tuple(() for _ in active_images)
        if self.register_available:
            try:
                records = self.state_store.copy_records(session.profile.id)
                image_slot_info = self.image_slot_info(records)
                selected_names = {
                    record.source_name
                    for record in records
                    if record.source_name in session.scan.images
                }
                if session.view_slot is None:
                    selected = len(selected_names)
                configured = {
                    comparison_key(slot.destination_name)
                    for slot in session.profile.slots
                    if slot.destination_name is not None
                }
                renamed = any(
                    Path(record.destination_folder).parent == session.source_path
                    and Path(record.destination_folder).name in session.scan.directories
                    and comparison_key(Path(record.destination_folder).name) not in configured
                    for record in records
                )
                if renamed and warning is None:
                    warning = "destination_unassigned"
            except Exception:
                warning = "selection_count_failed"
                self._log_warning("selected-image count could not be loaded")
        return SlotStatusResult(image_name, generation, states, selected, warning, image_slot_info)

    def image_slot_info(
        self, records: tuple[CopyRecord, ...] | None = None
    ) -> tuple[tuple[tuple[str, str], ...], ...]:
        """Map one profile-wide copy-register read to verified slots for sorted images."""
        session = self._require_session()
        image_names = session.active_navigation.images
        if not self.register_available:
            return tuple(() for _ in image_names)
        if records is None:
            records = self.state_store.copy_records(session.profile.id)
        verified_records = {
            item.record for item in session.reconciled if item.file_class is FileClass.VERIFIED
        }
        image_name_by_key = {comparison_key(name): name for name in image_names}
        slots_by_image: dict[str, list[tuple[str, str]]] = {name: [] for name in image_names}
        for slot in session.profile.slots:
            if slot.mode is not SlotMode.COPY:
                continue
            destination_name = slot.destination_name
            if destination_name is None:
                continue
            destination_key = comparison_key(str(session.source_path / destination_name))
            for record in records:
                image_name = image_name_by_key.get(comparison_key(record.source_name))
                if (
                    record in verified_records
                    and image_name is not None
                    and comparison_key(record.destination_folder) == destination_key
                ):
                    slots_by_image[image_name].append((slot.color, destination_name))
        return tuple(tuple(slots_by_image[name]) for name in image_names)

    def save_settings_and_profile_slots(
        self,
        *,
        reopen_last_folder: bool,
        sort_direction: str,
        language: str,
        sound_enabled: bool,
        theme: str,
        global_slot_template: tuple[Slot, ...],
        profile_slots: tuple[Slot, ...] | None,
        learned_key_labels: tuple[tuple[str, str], ...],
        renames: tuple[FolderRename, ...] = (),
    ) -> SessionView | None:
        """Validate and save profile folder renames before global preferences."""
        if validate_slot_profile(global_slot_template):
            raise ValueError("global slot template is invalid")
        if profile_slots is not None and validate_slot_profile(profile_slots):
            raise ValueError("profile slots are invalid")
        if profile_slots is not None:
            session = self._require_session()
            self._ensure_idle()
            self._ensure_slot_mode_changes_unblocked(session.profile.slots, profile_slots)

        if renames:
            if profile_slots is None:
                raise ValueError("folder renames require saved profile slots")
            view, renamed = self._save_profile_slots_with_renames(profile_slots, renames)
            try:
                self.save_preferences(
                    reopen_last_folder=reopen_last_folder,
                    sort_direction=sort_direction,
                    language=language,
                    sound_enabled=sound_enabled,
                    theme=theme,
                    global_slot_template=global_slot_template,
                    learned_key_labels=learned_key_labels,
                )
            except Exception as error:
                raise PartialSettingsSaveError(
                    "Profile slots and folder renames were saved, but global settings were not."
                ) from error
            return replace(view, settings=self.settings, renamed=renamed)

        self.save_preferences(
            reopen_last_folder=reopen_last_folder,
            sort_direction=sort_direction,
            language=language,
            sound_enabled=sound_enabled,
            theme=theme,
            global_slot_template=global_slot_template,
            learned_key_labels=learned_key_labels,
        )
        if profile_slots is None:
            return self.current_view()
        try:
            return self.save_profile_slots(profile_slots)
        except Exception as error:
            raise PartialSettingsSaveError(
                "Global settings were saved, but profile slots were not saved. "
                "The settings dialog remains open."
            ) from error

    def _save_profile_slots_with_renames(
        self, slots: tuple[Slot, ...], renames: tuple[FolderRename, ...]
    ) -> tuple[SessionView, tuple[tuple[str, str], ...]]:
        session = self._require_session()
        self._ensure_idle()
        if (
            not self.register_available
            or not session.register_available
            or session.recovery_pending
        ):
            raise FolderManagementError(FolderManagementReason.UNAVAILABLE)
        try:
            if any(
                operation.profile_id == session.profile.id
                for operation in self.state_store.unfinished_operations()
            ):
                raise FolderManagementError(FolderManagementReason.UNAVAILABLE)
        except FolderManagementError:
            raise
        except Exception as error:
            raise FolderManagementError(FolderManagementReason.UNAVAILABLE) from error

        requested = tuple(rename for rename in renames if rename.old_name != rename.new_name)
        if not requested:
            session.profile = self.state_store.replace_profile_slots(session.profile.id, slots)
            return self._view(), ()
        targets = [comparison_key(rename.new_name) for rename in requested]
        if len(set(targets)) != len(targets):
            raise FolderManagementError(FolderManagementReason.NAME_OCCUPIED)
        if len({comparison_key(rename.old_name) for rename in requested}) != len(requested):
            raise FolderManagementError(FolderManagementReason.NAME_OCCUPIED)
        for rename in requested:
            if validate_folder_name(rename.old_name) is not None:
                raise FolderManagementError(
                    FolderManagementReason.INVALID_NAME,
                    old_name=rename.old_name,
                    new_name=rename.new_name,
                )
            if validate_folder_name(rename.new_name) is not None:
                raise FolderManagementError(
                    FolderManagementReason.INVALID_NAME,
                    old_name=rename.old_name,
                    new_name=rename.new_name,
                )

        source_root = session.source_path
        old_exact_names: list[str | None] = []
        for rename in requested:
            try:
                resolution = self.filesystem.resolve_destination_folder(
                    source_root, rename.old_name
                )
            except Exception as error:
                raise FolderManagementError(
                    FolderManagementReason.OLD_FOLDER_FAULTY,
                    old_name=rename.old_name,
                    new_name=rename.new_name,
                ) from error
            if resolution.status is DestinationStatus.FAULTY:
                raise FolderManagementError(
                    FolderManagementReason.OLD_FOLDER_FAULTY,
                    old_name=rename.old_name,
                    new_name=rename.new_name,
                )
            old_exact_names.append(
                resolution.exact_name if resolution.status is DestinationStatus.FOUND else None
            )

        try:
            existing_names = self.filesystem.list_destination_names(source_root, source_root)
        except Exception as error:
            raise FolderManagementError(FolderManagementReason.RENAME_FAILED) from error
        for rename, exact_old in zip(requested, old_exact_names, strict=True):
            if any(
                comparison_key(entry) == comparison_key(rename.new_name) and entry != exact_old
                for entry in existing_names
            ):
                raise FolderManagementError(
                    FolderManagementReason.NAME_OCCUPIED,
                    old_name=rename.old_name,
                    new_name=rename.new_name,
                    names=(rename.new_name,),
                )

        journal: list[FolderRenameRecord] = []
        intermediate_names: list[str | None] = []
        reserved = {comparison_key(name) for name in existing_names}
        for rename, exact_old in zip(requested, old_exact_names, strict=True):
            intermediate = None
            if exact_old is not None and comparison_key(exact_old) == comparison_key(
                rename.new_name
            ):
                while True:
                    candidate = f".vcg-rename-{uuid4().hex}"
                    if comparison_key(candidate) not in reserved:
                        intermediate = candidate
                        reserved.add(comparison_key(candidate))
                        break
            old_key_name = exact_old if exact_old is not None else rename.old_name
            journal.append(
                FolderRenameRecord(
                    uuid4().hex,
                    session.profile.id,
                    destination_folder_key(source_root, old_key_name),
                    destination_folder_key(source_root, rename.new_name),
                    destination_folder_key(source_root, intermediate)
                    if intermediate is not None
                    else None,
                    FolderRenameState.STARTED,
                    "",
                    "",
                    slots,
                )
            )
            intermediate_names.append(intermediate)

        rename_ids = tuple(record.id for record in journal)
        try:
            self.state_store.start_folder_renames(session.profile.id, tuple(journal))
        except Exception as error:
            self._log_folder_rename(
                LogLevel.ERROR,
                LogEvent.FOLDER_RENAME_FAILED,
                "folder rename journal could not be started",
                code="rename_failed",
            )
            raise FolderManagementError(FolderManagementReason.RENAME_FAILED) from error

        completed: list[tuple[str, str, str | None]] = []
        active: tuple[str, str, str | None] | None = None
        try:
            for rename, exact_old, intermediate in zip(
                requested, old_exact_names, intermediate_names, strict=True
            ):
                if exact_old is None:
                    continue
                active = (exact_old, rename.new_name, intermediate)
                self.filesystem.rename_destination_folder(
                    source_root, exact_old, rename.new_name, intermediate
                )
                completed.append(active)
                active = None
        except Exception as error:
            rollback_ok = self._rollback_folder_renames(source_root, completed, active)
            if rollback_ok:
                try:
                    self.state_store.mark_folder_renames_rolled_back(rename_ids)
                except Exception:
                    rollback_ok = False
            if not rollback_ok:
                session.recovery_pending = True
                self._log_folder_rename(
                    LogLevel.ERROR,
                    LogEvent.FOLDER_RENAME_FAILED,
                    "folder rename rollback failed",
                    code="rename_rollback_failed",
                    old_name=active[0] if active else None,
                    new_name=active[1] if active else None,
                )
                raise FolderManagementError(
                    FolderManagementReason.ROLLBACK_FAILED,
                    old_name=active[0] if active else None,
                    new_name=active[1] if active else None,
                ) from error
            self._log_folder_rename(
                LogLevel.ERROR,
                LogEvent.FOLDER_RENAME_FAILED,
                "folder rename failed and was rolled back",
                code="rename_failed",
                old_name=active[0] if active else None,
                new_name=active[1] if active else None,
            )
            raise _folder_management_error(
                error, (active[0], active[1]) if active is not None else None
            ) from error

        folder_updates = tuple(
            (
                destination_folder_key(source_root, old_name),
                destination_folder_key(source_root, new_name),
            )
            for old_name, new_name, _ in completed
        )
        removed_folders = tuple(
            destination_folder_key(source_root, rename.old_name)
            for rename, exact_old in zip(requested, old_exact_names, strict=True)
            if exact_old is None
        )
        try:
            self.state_store.complete_folder_renames(
                session.profile.id, rename_ids, folder_updates, removed_folders, slots
            )
        except Exception as error:
            if self._rollback_folder_renames(source_root, completed, None):
                try:
                    self.state_store.mark_folder_renames_rolled_back(rename_ids)
                except Exception:
                    session.recovery_pending = True
                    raise FolderManagementError(FolderManagementReason.ROLLBACK_FAILED) from error
            else:
                session.recovery_pending = True
                raise FolderManagementError(FolderManagementReason.ROLLBACK_FAILED) from error
            self._log_folder_rename(
                LogLevel.ERROR,
                LogEvent.FOLDER_RENAME_FAILED,
                "folder rename register update failed and was rolled back",
                code="rename_failed",
            )
            raise FolderManagementError(FolderManagementReason.RENAME_FAILED) from error

        session.profile = replace(session.profile, slots=slots)
        session.reconciled = ()
        self.warning = None
        renamed = tuple((item.old_name, item.new_name) for item in requested)
        for old_name, new_name in renamed:
            self._log_folder_rename(
                LogLevel.INFO,
                LogEvent.FOLDER_RENAMED,
                "destination folder renamed",
                code="folder_renamed",
                old_name=old_name,
                new_name=new_name,
            )
        return self._view(), renamed

    def inspect_destination_folder(self, slot_index: int) -> FolderDeletionCheck:
        """Classify one configured destination and produce a confirmation fingerprint."""
        session = self._require_session()
        self._ensure_idle()
        self._ensure_folder_management_available(session)
        return self._inspect_destination_folder(session, slot_index)

    def delete_destination_folder(
        self, slot_index: int, confirmed: FolderDeletionCheck
    ) -> FolderDeletionResult:
        """Recheck a user-confirmed folder state, then delete only verified copies or detach."""
        session = self._require_session()
        self._ensure_idle()
        self._ensure_folder_management_available(session)
        current = self._inspect_destination_folder(session, slot_index)
        if (
            confirmed.slot_index != slot_index
            or confirmed.case is not current.case
            or confirmed.fingerprint != current.fingerprint
        ):
            return FolderDeletionResult(FolderDeletionStatus.CHECK_CHANGED, current)

        folder_key = destination_folder_key(session.source_path, current.folder_name)
        if current.case is FolderDeletionCase.DELETABLE:
            records = {
                record.destination_name: record
                for record in self.state_store.copy_records(session.profile.id, folder_key)
            }
            deleted: list[str] = []
            try:
                for name in current.managed_names:
                    record = records.get(name)
                    if record is None:
                        return FolderDeletionResult(
                            FolderDeletionStatus.CHECK_CHANGED,
                            self._inspect_destination_folder(session, slot_index),
                        )
                    self.filesystem.delete_verified_file(
                        session.source_path,
                        session.source_path / current.folder_name,
                        name,
                        record.size,
                        record.sha256,
                    )
                    deleted.append(name)
                self.filesystem.remove_empty_destination_folder(
                    session.source_path, current.folder_name
                )
            except Exception as error:
                if deleted:
                    self.state_store.remove_copy_records(
                        session.profile.id, folder_key, tuple(deleted)
                    )
                self._log_folder_delete(
                    LogLevel.WARNING,
                    LogEvent.FOLDER_DELETE_FAILED,
                    current.folder_name,
                    deleted_count=len(deleted),
                    error_reason=_folder_delete_error_reason(error),
                )
                return FolderDeletionResult(
                    FolderDeletionStatus.PARTIAL,
                    current,
                    len(deleted),
                    _folder_delete_error_reason(error),
                )
            updated_slots = _clear_destination_slot(session.profile.slots, slot_index)
            self.state_store.remove_destination_folder_records(
                session.profile.id, folder_key, updated_slots
            )
            self._update_session_profile(session)
            self._log_folder_delete(
                LogLevel.INFO,
                LogEvent.FOLDER_DELETED,
                current.folder_name,
                deleted_count=len(deleted),
            )
            return FolderDeletionResult(FolderDeletionStatus.DELETED, current, len(deleted))

        updated_slots = _clear_destination_slot(session.profile.slots, slot_index)
        self.state_store.remove_destination_folder_records(
            session.profile.id, folder_key, updated_slots
        )
        self._update_session_profile(session)
        if current.case is FolderDeletionCase.MISSING:
            return FolderDeletionResult(FolderDeletionStatus.REMOVED_INFO, current)
        self._log_folder_delete(
            LogLevel.WARNING,
            LogEvent.FOLDER_DETACHED,
            current.folder_name,
            foreign_count=len(current.foreign_names),
        )
        return FolderDeletionResult(FolderDeletionStatus.DETACHED, current)

    def _inspect_destination_folder(
        self, session: FolderSession, slot_index: int
    ) -> FolderDeletionCheck:
        if not 0 <= slot_index < len(session.profile.slots):
            raise IndexError(slot_index)
        folder_name = session.profile.slots[slot_index].destination_name
        if folder_name is None:
            raise ValueError("slot has no saved destination name")
        resolution = self.filesystem.resolve_destination_folder(session.source_path, folder_name)
        if resolution.status is DestinationStatus.NOT_FOUND:
            case = FolderDeletionCase.MISSING
            evidence: list[dict[str, object]] = []
            managed: tuple[str, ...] = ()
            foreign: tuple[str, ...] = ()
        elif resolution.status is DestinationStatus.FAULTY or resolution.exact_name is None:
            case = FolderDeletionCase.FAULTY
            evidence = [{"reason": resolution.reason.value if resolution.reason else "faulty"}]
            managed = ()
            foreign = ()
        else:
            exact_name = resolution.exact_name
            destination = session.source_path / exact_name
            records = {
                record.destination_name: record
                for record in self.state_store.copy_records(
                    session.profile.id,
                    destination_folder_key(session.source_path, exact_name),
                )
            }
            verified: list[str] = []
            unknown: list[str] = []
            evidence = []
            entries = self.filesystem.list_destination_entries(session.source_path, destination)
            for entry in sorted(entries, key=lambda item: item.name):
                item: dict[str, object] = {"name": entry.name, "kind": entry.kind.value}
                record = records.get(entry.name)
                if entry.kind is EntryKind.FILE:
                    try:
                        fingerprint = self.filesystem.fingerprint_file(
                            session.source_path, destination / entry.name
                        )
                        item["size"] = fingerprint.size
                        item["sha256"] = fingerprint.sha256
                        if (
                            record is not None
                            and fingerprint.size == record.size
                            and fingerprint.sha256 == record.sha256
                        ):
                            verified.append(entry.name)
                        else:
                            unknown.append(entry.name)
                    except Exception as error:
                        item["fingerprint_error"] = type(error).__name__
                        unknown.append(entry.name)
                else:
                    item["size"] = None
                    item["sha256"] = None
                    unknown.append(entry.name)
                evidence.append(item)
            managed = tuple(sorted(verified))
            foreign = tuple(sorted(unknown))
            case = FolderDeletionCase.FOREIGN_ENTRIES if foreign else FolderDeletionCase.DELETABLE
            folder_name = exact_name

        fingerprint = hashlib.sha256(
            json.dumps(
                [case.value, folder_name, evidence],
                ensure_ascii=False,
                sort_keys=True,
                separators=(",", ":"),
            ).encode("utf-8")
        ).hexdigest()
        return FolderDeletionCheck(case, slot_index, folder_name, managed, foreign, fingerprint)

    def _ensure_folder_management_available(self, session: FolderSession) -> None:
        if (
            not self.register_available
            or not session.register_available
            or session.recovery_pending
        ):
            raise FolderManagementError(FolderManagementReason.UNAVAILABLE)
        try:
            pending_operations = any(
                operation.profile_id == session.profile.id
                for operation in self.state_store.unfinished_operations()
            )
            pending_renames = any(
                record.profile_id == session.profile.id
                for record in self.state_store.unfinished_folder_renames()
            )
        except Exception as error:
            raise FolderManagementError(FolderManagementReason.UNAVAILABLE) from error
        if pending_operations or pending_renames:
            raise FolderManagementError(FolderManagementReason.UNAVAILABLE)

    def _update_session_profile(self, session: FolderSession) -> None:
        profile = self.state_store.get_profile_by_identity(session.folder_identity)
        if profile is not None:
            session.profile = profile
        session.reconciled = ()
        self.warning = None

    def _log_folder_delete(
        self,
        level: LogLevel,
        event: LogEvent,
        folder_name: str,
        **fields: object,
    ) -> None:
        try:
            self.logger.log(
                level, event, "destination folder delete flow", folder_name=folder_name, **fields
            )
        except Exception:
            return

    def _rollback_folder_renames(
        self,
        source_root: Path,
        completed: list[tuple[str, str, str | None]],
        active: tuple[str, str, str | None] | None,
    ) -> bool:
        rollback_ok = True
        for old_name, new_name, _ in reversed(completed):
            try:
                self.filesystem.rename_destination_folder(source_root, new_name, old_name)
            except Exception:
                rollback_ok = False
        if active is not None:
            try:
                names = self.filesystem.list_destination_names(source_root, source_root)
                if active[0] in names:
                    if active[1] in names or (active[2] is not None and active[2] in names):
                        rollback_ok = False
                else:
                    current_name = (
                        active[1]
                        if active[1] in names
                        else active[2]
                        if active[2] is not None and active[2] in names
                        else None
                    )
                    if current_name is None:
                        rollback_ok = False
                    else:
                        self.filesystem.rename_destination_folder(
                            source_root, current_name, active[0]
                        )
            except Exception:
                rollback_ok = False
        return rollback_ok

    def _log_folder_rename(
        self,
        level: LogLevel,
        event: LogEvent,
        message: str,
        **fields: object,
    ) -> None:
        try:
            self.logger.log(level, event, message, **fields)
        except Exception:
            return

    def save_preferences(
        self,
        *,
        reopen_last_folder: bool,
        sort_direction: str,
        global_slot_template: tuple[Slot, ...] | None = None,
        learned_key_labels: tuple[tuple[str, str], ...] | None = None,
        language: str | None = None,
        sound_enabled: bool | None = None,
        theme: str | None = None,
    ) -> Settings:
        """Persist preferences before updating the active in-memory settings/session."""
        if not self.settings_writable:
            raise RuntimeError("settings are read-only because damaged data was declined")
        if sort_direction not in {"asc", "desc"}:
            raise ValueError("sort direction must be asc or desc")
        updated = _settings_with(
            self.settings,
            reopen_last_folder=reopen_last_folder,
            sort_direction=sort_direction,
            language=language,
            sound_enabled=sound_enabled,
            theme=theme,
            global_slot_template=(
                global_slot_template
                if global_slot_template is not None
                else self.settings.global_slot_template
            ),
            learned_key_labels=learned_key_labels,
        )
        self.settings_store.save(updated)
        self.settings = updated
        if self.session is not None:
            session = self.session
            if session.navigation.descending != (sort_direction == "desc"):
                session.navigation = change_sort_direction(
                    session.navigation, descending=sort_direction == "desc"
                )
                session.boundary_reached = False
            session.settings = updated
        return updated

    def _ensure_slot_mode_changes_unblocked(
        self, current_slots: tuple[Slot, ...], requested_slots: tuple[Slot, ...]
    ) -> None:
        session = self._require_session()
        for current, requested in zip(current_slots, requested_slots, strict=False):
            if current.mode is requested.mode:
                continue
            for destination_name in dict.fromkeys(
                (current.destination_name, requested.destination_name)
            ):
                if destination_name is None:
                    continue
                destination_folder = str(session.source_path / destination_name)
                if self.state_store.has_managed_copies(session.profile.id, destination_folder):
                    raise FolderManagementError(
                        FolderManagementReason.MODE_CHANGE_BLOCKED,
                        destination_name=destination_name,
                    )

    def save_profile_slots(self, slots: tuple[Slot, ...]) -> SessionView:
        """Save profile slots atomically, then replace the live profile."""
        session = self._require_session()
        self._ensure_idle()
        self._ensure_slot_mode_changes_unblocked(session.profile.slots, slots)
        session.profile = self.state_store.replace_profile_slots(session.profile.id, slots)
        self.warning = None
        return self._view()

    def reset_profile_to_template(self) -> SessionView:
        """Copy the current global template into the active profile."""
        return self.save_profile_slots(self.settings.global_slot_template)

    def save_profile_as_template(self) -> Settings:
        """Save a copy of the active profile slots as the independent global template."""
        session = self._require_session()
        return self.save_preferences(
            reopen_last_folder=self.settings.reopen_last_folder,
            sort_direction=self.settings.sort_direction,
            global_slot_template=session.profile.slots,
        )

    def reset_global_template(self) -> Settings:
        """Restore the independent global slot template to its defaults."""
        return self.save_preferences(
            reopen_last_folder=self.settings.reopen_last_folder,
            sort_direction=self.settings.sort_direction,
            global_slot_template=DEFAULT_SLOTS,
        )

    def profile_catalog(self) -> tuple[ProfileSummary, ...]:
        """Load every profile and its source-folder existence on the file worker."""
        return tuple(
            ProfileSummary(profile, Path(profile.folder_identity).is_dir())
            for profile in self.state_store.list_profiles()
        )

    def reassign_orphan(self, profile_id: str) -> SessionView:
        """Explicitly move an orphan profile identity/register to the current source folder."""
        session = self._require_session()
        self._ensure_idle()
        existing = self.state_store.get_profile_by_identity(session.folder_identity)
        replace_profile_id = None
        if existing is not None:
            if session.profile.id != existing.id:
                raise ValueError("the current folder already has a destination profile")
            replace_profile_id = existing.id
        profile = self.state_store.reassign_profile(
            profile_id,
            session.folder_identity,
            str(session.source_path),
            replace_profile_id=replace_profile_id,
        )
        session.profile = profile
        rename_recovery = recover_folder_renames(
            self.state_store,
            self.filesystem,
            profile.id,
            session.source_path,
            logger=self.logger,
        )
        operation_recovery = recover_operations(
            self.state_store,
            self.filesystem,
            profile.id,
            session.source_path,
            logger=self.logger,
        )
        session.recovery_pending = bool(
            rename_recovery.errors
            or rename_recovery.pending
            or operation_recovery.errors
            or operation_recovery.pending
        )
        recovered_profile = self.state_store.get_profile_by_identity(session.folder_identity)
        if recovered_profile is not None:
            session.profile = recovered_profile
        if not session.recovery_pending:
            session.reconcile(automatic=True)
        self.warning = None
        return self._view()

    def delete_profile(self, profile_id: str) -> tuple[ProfileSummary, ...]:
        """Delete profile metadata, register and journal only; never touch image files."""
        self._ensure_idle()
        if self.session is not None and self.session.profile.id == profile_id:
            raise ValueError("close the active folder before deleting its profile")
        self.state_store.delete_profile(profile_id)
        return self.profile_catalog()

    def close(self) -> None:
        self._undo_stack.clear()
        session, self.session = self.session, None
        if session is not None:
            session.close()

    def _ensure_idle(self) -> None:
        if self.session is not None and self.session.gate.busy:
            raise RuntimeError("settings cannot be saved during a file operation")

    def _require_session(self) -> FolderSession:
        if self.session is None:
            raise RuntimeError("no source folder is open")
        return self.session

    def _view(self, *, slot_view_error: SlotViewError | None = None) -> SessionView:
        session = self._require_session()
        self._view_generation += 1
        snapshot = session.snapshot()
        count = len(session.profile.slots)
        states = tuple(SlotState.CHECKING for _ in range(count))
        warning, self.warning = self.warning, None
        return SessionView(
            snapshot,
            states,
            0,
            self.settings,
            self._view_generation,
            warning,
            slot_view_error=slot_view_error,
        )

    def _log_warning(self, message: str) -> None:
        try:
            self.logger.log(LogLevel.WARNING, LogEvent.ERROR, message)
        except Exception:
            return


def _clear_destination_slot(slots: tuple[Slot, ...], slot_index: int) -> tuple[Slot, ...]:
    return tuple(
        replace(slot, destination_name=None) if index == slot_index else slot
        for index, slot in enumerate(slots)
    )


def _folder_delete_error_reason(error: Exception) -> str:
    if isinstance(error, FileSystemError):
        return error.reason.value
    return "io_error"


def _folder_management_error(
    error: Exception,
    names: tuple[str, str] | None,
) -> FolderManagementError:
    old_name, new_name = names if names is not None else (None, None)
    reason = FolderManagementReason.RENAME_FAILED
    if isinstance(error, FileSystemError):
        if error.reason is FileSystemErrorReason.NAME_CONFLICT:
            reason = FolderManagementReason.NAME_OCCUPIED
        elif error.reason is FileSystemErrorReason.INVALID_NAME:
            reason = FolderManagementReason.INVALID_NAME
        elif error.reason in {
            FileSystemErrorReason.DESTINATION_FILE,
            FileSystemErrorReason.DESTINATION_LINK,
            FileSystemErrorReason.DESTINATION_OUTSIDE,
            FileSystemErrorReason.PATH_OUTSIDE_ROOT,
        }:
            reason = FolderManagementReason.OLD_FOLDER_FAULTY
    return FolderManagementError(reason, old_name=old_name, new_name=new_name)


def _settings_with(
    settings: Settings,
    *,
    reopen_last_folder: bool | None = None,
    sort_direction: str | None = None,
    last_folder: str | None = None,
    global_slot_template: tuple[Slot, ...] | None = None,
    learned_key_labels: tuple[tuple[str, str], ...] | None = None,
    language: str | None = None,
    sound_enabled: bool | None = None,
    theme: str | None = None,
) -> Settings:
    if language is not None and language not in {"de", "en", "fr"}:
        raise ValueError("language must be de, en, or fr")
    return Settings(
        settings.schema_version,
        language if language is not None else settings.language,
        sound_enabled if sound_enabled is not None else settings.sound_enabled,
        theme if theme is not None else settings.theme,
        sort_direction if sort_direction is not None else settings.sort_direction,
        reopen_last_folder if reopen_last_folder is not None else settings.reopen_last_folder,
        last_folder if last_folder is not None else settings.last_folder,
        global_slot_template if global_slot_template is not None else settings.global_slot_template,
        learned_key_labels if learned_key_labels is not None else settings.learned_key_labels,
    )
