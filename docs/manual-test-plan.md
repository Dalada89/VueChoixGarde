# Manual Platform Acceptance Plan

This plan supplements automated unit/integration/UI tests. Complete it on physical or representative Linux, Windows and macOS installations. Record failures and OS/build identifiers; do not infer a pass from an offscreen test. Use generated, non-personal test images and a temporary source folder containing collision, sidecar, hidden, symlink and modified-copy cases. Record each result in the blank columns; no manual platform result is asserted here.

## Platform/build record

| Platform | OS version | CPU / session | Artifact/version | Tester/date | Result / notes |
|---|---|---|---|---|---|
| Linux | | x86_64; X11 and Wayland where available | | | |
| Windows | | x86_64 | | | |
| macOS | | Apple silicon arm64 | | | |

## SRS acceptance traceability

| # | SRS acceptance check | Linux | Windows | macOS | Evidence / issue |
|---:|---|---|---|---|---|
| 1 | Fixed formats, hidden files, subfolders, external links; HEIC listed and unavailable message when needed | | | | |
| 2 | Natural/case-insensitive sorting; direction change preserves current item and progress | | | | |
| 3 | Arrow navigation stops at both ends; progress follows position | | | | |
| 4 | EXIF orientation; unreadable image remains navigable and toggleable | | | | |
| 5 | Unnamed slot prompt; cancel creates no folder or copy | | | | |
| 6 | Case-folded destination identity and invalid-name rejection | | | | |
| 7 | Image plus sidecars are byte-identical; source remains unchanged | | | | |
| 8 | Toggle-off removes only verified copies in one destination; source/other destinations/folder remain | | | | |
| 9 | Modified copy requires explicit confirmation; cancel preserves it | | | | |
| 10 | Pre-existing case-variant conflict is neither overwritten nor deleted | | | | |
| 11 | Simulated/interrupted copy leaves no partial output after recovery | | | | |
| 12 | Key repeat toggles once; concurrent actions are ignored | | | | |
| 13 | Selection restores after restart; external deletion becomes unselected | | | | |
| 14 | Physical W/A/S/D positions on QWERTY/QWERTZ/AZERTY; learned labels persist; modifiers blocked | | | | |
| 15 | New folder gets global template; profiles do not leak between folders | | | | |
| 16 | Sound only after successful toggle-on; setting disables it | | | | |
| 17 | Switch DE/EN/FR; F1 shows shortcuts and current slot help | | | | |
| 18 | Missing app data initializes; damaged data is preserved and causes no deletion | | | | |
| 19 | No writes outside source folder and application data, including symlink cases | | | | |
| 20 | JSONL logs parse and contain no image metadata | | | | |
| 21 | Saving a changed name on an existing profile slot physically renames the direct folder and updates selections/register paths; unrelated folders and source files remain unchanged | | | | |
| 22 | Interrupt a folder rename at journal-only, intermediate and completed stages; reopen and confirm recovery is consistent before reconciliation | | | | |
| 23 | Delete confirmation defaults to Cancel; Escape cancels without deleting files, folders, slots or register entries | | | | |
| 24 | Folder with foreign/modified/hidden entries is detached only; confirm every entry and the folder remain byte-for-byte unchanged | | | | |
| 25 | Default profile has R → `trash` in Move mode; new slots default to Copy; changing mode is blocked while managed copies remain in that destination | | | | |
| 26 | Move an image with XMP/AAE/RAW sidecars as one group with original names; shared sidecars remain at source and are copied to destination | | | | |
| 27 | Occupied target for any Move group member blocks the whole action; source and destination contents remain unchanged and conflict is shown | | | | |
| 28 | Inject a failure during a Move group; all completed moves roll back, no partial destination remains, and the source is unchanged | | | | |
| 29 | Successful Move removes the image from the live list and updates current image/progress; success feedback and sound appear only after success | | | | |
| 30 | `Ctrl+Z` restores moves in LIFO order, returns each image to sorted position/current focus, refreshes the list and plays no sound | | | | |
| 31 | Undo with an occupied original name or missing destination file makes no file changes and leaves the move available for retry | | | | |
| 32 | Undo of an externally changed moved file restores its current contents; changing folders or closing the app clears the undo stack | | | | |
| 33 | `trash` is an ordinary direct subfolder; the app never sends moved files to the operating-system recycle bin | | | | |
| 34 | In disposable legacy settings/profile data, eligible R/`trash` migration happens once; occupied key/name or 12 slots prevent insertion | | | | |
| 35 | Zoom above 100 % with the wheel and `+` / `-`, then return exactly to fit view; repeat after full-resolution loading and verify zoom-out never goes below fit | | | | |
| 36 | The image-panel button is rightmost; its icon shows an opening panel when collapsed and a closing panel when expanded; the button state and icon stay in sync when using `F2` | | | | |
| 37 | A 3 px progress strip spans the full window width directly below the image; the information line reads “n of N (p %)”; no percentage box exists | | | | |

