from pathlib import Path
from typing import Any

import pytest

from vuechoixgarde.app.results import SlotState, SlotViewError, UseCaseStatus
from vuechoixgarde.app.session import FolderSession
from vuechoixgarde.bootstrap import create_runtime
from vuechoixgarde.core.navigation import NavigationDirection, create_navigation
from vuechoixgarde.core.slots import Slot, SlotMode
from vuechoixgarde.core.toggle import ToggleAction
from vuechoixgarde.fsops.filesystem import LocalFileSystem
from vuechoixgarde.fsops.lock import LocalFolderLockFactory
from vuechoixgarde.ports.errors import FileSystemError, FileSystemErrorReason
from vuechoixgarde.store.settings import JsonSettingsStore
from vuechoixgarde.store.state import SQLiteStateStore


def _open_session(root: Path, app_data: Path, fixed_clock: Any) -> FolderSession:
    filesystem = LocalFileSystem()
    state = SQLiteStateStore(app_data, fixed_clock)
    state.load()
    settings_store = JsonSettingsStore(app_data, fixed_clock)
    settings = settings_store.defaults()
    state.create_profile_from_template(
        filesystem.folder_identity(root),
        str(root),
        (
            Slot("KeyW", "CopyA", "#ff0000", SlotMode.COPY),
            Slot("KeyA", "CopyB", "#00ff00", SlotMode.COPY),
            Slot("KeyD", "MoveA", "#0000ff", SlotMode.MOVE),
        ),
    )
    return FolderSession.open(
        root,
        filesystem,
        filesystem,
        state,
        settings_store,
        settings,
        LocalFolderLockFactory(app_data),
    )


def test_main_view_snapshot_uses_source_navigation(
    tmp_path: Path, fixed_clock: Any, source_guard: Any
) -> None:
    root = source_guard.root
    for name in ("IMG_1.jpg", "IMG_2.jpg", "IMG_10.jpg"):
        (root / name).write_bytes(name.encode())
    source_guard.seal()
    session = _open_session(root, tmp_path / "app-data", fixed_clock)

    snapshot = session.snapshot()

    assert session.active_navigation is session.navigation
    assert snapshot.view_slot is None
    assert snapshot.active_images == session.navigation.images
    assert snapshot.image_count == 3
    assert snapshot.image_root == str(root)
    assert snapshot.current_path == root / "IMG_1.jpg"
    session.close()


def test_slot_navigation_is_independent_and_sort_and_refresh_preserve_it(
    tmp_path: Path, fixed_clock: Any, source_guard: Any
) -> None:
    root = source_guard.root
    for name in ("IMG_1.jpg", "IMG_2.jpg"):
        (root / name).write_bytes(name.encode())
    source_guard.seal()
    session = _open_session(root, tmp_path / "app-data", fixed_clock)
    main_navigation = session.navigation
    session.view_slot = 2
    session.view_navigation = create_navigation(
        ("IMG_2.jpg", "IMG_10.jpg"), current=main_navigation.current
    )

    assert session.active_navigation is session.view_navigation
    session.navigate(NavigationDirection.NEXT)
    assert session.navigation is main_navigation
    assert session.snapshot().current_name == "IMG_10.jpg"

    session.navigate_to(0)
    session.set_sort_direction(descending=True)
    assert session.navigation.images == ("IMG_2.jpg", "IMG_1.jpg")
    assert session.navigation.current == "IMG_1.jpg"
    assert session.view_navigation is not None
    assert session.view_navigation.images == ("IMG_10.jpg", "IMG_2.jpg")
    assert session.view_navigation.current == "IMG_2.jpg"

    (root / "IMG_3.jpg").write_bytes(b"new source image")
    source_guard.seal()
    snapshot = session.refresh()

    assert session.navigation.images == ("IMG_3.jpg", "IMG_2.jpg", "IMG_1.jpg")
    assert snapshot.view_slot == 2
    assert snapshot.active_images == ("IMG_10.jpg", "IMG_2.jpg")
    assert snapshot.image_root == str(root / "MoveA")
    assert snapshot.current_name == "IMG_2.jpg"
    assert snapshot.image_count == 2
    assert snapshot.current_path == root / "MoveA" / "IMG_2.jpg"
    session.close()


