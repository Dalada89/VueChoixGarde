# ADR 0004: Slot view with removal and return of moved images

- Status: Accepted with requirements version 0.9 (product owner confirmed).

## Context

After sorting, the product owner wants to review the selection of one destination folder on its own and to take images out of it again. Copy slots keep byte-identical copies, Move slots keep moved originals (ADR 0003). Moved files are not in the copy register, so only the file system shows what a Move slot's folder contains. Returning a moved image to the source folder is a write operation on the source folder beyond what NFR-001 allowed (undo of a move in the current session only).

## Options considered

1. View only; removing images is done manually in the file manager.
2. View with removal: toggle-off for Copy slots, return to the source folder for Move slots, both undoable in the session.
3. View with removal plus copying and moving to other destination folders from within the view (deferred, the tile context menu is extensible).

## Decision

Choose option 2 (FR-150 to FR-158). NFR-001 is extended by one permitted operation: moving an image and its sidecar files back from a Move slot's destination folder into the source folder through the slot view (FR-156), and the undo of that return. The list of a Move slot's view is derived from the destination folder, not from the copy register, so it also works for images moved in earlier sessions. Removals are recorded on the session undo stack together with ordinary moves (FR-124); the removal of a modified managed copy is not undoable. Moved files are still never deleted (FR-125).

## Consequences

- Removal from a view is undoable within the session; there is no journal for the return and its undo. Rollback happens only inside the running operation, as for the existing undo. A journal with crash recovery (analogous to FR-101) is a follow-up topic and should be tackled directly after this feature.
- Sidecar rules for the return are deliberately simple: sidecar files shared with another image that remains in the destination folder stay there, a byte-identical sidecar file already present in the source folder is removed from the destination folder, any other name conflict aborts without change. A “newer version wins” rule for differing sidecar files is a follow-up topic.
- Opening and leaving a view by click, context menu or `Ctrl` plus slot key is purely a display change. `Ctrl+Z`, `Ctrl+O`, `Ctrl+0` and `Ctrl+,` take precedence over a slot with that key; such a slot stays reachable by click.
- Dimmed tiles of inactive slots are exempt from the contrast rule (NFR-022); the banner and the active tile are not.
- `Ctrl+<slot key>` maps to Cmd on macOS and needs manual platform testing.

## Reversibility

Remove FR-156, the corresponding NFR-001 entries and the removal of undo entries for views; the view then stays read-only (option 1) or is removed together with Section 5.14.