| 38 | Open a ready slot view by tile, context menu and `Ctrl`+slot key; toggle/leave with `Esc` and the same shortcut. On macOS, physical `Cmd` is expected to arrive as `ControlModifier` through Qt's default modifier swap (unless `AA_MacDontSwapCtrlAndMeta` is enabled); this is not verified in this workspace and requires a real Mac run. | | | | |
| 39 | Verify the banner names the active slot, destination and count, has an accessible name, and stays above the image area; verify the image frame and active tile use the slot color, inactive tiles are dimmed and text remains readable. | | | | |
| 40 | In a Copy slot view, the active slot key removes only the current managed copy, advances the view and preserves source bytes; `Ctrl+Z` restores it during the current folder session. | | | | |
| 41 | In a Move slot view, the active slot key returns the image to source, leaves the view open (including after the last image), and `Ctrl+Z` moves it back to the destination. | | | | |
| 42 | In a W view, another slot key (for example R) changes no files and shows the localized status message; `Esc` leaves an empty slot view; `F2` and arrows still operate on the active list. | | | | |
| 43 | With Z, O, 0 or comma assigned to slots, `Ctrl+Z`, `Ctrl+O`, `Ctrl+0` and `Ctrl+,` keep priority over matching slot shortcuts (Undo, open-folder, reset-zoom and settings); those slots remain openable by tile. Meta alone and Control+Meta do not open a slot view. | | | | |
| 44 | Settings → Appearance: System, Light and Dark switch immediately; dialogs, help, slot bar, image panel and icons stay readable in each variant, including the default slot colors. | | | | |
| 45 | With System selected, change the operating-system colour scheme while the app runs; the app follows. | | | | |
| 46 | The reconcile command is reachable from the gear menu, is disabled without an open folder and does not change image files. | | | | |
| 47 | All icon-only buttons show a tooltip with their key (F5, F1, F2) and are reachable and operable with the keyboard. | | | | |

## Release-specific checks

| Check | Linux | Windows | macOS | Notes |
|---|---|---|---|---|
| Extracted artifact launches from read-only install directory; app data goes to user data | | | | |
| Artifact `--smoke-test` exits 0 | | | | |
| Sound resource resolves; audio backend failure does not stop sorting | | | | |
| HEIC/HEIF sample decode and orientation, if available | | | | |
| Keyboard layouts, AltGr, dead keys, key repeat and text-field focus | | | | |
| Rename while destination is open/locked in Explorer; fail cleanly and retain a consistent profile | N/A | | N/A | Windows-specific |
| APFS case-only folder rename (e.g. `Before` → `bEFORE`) through the journaled intermediate name | N/A | N/A | | macOS-specific |
| Unsigned-app warning and documented launch path | | | | |

Automated CI can execute filesystem and UI tests on hosted runners but is not a substitute for physical keyboard/layout validation. Do not fill in results until the corresponding test was performed.