def _service_slots() -> tuple[Slot, ...]:
    return (
        Slot("KeyW", "CopyA", "#ff0000", SlotMode.COPY),
        Slot("KeyA", "CopyB", "#00ff00", SlotMode.COPY),
        Slot("KeyD", "MoveA", "#0000ff", SlotMode.MOVE),
    )


def _open_service(root: Path, app_data: Path, slots: tuple[Slot, ...]):
    runtime = create_runtime(app_data)
    runtime.service.save_preferences(
        reopen_last_folder=False,
        sort_direction="asc",
        global_slot_template=slots,
        theme="system",
    )
    runtime.service.open_folder(root)
    return runtime


def test_service_copy_views_only_verified_names_and_switches_back(
    tmp_path: Path, source_guard: Any
) -> None:
    root = source_guard.root
    for name in ("IMG_1.jpg", "IMG_2.jpg"):
        (root / name).write_bytes(name.encode())
    for folder_name in ("CopyA", "CopyB", "MoveA"):
        (root / folder_name).mkdir()
    (root / "CopyA" / "foreign.jpg").write_bytes(b"foreign image")
    source_guard.seal(allowed_destinations={"CopyA", "CopyB", "MoveA"})
    runtime = _open_service(root, tmp_path / "app-data", _service_slots())

    try:
        for image_name, slot_index in (("IMG_1.jpg", 0), ("IMG_2.jpg", 1)):
            plan = runtime.service.plan_slot(image_name, slot_index)
            result, _view = runtime.service.execute_plan(plan, confirmed_modified=False)
            assert result.status is UseCaseStatus.OK

        first = runtime.service.enter_slot_view(0)
        assert first.slot_view_error is None
        assert first.snapshot.view_slot == 0
        assert first.snapshot.active_images == ("IMG_1.jpg",)
        assert first.snapshot.current_name == "IMG_1.jpg"
        assert first.snapshot.current_path == root / "CopyA" / "IMG_1.jpg"

        second = runtime.service.enter_slot_view(1)
        assert second.slot_view_error is None
        assert second.snapshot.view_slot == 1
        assert second.snapshot.active_images == ("IMG_2.jpg",)

        main = runtime.service.leave_slot_view()
        assert main.slot_view_error is None
        assert main.snapshot.view_slot is None
        assert main.snapshot.active_images == ("IMG_1.jpg", "IMG_2.jpg")
        assert main.snapshot.current_name == "IMG_1.jpg"
    finally:
        runtime.service.close()


def test_service_move_view_reads_destination_without_register_after_restart(
    tmp_path: Path, source_guard: Any
) -> None:
    root = source_guard.root
    (root / "IMG_1.jpg").write_bytes(b"source image")
    move_folder = root / "MoveA"
    move_folder.mkdir()
    for name in ("IMG_2.jpg", "IMG_10.jpg"):
        (move_folder / name).write_bytes(name.encode())
    source_guard.seal(allowed_destinations={"MoveA"})
    app_data = tmp_path / "app-data"
    runtime = _open_service(root, app_data, _service_slots())

    try:
        runtime.service.set_sort_direction(descending=True)
        view = runtime.service.enter_slot_view(2)
        assert view.slot_view_error is None
        assert view.snapshot.active_images == ("IMG_10.jpg", "IMG_2.jpg")
        assert view.snapshot.current_name == "IMG_10.jpg"
        assert view.snapshot.current_path == root / "MoveA" / "IMG_10.jpg"
    finally:
        runtime.service.close()

    restarted = _open_service(root, app_data, _service_slots())
    try:
        assert restarted.service.session is not None
        assert restarted.service.session.snapshot().view_slot is None
        view = restarted.service.enter_slot_view(2)
        assert view.slot_view_error is None
        assert view.snapshot.active_images == ("IMG_2.jpg", "IMG_10.jpg")
    finally:
        restarted.service.close()


