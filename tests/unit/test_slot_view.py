from vuechoixgarde.core.slot_view import MoveBackPlan, plan_move_back


def test_plan_move_back_keeps_image_first_without_sidecars() -> None:
    plan = plan_move_back("IMG_1.jpg", ["IMG_1.jpg"], [])

    assert plan == MoveBackPlan(("IMG_1.jpg",), (), ())


def test_plan_move_back_includes_xmp_sidecar() -> None:
    plan = plan_move_back("IMG_1.jpg", ["IMG_1.jpg", "IMG_1.xmp"], [])

    assert plan == MoveBackPlan(("IMG_1.jpg", "IMG_1.xmp"), (), ())


def test_plan_move_back_includes_raw_sidecar() -> None:
    plan = plan_move_back("IMG_1.jpg", ["IMG_1.jpg", "IMG_1.nef"], [])

    assert plan == MoveBackPlan(("IMG_1.jpg", "IMG_1.nef"), (), ())


def test_plan_move_back_keeps_shared_sidecar_for_other_image() -> None:
    plan = plan_move_back(
        "IMG_1.jpg",
        ["IMG_1.jpg", "IMG_1.png", "IMG_1.xmp"],
        [],
    )

    assert plan == MoveBackPlan(("IMG_1.jpg",), (), ("IMG_1.xmp",))


def test_plan_move_back_copies_sidecar_already_in_source_case_insensitively() -> None:
    plan = plan_move_back(
        "IMG_1.jpg",
        ["IMG_1.jpg", "IMG_1.xmp"],
        ["IMG_1.XMP"],
    )

    assert plan == MoveBackPlan(("IMG_1.jpg",), ("IMG_1.xmp",), ())


def test_plan_move_back_sorts_sidecars_deterministically() -> None:
    plan = plan_move_back(
        "IMG_1.jpg",
        ["IMG_1.xmp", "IMG_1.jpg", "IMG_1.NEF", "IMG_1.aae"],
        [],
    )

    assert plan == MoveBackPlan(
        ("IMG_1.jpg", "IMG_1.aae", "IMG_1.NEF", "IMG_1.xmp"),
        (),
        (),
    )
