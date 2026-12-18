"""Plan safe removal of an image and its destination sidecars."""

from collections.abc import Sequence
from dataclasses import dataclass

from vuechoixgarde.core.comparison import comparison_key
from vuechoixgarde.core.formats import is_supported_image
from vuechoixgarde.core.sidecars import sidecars_for_image
from vuechoixgarde.core.sorting import natural_sort_key


@dataclass(frozen=True)
class MoveBackPlan:
    """Classify destination files for returning one image to its source folder."""

    move_names: tuple[str, ...]
    copy_names: tuple[str, ...]
    left_in_place: tuple[str, ...]


def plan_move_back(
    image_name: str,
    destination_names: Sequence[str],
    source_names: Sequence[str],
) -> MoveBackPlan:
    """Classify an image's sidecars without performing filesystem operations."""
    sidecar_names = sidecars_for_image(image_name, destination_names)
    image_key = comparison_key(image_name)
    shared_sidecar_keys = {
        comparison_key(sidecar_name)
        for other_image in destination_names
        if is_supported_image(other_image) and comparison_key(other_image) != image_key
        for sidecar_name in sidecars_for_image(other_image, destination_names)
    }
    source_keys = {comparison_key(name) for name in source_names}

    left_in_place = tuple(
        sorted(
            (name for name in sidecar_names if comparison_key(name) in shared_sidecar_keys),
            key=natural_sort_key,
        )
    )
    copy_names = tuple(
        sorted(
            (
                name
                for name in sidecar_names
                if comparison_key(name) in source_keys
                and comparison_key(name) not in shared_sidecar_keys
            ),
            key=natural_sort_key,
        )
    )
    move_names = tuple(
        sorted(
            (
                name
                for name in sidecar_names
                if comparison_key(name) not in source_keys
                and comparison_key(name) not in shared_sidecar_keys
            ),
            key=natural_sort_key,
        )
    )
    return MoveBackPlan((image_name, *move_names), copy_names, left_in_place)