def test_service_reports_empty_and_missing_destination_views(
    tmp_path: Path, source_guard: Any
) -> None:
    root = source_guard.root
    (root / "IMG_1.jpg").write_bytes(b"source image")
    (root / "CopyA").mkdir()
    source_guard.seal(allowed_destinations={"CopyA"})
    runtime = _open_service(root, tmp_path / "app-data", _service_slots())

    try:
        empty = runtime.service.enter_slot_view(0)
        assert empty.slot_view_error is SlotViewError.EMPTY
        assert empty.snapshot.view_slot is None

        missing = runtime.service.enter_slot_view(2)
        assert missing.slot_view_error is SlotViewError.FOLDER_MISSING
        assert missing.snapshot.view_slot is None
    finally:
        runtime.service.close()


def test_service_reports_slot_without_destination(tmp_path: Path, source_guard: Any) -> None:
    root = source_guard.root
    (root / "IMG_1.jpg").write_bytes(b"source image")
    source_guard.seal()
    runtime = _open_service(
        root,
        tmp_path / "app-data",
        (Slot("KeyW", None, "#ff0000", SlotMode.COPY),),
    )

    try:
        view = runtime.service.enter_slot_view(0)

        assert view.slot_view_error is SlotViewError.NO_FOLDER
        assert view.snapshot.view_slot is None
    finally:
        runtime.service.close()


def test_service_view_entry_and_exit_respect_operation_gate(
    tmp_path: Path, source_guard: Any
) -> None:
    root = source_guard.root
    (root / "IMG_1.jpg").write_bytes(b"source image")
    move_folder = root / "MoveA"
    move_folder.mkdir()
    (move_folder / "IMG_2.jpg").write_bytes(b"moved image")
    source_guard.seal(allowed_destinations={"MoveA"})
    runtime = _open_service(root, tmp_path / "app-data", _service_slots())

    try:
        session = runtime.service.session
        assert session is not None
        assert session.gate.try_acquire()
        try:
            busy_enter = runtime.service.enter_slot_view(2)
        finally:
            session.gate.release()
        assert busy_enter.slot_view_error is SlotViewError.BUSY
        assert busy_enter.snapshot.view_slot is None

        assert runtime.service.enter_slot_view(2).slot_view_error is None
        assert session.gate.try_acquire()
        try:
            busy_leave = runtime.service.leave_slot_view()
        finally:
            session.gate.release()
        assert busy_leave.slot_view_error is SlotViewError.BUSY
        assert busy_leave.snapshot.view_slot == 2
    finally:
        runtime.service.close()


def test_slot_status_uses_active_list_for_count_stars_and_active_state(
    tmp_path: Path, source_guard: Any
) -> None:
    root = source_guard.root
    for index in range(1, 8):
        name = f"IMG_{index}.jpg"
        (root / name).write_bytes(name.encode())
    for folder_name in ("CopyA", "CopyB", "MoveA"):
        (root / folder_name).mkdir()
    move_folder = root / "MoveA"
    for name in ("IMG_1.jpg", "IMG_2.jpg", "IMG_3.jpg"):
        (move_folder / name).write_bytes(name.encode())
    source_guard.seal(allowed_destinations={"CopyA", "CopyB", "MoveA"})
    runtime = _open_service(root, tmp_path / "app-data", _service_slots())

    try:
        for slot_index in (0, 1):
            plan = runtime.service.plan_slot("IMG_1.jpg", slot_index)
            result, _view = runtime.service.execute_plan(plan, confirmed_modified=False)
            assert result.status is UseCaseStatus.OK

        entered = runtime.service.enter_slot_view(2)
        assert entered.slot_view_error is None
        current = runtime.service.navigate(NavigationDirection.NEXT)
        status = runtime.service.slot_status(current.snapshot.current_name, current.generation)

        assert status.selected_image_count == 3
        assert len(status.image_slot_info) == 3
        assert status.image_slot_info[0] == (
            ("#ff0000", "CopyA"),
            ("#00ff00", "CopyB"),
        )
        assert status.slot_states == (
            SlotState.READY,
            SlotState.READY,
            SlotState.SELECTED,
        )
    finally:
        runtime.service.close()


def _open_copy_view(tmp_path: Path, source_guard: Any, image_names: tuple[str, ...]):
    root = source_guard.root
    source_bytes = {}
    for name in image_names:
        source_bytes[name] = name.encode()
        (root / name).write_bytes(source_bytes[name])
    for folder_name in ("CopyA", "CopyB", "MoveA"):
        (root / folder_name).mkdir()
    source_guard.seal(allowed_destinations={"CopyA", "CopyB", "MoveA"})
    runtime = _open_service(root, tmp_path / "app-data", _service_slots())
    for name in image_names:
        plan = runtime.service.plan_slot(name, 0)
        result, _view = runtime.service.execute_plan(plan, confirmed_modified=False)
        assert result.status is UseCaseStatus.OK
    entered = runtime.service.enter_slot_view(0)
    assert entered.slot_view_error is None
    return runtime, source_bytes


