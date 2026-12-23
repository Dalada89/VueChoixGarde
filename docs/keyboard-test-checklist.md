# Keyboard Prototype Test Checklist

This checklist records the manual per-platform verification of physical key positions and learned labels described in Technical Design 8.1 and 11.3. Run the probe with `uv run python -m vuechoixgarde.ui.keyboard_probe`; it stores learned labels in memory only.

## Test setup and procedure

For every platform/session below:

1. Start the probe and keep focus in its window. Confirm the four default slot captions initially read `W`, `A`, `S`, `D`.
2. Use a QWERTY keyboard. Press each physical default position once without modifiers. Confirm `position` reports `KeyW`, `KeyA`, `KeyS`, `KeyD` respectively and that the slot captions show the characters produced by that layout.
3. Repeat with QWERTZ and AZERTY layouts. On AZERTY, the default labels should become `Z`, `Q`, `S`, `D` after pressing the four positions once.
4. On an ISO keyboard, press the key next to left Shift (the `IntlBackslash` position) and the Backquote position. Record the reported Qt values and positions. On macOS, explicitly note whether Qt reports the known ISO Backquote/IntlBackslash swap; the prototype does not normalize it.
5. Press a character-producing key with Shift, Control, Alt, and (where available) AltGr. Each event should report `modifier active=True`; it must not update a learned label or be treated as a slot activation. KeypadModifier by itself is not a blocking modifier.
6. Hold a default slot key long enough to produce auto-repeat. Repeated events should report `auto-repeat=True` and must not trigger repeated slot actions. This probe has no file actions; verify the field and resulting label instead.
7. Press a dead-key accent, then a key that completes the composition. Record whether the dead-key event has empty/non-printable text and verify that it does not replace the prior label. The composed character on the following event may be learned if it is a single printable character.
8. Repeat the key-position check under both Linux X11 and Linux Wayland sessions where available. Record the session type; native codes delivered by Qt are the values under test.

A valid position should be independent of the active layout. A blank or unexpected position, modifier misclassification, or label change on a dead key should be recorded as a failure rather than corrected by editing the mapping during the test.

## Application MOVE and undo shortcuts

Run these checks in VueChoixGarde with generated images in a disposable source folder; do not use personal files.

1. Confirm the default profile exposes the R slot for `trash` in Move mode. Press its physical R position on a current image; verify the image leaves the source list, appears in the `trash` subfolder, and the app does not open or use the operating-system recycle bin.
2. Press Ctrl+Z once. Verify the image returns to the sorted list and becomes current, with updated progress and no undo sound. Repeat after multiple moves to confirm last-in, first-out behavior.
3. Confirm Ctrl+Z does nothing to source files when there is no move or slot-view removal to undo. Change to another source folder or close the app after a move and confirm the prior session's undo is no longer available.
4. Hold a slot key long enough to generate auto-repeat and confirm a move occurs only once. Test Ctrl+Z while a text field or modal dialog has focus and confirm the shortcut does not trigger a slot action.

## Slot-view shortcuts and file actions

Run these checks with generated files in a disposable source folder. The automated UI suite checks the modifier flags; this checklist verifies real keyboard and platform behavior.

1. Open a ready Copy slot by clicking its tile, using **Show only this folder** in the context menu, and pressing `Ctrl`+the slot key. Toggle the keyboard shortcut again to leave. On macOS, use `Cmd`; Qt's default modifier swap maps physical Cmd to `ControlModifier` (unless `AA_MacDontSwapCtrlAndMeta` is enabled). Record this check only after testing on a Mac; it is not verified in this workspace.
2. In a Copy slot view, press the active slot key: verify only the managed copy is removed, the source bytes remain unchanged, the list advances, and `Ctrl+Z` restores the copy. In a Move slot view, press the active key: verify the image returns to the source and `Ctrl+Z` moves it back to the destination within the same folder session.
3. In the W view, press another configured slot key (for example R): verify no files change and the localized status message appears. Remove the last image and confirm the view stays open with its empty-state message until `Esc` returns to all images.
4. With Z, O, 0 or comma assigned to slots, verify `Ctrl+Z`, `Ctrl+O`, `Ctrl+0` and `Ctrl+,` keep priority over matching slot shortcuts (Undo, open-folder, reset-zoom and settings respectively); open those slots by clicking their tiles. Confirm Meta alone and Control+Meta do not open a slot view. Verify `F2` and arrow navigation continue to work in the active list.
5. Check the banner's slot, destination and count, the slot-coloured frame and active tile, dimmed inactive tiles, and readable contrast. Do not use color alone to identify state.

## Top bar

1. Press Tab repeatedly from the top bar: focus moves Open → Refresh → Sort → gear menu → Help → image-panel button, each with a visible focus outline in the Light and the Dark theme.
2. On the gear button press Enter or Space: the menu opens; arrow keys select “Settings…” or “Reconcile copy register”, Enter triggers it, Esc closes the menu.

## Results

| Platform / session | Layout | Default positions correct (W/A/S/D) | Learned labels correct | ISO IntlBackslash / Backquote | Modifiers / AltGr blocked | Dead key retained prior label | Auto-repeat identified | Pass / notes |
|---|---|---|---|---|---|---|---|---|
| Linux X11 | QWERTY | | | | | | | |
| Linux X11 | QWERTZ | | | | | | | |
| Linux X11 | AZERTY | | | | | | | |
| Linux Wayland | QWERTY | | | | | | | |
| Linux Wayland | QWERTZ | | | | | | | |
| Linux Wayland | AZERTY | | | | | | | |
| Windows | QWERTY | | | | | | | |
| Windows | QWERTZ | | | | | | | |
| Windows | AZERTY | | | | | | | |
| macOS | QWERTY | | | | | | | |
| macOS | QWERTZ | | | | | | | |
| macOS | AZERTY | | | | | | | |