def test_copy_view_removal_refreshes_to_next_image_and_preserves_source(
    tmp_path: Path, source_guard: Any
) -> None:
    runtime, source_bytes = _open_copy_view(
        tmp_path, source_guard, ("IMG_1.jpg", "IMG_2.jpg", "IMG_3.jpg")
    )
    try:
        runtime.service.navigate_to(1)
        plan = runtime.service.plan_slot("IMG_2.jpg", 0)
        result, view = runtime.service.execute_plan(plan, confirmed_modified=False)

        assert result.status is UseCaseStatus.OK
        assert result.action is ToggleAction.TOGGLE_OFF
        assert view.snapshot.active_images == ("IMG_1.jpg", "IMG_3.jpg")
        assert view.snapshot.current_name == "IMG_3.jpg"
        actual_source_bytes = {
            name: (source_guard.root / name).read_bytes() for name in source_bytes
        }
        assert actual_source_bytes == source_bytes
    finally:
        runtime.service.close()


def test_copy_view_removing_last_image_selects_previous(tmp_path: Path, source_guard: Any) -> None:
    runtime, _source_bytes = _open_copy_view(
        tmp_path, source_guard, ("IMG_1.jpg", "IMG_2.jpg", "IMG_3.jpg")
    )
    try:
        runtime.service.navigate_to(2)
        plan = runtime.service.plan_slot("IMG_3.jpg", 0)
        result, view = runtime.service.execute_plan(plan, confirmed_modified=False)

        assert result.status is UseCaseStatus.OK
        assert view.snapshot.active_images == ("IMG_1.jpg", "IMG_2.jpg")
        assert view.snapshot.current_name == "IMG_2.jpg"
    finally:
        runtime.service.close()


def test_copy_view_removing_only_image_leaves_empty_navigation(
    tmp_path: Path, source_guard: Any
) -> None:
    runtime, _source_bytes = _open_copy_view(tmp_path, source_guard, ("IMG_1.jpg",))
    try:
        plan = runtime.service.plan_slot("IMG_1.jpg", 0)
        result, view = runtime.service.execute_plan(plan, confirmed_modified=False)

        assert result.status is UseCaseStatus.OK
        assert view.snapshot.active_images == ()
        assert view.snapshot.current_name is None
        assert view.snapshot.image_count == 0
    finally:
        runtime.service.close()


def test_copy_view_removal_can_be_undone_with_identical_bytes(
    tmp_path: Path, source_guard: Any
) -> None:
    runtime, source_bytes = _open_copy_view(tmp_path, source_guard, ("IMG_1.jpg",))
    destination = source_guard.root / "CopyA" / "IMG_1.jpg"
    try:
        plan = runtime.service.plan_slot("IMG_1.jpg", 0)
        result, _view = runtime.service.execute_plan(plan, confirmed_modified=False)

        assert result.status is UseCaseStatus.OK
        assert result.action is ToggleAction.TOGGLE_OFF
        assert not destination.exists()
        source_guard.seal(allowed_destinations={"CopyA", "CopyB", "MoveA"})

        restored = runtime.service.undo_last_move()

        assert destination.read_bytes() == source_bytes["IMG_1.jpg"]
        assert restored.snapshot.view_slot == 0
        assert restored.snapshot.active_images == ("IMG_1.jpg",)
        assert restored.snapshot.current_name == "IMG_1.jpg"
        assert runtime.service._undo_stack == []
    finally:
        runtime.service.close()


def test_modified_copy_removal_does_not_create_undo_entry(
    tmp_path: Path, source_guard: Any
) -> None:
    runtime, _source_bytes = _open_copy_view(tmp_path, source_guard, ("IMG_1.jpg",))
    destination = source_guard.root / "CopyA" / "IMG_1.jpg"
    destination.write_bytes(b"modified copy")
    source_guard.seal(allowed_destinations={"CopyA", "CopyB", "MoveA"})
    try:
        plan = runtime.service.plan_slot("IMG_1.jpg", 0)
        result, _view = runtime.service.execute_plan(plan, confirmed_modified=True)

        assert result.status is UseCaseStatus.OK
        assert result.action is ToggleAction.TOGGLE_OFF
        assert not destination.exists()
        assert runtime.service._undo_stack == []
    finally:
        runtime.service.close()


def test_refresh_updates_copy_slot_after_external_removal(
    tmp_path: Path, source_guard: Any
) -> None:
    runtime, _source_bytes = _open_copy_view(tmp_path, source_guard, ("IMG_1.jpg",))
    destination = source_guard.root / "CopyA" / "IMG_1.jpg"
    destination.unlink()
    source_guard.seal(allowed_destinations={"CopyA", "CopyB", "MoveA"})
    try:
        view = runtime.service.refresh()

        assert view.snapshot.view_slot == 0
        assert view.snapshot.active_images == ()
        assert view.snapshot.current_name is None
    finally:
        runtime.service.close()


def test_copy_view_modified_copy_requires_confirmation_without_changes(
    tmp_path: Path, source_guard: Any
) -> None:
    runtime, source_bytes = _open_copy_view(tmp_path, source_guard, ("IMG_1.jpg",))
    destination = source_guard.root / "CopyA" / "IMG_1.jpg"
    destination.write_bytes(b"modified destination")
    source_guard.seal(allowed_destinations={"CopyA", "CopyB", "MoveA"})
    try:
        plan = runtime.service.plan_slot("IMG_1.jpg", 0)
        result, view = runtime.service.execute_plan(plan, confirmed_modified=False)

        assert result.status is UseCaseStatus.MODIFIED_CONFIRMATION_REQUIRED
        assert destination.read_bytes() == b"modified destination"
        assert (source_guard.root / "IMG_1.jpg").read_bytes() == source_bytes["IMG_1.jpg"]
        assert view.snapshot.active_images == ("IMG_1.jpg",)
    finally:
        runtime.service.close()


def test_copy_view_rejects_toggle_for_another_slot_without_changes(
    tmp_path: Path, source_guard: Any
) -> None:
    runtime, source_bytes = _open_copy_view(tmp_path, source_guard, ("IMG_1.jpg",))
    try:
        before = tuple(sorted(path.name for path in (source_guard.root / "CopyB").iterdir()))
        plan = runtime.service.plan_slot("IMG_1.jpg", 1)
        result, view = runtime.service.execute_plan(plan, confirmed_modified=False)
        after = tuple(sorted(path.name for path in (source_guard.root / "CopyB").iterdir()))

        assert result.status is UseCaseStatus.CONFLICT
        assert result.error_reason == "slot_view_other_slot"
        assert before == after == ()
        assert (source_guard.root / "IMG_1.jpg").read_bytes() == source_bytes["IMG_1.jpg"]
        assert view.snapshot.view_slot == 0
    finally:
        runtime.service.close()


def _open_move_view(
    tmp_path: Path,
    source_guard: Any,
    source_files: dict[str, bytes],
    destination_files: dict[str, bytes],
) -> Any:
    root = source_guard.root
    for name, data in source_files.items():
        (root / name).write_bytes(data)
    for folder_name in ("CopyA", "CopyB", "MoveA"):
        (root / folder_name).mkdir()
    move_folder = root / "MoveA"
    for name, data in destination_files.items():
        (move_folder / name).write_bytes(data)
    source_guard.seal(allowed_destinations={"CopyA", "CopyB", "MoveA"})
    runtime = _open_service(root, tmp_path / "app-data", _service_slots())
    view = runtime.service.enter_slot_view(2)
    assert view.slot_view_error is None
    return runtime


def test_remove_move_returns_xmp_and_undo_restores_destination(
    tmp_path: Path, source_guard: Any
) -> None:
    runtime = _open_move_view(
        tmp_path,
        source_guard,
        {"SOURCE.jpg": b"source"},
        {"IMG_1.jpg": b"jpeg", "IMG_1.xmp": b"metadata"},
    )
    root = source_guard.root
    destination = root / "MoveA"
    try:
        returned = runtime.service.remove_from_move_slot("IMG_1.jpg")

        assert returned.snapshot.view_slot == 2
        assert returned.snapshot.active_images == ()
        assert (root / "IMG_1.jpg").read_bytes() == b"jpeg"
        assert (root / "IMG_1.xmp").read_bytes() == b"metadata"
        entry = runtime.service._undo_stack[-1]
        assert entry.kind.name == "MOVE_RETURNED"
        assert entry.move_names == ("IMG_1.jpg", "IMG_1.xmp")
        assert entry.copy_names == ()
        source_guard.seal(allowed_destinations={"CopyA", "CopyB", "MoveA"})

        restored = runtime.service.undo_last_move()

        assert (destination / "IMG_1.jpg").read_bytes() == b"jpeg"
        assert (destination / "IMG_1.xmp").read_bytes() == b"metadata"
        assert (root / "IMG_1.jpg").exists() is False
        assert restored.snapshot.active_images == ("IMG_1.jpg",)
        source_guard.seal(allowed_destinations={"CopyA", "CopyB", "MoveA"})
    finally:
        runtime.shutdown()


def test_remove_move_keeps_shared_sidecar_in_destination(tmp_path: Path, source_guard: Any) -> None:
    runtime = _open_move_view(
        tmp_path,
        source_guard,
        {"SOURCE.jpg": b"source"},
        {
            "IMG_1.jpg": b"jpeg",
            "IMG_1.png": b"png",
            "IMG_1.xmp": b"shared metadata",
        },
    )
    root = source_guard.root
    destination = root / "MoveA"
    try:
        view = runtime.service.remove_from_move_slot("IMG_1.jpg")

        assert (root / "IMG_1.jpg").read_bytes() == b"jpeg"
        assert (destination / "IMG_1.png").read_bytes() == b"png"
        assert (destination / "IMG_1.xmp").read_bytes() == b"shared metadata"
        assert view.snapshot.active_images == ("IMG_1.png",)
        source_guard.seal(allowed_destinations={"CopyA", "CopyB", "MoveA"})
    finally:
        runtime.shutdown()


def test_remove_move_copies_identical_source_sidecar_and_undo_restores_it(
    tmp_path: Path, source_guard: Any
) -> None:
    runtime = _open_move_view(
        tmp_path,
        source_guard,
        {"SOURCE.jpg": b"source", "IMG_1.xmp": b"same metadata"},
        {"IMG_1.jpg": b"jpeg", "IMG_1.xmp": b"same metadata"},
    )
    root = source_guard.root
    destination = root / "MoveA"
    try:
        runtime.service.remove_from_move_slot("IMG_1.jpg")

        assert (root / "IMG_1.jpg").read_bytes() == b"jpeg"
        assert (root / "IMG_1.xmp").read_bytes() == b"same metadata"
        assert (destination / "IMG_1.xmp").exists() is False
        source_guard.seal(allowed_destinations={"CopyA", "CopyB", "MoveA"})

        runtime.service.undo_last_move()

        assert (destination / "IMG_1.jpg").read_bytes() == b"jpeg"
        assert (destination / "IMG_1.xmp").read_bytes() == b"same metadata"
        assert (root / "IMG_1.jpg").exists() is False
        assert (root / "IMG_1.xmp").read_bytes() == b"same metadata"
        source_guard.seal(allowed_destinations={"CopyA", "CopyB", "MoveA"})
    finally:
        runtime.shutdown()


def test_remove_move_rejects_conflicting_source_sidecar_without_changes(
    tmp_path: Path, source_guard: Any
) -> None:
    runtime = _open_move_view(
        tmp_path,
        source_guard,
        {"SOURCE.jpg": b"source", "IMG_1.xmp": b"source metadata"},
        {"IMG_1.jpg": b"jpeg", "IMG_1.xmp": b"different metadata"},
    )
    root = source_guard.root
    destination = root / "MoveA"
    try:
        with pytest.raises(FileSystemError) as caught:
            runtime.service.remove_from_move_slot("IMG_1.jpg")

        assert caught.value.reason is FileSystemErrorReason.FILE_CHANGED
        assert not (root / "IMG_1.jpg").exists()
        assert (root / "IMG_1.xmp").read_bytes() == b"source metadata"
        assert (destination / "IMG_1.jpg").read_bytes() == b"jpeg"
        assert (destination / "IMG_1.xmp").read_bytes() == b"different metadata"
        assert runtime.service._undo_stack == []
    finally:
        runtime.shutdown()


def test_remove_move_rejects_original_name_conflict_without_changes(
    tmp_path: Path, source_guard: Any
) -> None:
    runtime = _open_move_view(
        tmp_path,
        source_guard,
        {"IMG_1.jpg": b"source image"},
        {"IMG_1.jpg": b"destination image"},
    )
    root = source_guard.root
    destination = root / "MoveA"
    try:
        with pytest.raises(FileSystemError) as caught:
            runtime.service.remove_from_move_slot("IMG_1.jpg")

        assert caught.value.reason is FileSystemErrorReason.NAME_CONFLICT
        assert (root / "IMG_1.jpg").read_bytes() == b"source image"
        assert (destination / "IMG_1.jpg").read_bytes() == b"destination image"
        assert runtime.service._undo_stack == []
    finally:
        runtime.shutdown()


def test_remove_move_missing_file_leaves_state_and_undo_stack_unchanged(
    tmp_path: Path, source_guard: Any
) -> None:
    runtime = _open_move_view(
        tmp_path,
        source_guard,
        {"SOURCE.jpg": b"source"},
        {"IMG_1.jpg": b"destination image"},
    )
    root = source_guard.root
    destination_image = root / "MoveA" / "IMG_1.jpg"
    destination_image.unlink()
    source_guard.seal(allowed_destinations={"CopyA", "CopyB", "MoveA"})
    try:
        with pytest.raises(FileSystemError):
            runtime.service.remove_from_move_slot("IMG_1.jpg")

        assert destination_image.exists() is False
        assert (root / "SOURCE.jpg").read_bytes() == b"source"
        assert runtime.service._undo_stack == []
    finally:
        runtime.shutdown()


def test_move_return_undo_is_session_only_after_restart(tmp_path: Path, source_guard: Any) -> None:
    app_data = tmp_path / "app-data"
    runtime = _open_move_view(
        tmp_path,
        source_guard,
        {"SOURCE.jpg": b"source"},
        {"IMG_1.jpg": b"destination image"},
    )
    root = source_guard.root
    try:
        runtime.service.remove_from_move_slot("IMG_1.jpg")
        assert (root / "IMG_1.jpg").read_bytes() == b"destination image"
        source_guard.seal(allowed_destinations={"CopyA", "CopyB", "MoveA"})
    finally:
        runtime.shutdown()

    restarted = _open_service(root, app_data, _service_slots())
    try:
        assert restarted.service.session is not None
        assert restarted.service.session.snapshot().view_slot is None
        view = restarted.service.undo_last_move()
        assert view.snapshot.current_name == "IMG_1.jpg"
        assert (root / "IMG_1.jpg").read_bytes() == b"destination image"
        assert (root / "MoveA" / "IMG_1.jpg").exists() is False
        assert restarted.service._undo_stack == []
    finally:
        restarted.shutdown()


def test_move_return_undo_restores_move_stack_order_for_same_image(
    tmp_path: Path, source_guard: Any
) -> None:
    root = source_guard.root
    source_image = root / "IMG_1.jpg"
    source_image.write_bytes(b"image")
    for folder_name in ("CopyA", "CopyB", "MoveA"):
        (root / folder_name).mkdir()
    source_guard.seal(allowed_destinations={"CopyA", "CopyB", "MoveA"})
    runtime = _open_service(root, tmp_path / "app-data", _service_slots())
    destination = root / "MoveA"

    try:
        plan = runtime.service.plan_slot("IMG_1.jpg", 2)
        result, _view = runtime.service.execute_plan(plan, confirmed_modified=False)
        assert result.status is UseCaseStatus.OK
        runtime.service.enter_slot_view(2)
        runtime.service.remove_from_move_slot("IMG_1.jpg")
        source_guard.seal(allowed_destinations={"CopyA", "CopyB", "MoveA"})
        assert runtime.service._undo_stack[-1].kind.name == "MOVE_RETURNED"

        runtime.service.undo_last_move()
        assert not source_image.exists()
        assert (destination / "IMG_1.jpg").read_bytes() == b"image"
        assert runtime.service._undo_stack[-1].kind.name == "MOVE"

        runtime.service.undo_last_move()
        assert source_image.read_bytes() == b"image"
        assert (destination / "IMG_1.jpg").exists() is False
        assert runtime.service._undo_stack == []
        source_guard.seal(allowed_destinations={"CopyA", "CopyB", "MoveA"})
    finally:
        runtime.shutdown()


def test_refresh_updates_move_slot_after_external_addition(
    tmp_path: Path, source_guard: Any
) -> None:
    runtime = _open_move_view(
        tmp_path,
        source_guard,
        {"SOURCE.jpg": b"source"},
        {"IMG_1.jpg": b"first image"},
    )
    destination = source_guard.root / "MoveA"
    (destination / "IMG_2.jpg").write_bytes(b"second image")
    source_guard.seal(allowed_destinations={"CopyA", "CopyB", "MoveA"})
    try:
        view = runtime.service.refresh()

        assert view.snapshot.view_slot == 2
        assert view.snapshot.active_images == ("IMG_1.jpg", "IMG_2.jpg")
    finally:
        runtime.shutdown()


def test_opening_another_folder_leaves_slot_view_and_clears_undo(
    tmp_path: Path, source_guard: Any
) -> None:
    runtime = _open_move_view(
        tmp_path,
        source_guard,
        {"SOURCE.jpg": b"source"},
        {"IMG_1.jpg": b"moved image"},
    )
    second_root = tmp_path / "second-source"
    second_root.mkdir()
    (second_root / "OTHER.jpg").write_bytes(b"other source")
    try:
        runtime.service.remove_from_move_slot("IMG_1.jpg")
        source_guard.seal(allowed_destinations={"CopyA", "CopyB", "MoveA"})
        assert runtime.service._undo_stack

        view = runtime.service.open_folder(second_root)

        assert view.snapshot.view_slot is None
        assert view.snapshot.active_images == ("OTHER.jpg",)
        assert runtime.service._undo_stack == []
    finally:
        runtime.shutdown()


def test_move_undo_from_main_view_selects_restored_image(tmp_path: Path, source_guard: Any) -> None:
    root = source_guard.root
    (root / "IMG_1.jpg").write_bytes(b"source image")
    for folder_name in ("CopyA", "CopyB", "MoveA"):
        (root / folder_name).mkdir()
    source_guard.seal(allowed_destinations={"CopyA", "CopyB", "MoveA"})
    runtime = _open_service(root, tmp_path / "app-data", _service_slots())
    destination = root / "MoveA"
    try:
        plan = runtime.service.plan_slot("IMG_1.jpg", 2)
        result, _view = runtime.service.execute_plan(plan, confirmed_modified=False)
        assert result.status is UseCaseStatus.OK

        restored = runtime.service.undo_last_move()

        assert restored.snapshot.view_slot is None
        assert restored.snapshot.current_name == "IMG_1.jpg"
        assert (root / "IMG_1.jpg").read_bytes() == b"source image"
        assert not (destination / "IMG_1.jpg").exists()
    finally:
        runtime.service.close()


def test_move_return_undo_conflict_preserves_both_files_and_entry(
    tmp_path: Path, source_guard: Any
) -> None:
    runtime = _open_move_view(
        tmp_path,
        source_guard,
        {"SOURCE.jpg": b"source"},
        {"IMG_1.jpg": b"returned image"},
    )
    root = source_guard.root
    destination = root / "MoveA"
    try:
        runtime.service.remove_from_move_slot("IMG_1.jpg")
        source_guard.seal(allowed_destinations={"CopyA", "CopyB", "MoveA"})
        (destination / "IMG_1.jpg").write_bytes(b"conflicting destination")
        source_guard.seal(allowed_destinations={"CopyA", "CopyB", "MoveA"})

        with pytest.raises(FileSystemError) as caught:
            runtime.service.undo_last_move()

        assert caught.value.reason is FileSystemErrorReason.NAME_CONFLICT
        assert (root / "IMG_1.jpg").read_bytes() == b"returned image"
        assert (destination / "IMG_1.jpg").read_bytes() == b"conflicting destination"
        assert len(runtime.service._undo_stack) == 1
    finally:
        runtime.shutdown()
