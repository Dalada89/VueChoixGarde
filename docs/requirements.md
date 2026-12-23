# Product Requirements — VueChoixGarde

**Document type:** Software Requirements Specification (SRS)  
**Version:** 0.10 (draft for Version 1 of the product)  
**Product:** VueChoixGarde — a local desktop application for quickly reviewing images and sorting them into destination folders  
**Target platforms:** Linux, Windows and macOS  

## 1. Introduction

### 1.1 Purpose

VueChoixGarde lets users review a folder of images with the keyboard and copy selected images into themed destination folders, without looking up filenames or switching between file-manager windows.

Each destination is represented by a slot with its own key and a mode. In the default mode **Copy**, pressing a slot key copies the current image into that slot's destination folder; pressing it again removes that copy, and the original image in the source folder is never changed. In the mode **Move**, pressing the slot key moves the image (with its sidecar files) into the destination folder; this is the only case in which the application changes the source folder's image files, and it can be undone for the current session (Section 5.11). The default slot `R` (“trash”) uses the mode Move.

### 1.2 Document conventions

- This document describes **what** the product must do. It deliberately does not prescribe a programming language, framework, library or storage format.
- Priorities: **MUST** = required for V1; **SHOULD** = important, may be deferred only by explicit decision; **COULD** = optional enhancement.
- Every requirement has a unique ID (`FR-…` functional, `NFR-…` non-functional) and is stated only once. Other sections refer to it by ID.
- Terms in the glossary (Section 2) are used with exactly the meaning defined there.

## 2. Glossary

| Term | Definition |
|---|---|
| Active image list | The list to which display, navigation, progress, selection count and image panel currently refer: in the main view the image list, in the slot view the list of the slot view (FR-150). |
| Application data | Everything the application stores outside the image folders: global settings, global slot template, destination profiles and copy register. Stored locally in the operating system's usual per-user location. |
| Conflict file | A file in a destination folder whose name matches a file the application wants to create there (case-insensitive, see FR-033) and that is **not** a managed copy. A conflict file is never overwritten, modified or deleted. |
| Copy register | Part of the application data. For each managed copy it records: source folder, source filename, destination folder, destination filename, file size and content hash at the time of copying. |
| Current image | The image currently displayed in the main view. |
| Destination folder | A direct subfolder of the source folder into which a slot copies images. |
| Destination profile | The set of slots (key, destination folder name, color) that belongs to one source folder. |
| Foreign entry | Any entry in a destination folder that is neither a verified managed copy of the active profile nor a temporary file the copy register identifies as the application's own (FR-046). This includes other files, moved files (FR-125), modified managed copies, subfolders, symbolic links and hidden files such as `.DS_Store` or `Thumbs.db`. |
| Global slot template | The slot configuration used to create the destination profile of a source folder that has no profile yet. |
| Image list | The sorted list of supported images found in the source folder when it was opened or last refreshed. Images moved away by a Move slot are removed from it (FR-123), restored images are added again (FR-124). The slot view has its own list (FR-150). |
| Image panel | The collapsible panel on the right side of the main window that lists the filenames of the active image list (Section 5.12). |
| Managed copy | A file that the application itself created in a destination folder and recorded in the copy register. |
| Modified managed copy | A managed copy whose current size or content hash no longer matches the copy register (e.g. it was edited after copying). |
| Moved file | An image or sidecar file that a Move slot has moved from the source folder into a destination folder (FR-121). The copy register records it for undo (FR-124) only; it is not a managed copy and is never deleted by the application (FR-125). |
| Physical key position | The location of a key on the keyboard, independent of the character printed on it or produced by the active layout. |
| Progress | The position of the current image in the image list and the total number of images, e.g. “12 of 80”. |
| Reconciliation | Comparing the copy register with the files actually present in the destination folders and updating the register and the displayed status accordingly. Reconciliation never creates, changes or deletes image or sidecar files. |
| Selected (in a destination) | The current image has a verified managed copy in that slot's destination folder. |
| Sidecar file | A file in the source folder that belongs to an image according to the rules in FR-043. Sidecar files are copied, removed or moved together with their image. |
| Slot | A configurable association of exactly one slot key, one destination folder name, one feedback color and one slot mode. |
| Slot key | The single key, without modifiers, that triggers a slot. |
| Slot mode | The property of a slot that decides what its key does: *Copy* (toggle a copy, Section 5.4) or *Move* (move the image, Section 5.11). Default: Copy. |
| Slot view | The display mode in which only the images of one slot's destination folder are shown (Section 5.14). |
| Source folder | The folder selected by the user that contains the images to review. |
| Supported image | A regular file at the top level of the source folder whose extension is on the fixed list in FR-004. |
| Toggle on / toggle off | Activating a slot for an image that is not selected / is selected in that slot's destination folder. |
| Verified managed copy | A managed copy that exists at the recorded path and whose size and content hash match the copy register. |
| Zoom level | The magnification of the current image relative to the fit view; 100 % is the fit view (FR-140). |

## 3. Product Scope

### 3.1 In scope for V1

- Open a source folder and review its supported images one at a time.
- Navigate with the keyboard; sort by filename in ascending or descending order.
- Up to 12 slots with configurable key, destination folder name, color and mode (Copy or Move); five default slots, the fifth (`R`, “trash”) in the mode Move.
- Toggle a byte-identical copy of the current image (and its sidecar files) into a destination folder.
- Move the current image (and its sidecar files) into a destination folder with a Move slot; undo with `Ctrl+Z` for the current session.
- A collapsible image panel on the right for jumping directly to an image.
- Slot view showing only the images of one slot's destination folder, with removal of images from that folder (Section 5.14).
- Zoom into the current image with mouse wheel or keys.
- Show which destinations contain the current image.
- Rename and delete destination folders of the active profile under the rules in Section 5.10.
- Keep settings, destination profiles and selection status across restarts.
- Selectable user interface language: German, English, French.
- Help view with an overview of all keyboard shortcuts.
- Local JSONL log file.

### 3.2 Out of scope for V1

- Renaming, modifying or deleting files in the source folder. Moving images is allowed only through slots in the mode Move (Section 5.11) and, in the opposite direction, through undo (FR-124) and the removal of an image from a Move slot in the slot view (FR-156).
- Copying or moving images between destination folders from within the slot view.
- Destination folders outside the source folder or nested deeper than one level.
- Image editing or changing image content or metadata.
- Full-screen mode, slideshows and playback of animations.
- Thumbnails in the image panel and rating functions other than the selection stars (FR-134).
- Recursive scanning of subfolders.
- RAW images and video files as reviewable images. RAW files are handled only as sidecar files of a displayable image with the same stem (FR-043); video files are not handled at all.
- Automatic detection of new or deleted source files while a folder is open (a manual refresh is provided).
- Cloud synchronization, accounts, network services and automatic updates.
- Automatic classification, rating, AI-based selection or duplicate detection.
- Integration with the operating system's trash/recycle bin and any undo other than undoing moves and slot-view removals in the current session (FR-124). Toggle-off deletes permanently; the original remains in the source folder. The default slot “trash” is an ordinary Move slot, not the operating system's recycle bin.
- Code signing and notarization of release builds.

## 4. Users and Usage Context

**Users:** People who want to sort locally stored photos quickly into one or more selections. No technical knowledge is required.

**Context:** The application runs locally on a desktop computer. Users work primarily with the keyboard. Source folders typically contain photos from cameras and smartphones.

## 5. Functional Requirements

### 5.1 Source Folder and Image List

- **FR-001 — Select source folder (MUST):** Users MUST be able to select a source folder with the operating system's folder-selection dialog.
- **FR-002 — Validate source folder (MUST):** The application MUST check that the selected path exists, is a folder and is readable. Otherwise it MUST show an error (FR-090) and MUST NOT open the folder.
- **FR-003 — Top level only (MUST):** Only files directly in the source folder are considered. Subfolders, including destination folders, are never scanned.
- **FR-004 — Supported formats (MUST):** A file is a supported image only if its extension (compared case-insensitively) is on this fixed list:
  - MUST: `.jpg`, `.jpeg`, `.png`, `.gif`, `.bmp`, `.tif`, `.tiff`, `.webp`
  - Platform-dependent display: `.heic`, `.heif` — always part of the image list. On platforms where the application cannot decode them, they are handled as unreadable images (FR-023): instead of the image, an error MUST state that this format cannot be displayed on this platform (FR-090). Decoding HEIC/HEIF is not a release criterion for V1.

  All other files are silently ignored: they do not appear in the image list and do not count towards progress. The file content is not used to determine the format.
- **FR-005 — Ignored entries (MUST):** Hidden files (name starting with `.` or marked hidden by the operating system), folders and symbolic links/shortcuts whose target lies outside the source folder MUST be ignored.
- **FR-006 — Empty image list (MUST):** If the image list is empty, the application MUST show a clear empty state, and navigation and slot actions MUST be disabled.
- **FR-007 — Static image list and refresh (MUST):** The image list is built when the folder is opened. It MUST NOT change automatically while the folder is open. A manual refresh command (key `F5` and a visible control, an icon button in the top bar whose tooltip names the command and its key) MUST rebuild the image list; the current image MUST remain current if it still exists, otherwise the nearest following image becomes current. Moves and undo update the image list immediately without a refresh (FR-123, FR-124).
- **FR-008 — Sorting (MUST):** The image list MUST be sorted by filename:
  - case-insensitive,
  - with natural number ordering (`IMG_2` before `IMG_10`),
  - deterministic: names that compare equal are ordered by their exact character sequence.
- **FR-009 — Sort direction (MUST):** A visible control in the top bar that shows the current direction as text (“A-Z ↓” ascending, “Z-A ↑” descending) MUST switch between ascending and descending order. After switching, the current image MUST remain current and its position in the progress display MUST be updated. The last chosen direction is a global setting (FR-060).
- **FR-010 — Last folder (SHOULD):** Users SHOULD be able to enable a setting that reopens the last source folder on start.

### 5.2 Image Display and Navigation

- **FR-020 — Display (MUST):** The current image MUST be scaled to fit the available display area while preserving its aspect ratio. Images smaller than the display area MUST NOT be enlarged beyond 100 % in the fit view. Zooming in beyond the fit view is possible only through the zoom function (Section 5.13).
- **FR-021 — Orientation (MUST):** The image MUST be displayed rotated/mirrored according to its EXIF orientation tag, if present. The file itself MUST NOT be changed.
- **FR-022 — Multi-frame files (MUST):** For animated GIF/WebP and multi-page TIFF files, the first frame/page MUST be displayed as a still image.
- **FR-023 — Unreadable image (MUST):** If an image cannot be read or decoded, or has been removed since the image list was built, it MUST remain in the image list and a clear error MUST be displayed instead of the image. All other images MUST remain accessible. Slot actions MUST remain available for such an image; if the file is missing or cannot be read when copying, the operation fails with an error (FR-090) and nothing is created in the destination folder.
- **FR-024 — Next / previous (MUST):** The right arrow key MUST show the next image; the left arrow key MUST show the previous image (“next” and “previous” refer to the current sort direction). Jumping directly to an image is possible through the image panel (FR-132).
- **FR-025 — List boundaries (MUST):** Navigation MUST stop at the first and last image; it does not wrap around. A subtle visual cue MUST indicate that the boundary has been reached.
- **FR-026 — Key repeat during navigation (MUST):** Holding an arrow key MUST continue navigating (keyboard auto-repeat). Images that are skipped quickly MUST NOT be loaded or decoded for display; only the image on which the user comes to rest is displayed (NFR-015).
- **FR-027 — Filename (MUST):** The full filename of the current image MUST be visible. Long names MAY be shortened visually but the full name MUST be available (e.g. as tooltip).
- **FR-028 — Progress (MUST):** The application MUST show the position of the current image and the total number of images of the active image list (e.g. “12 of 80”) as text with a percentage (e.g. “12 of 80 (15 %)”) in the information line and as a thin progress strip (about 3 px high) spanning the full window width directly below the image area. The strip contains no text. The percentage is rounded, is at least 1 % as soon as an image is shown, is 100 % only on the last image and 0 % when there is no current image. The progress strip reflects the position only: navigating backwards moves it backwards; it advances by one step per image of the active image list.
- **FR-029 — Selection count (SHOULD):** The application SHOULD show how many images of the image list are selected in at least one destination. In the slot view it shows the number of images of the slot view (FR-152).
- **FR-030 — Navigation has no side effects (MUST):** Navigating MUST NOT trigger any file operation.

### 5.3 Slots, Destination Profiles and Destination Folders

- **FR-031 — Default slots (MUST):** The global slot template MUST initially contain five slots whose keys are defined by the physical key positions of `W`, `A`, `S`, `D` and `R` on a US-QWERTY keyboard (FR-081). The slots `W`, `A`, `S`, `D` have a distinct default color, no destination folder name and the mode Copy. The slot `R` has the destination folder name `trash`, the mode Move and a bright red as default color (`#FF7B7B`); it can be renamed, recolored, reassigned and removed like every other slot. To keep it distinct from the red of earlier versions, the default color of `W` is violet (`#CE93D8`). The default colors of all slots, including the red of `R`, MUST meet NFR-022 against the slot panel.
- **FR-032 — Number of slots (MUST):** Users MUST be able to add and remove slots. A destination profile contains at least 1 and at most 12 slots. Removing a slot MUST NOT rename or delete its destination folder; deleting a destination folder is a separate command (FR-102).
- **FR-033 — Configure slot (MUST):** For each slot users MUST be able to set the slot key, the destination folder name, the feedback color and the slot mode (FR-120). Within one profile:
  - slot keys MUST be unique,
  - destination folder names MUST be unique when compared case-insensitively and after Unicode normalization (`Best` and `best` are the same folder).
  
  Conflicts MUST be reported and MUST be resolved before saving.
- **FR-034 — Destination folder name rules (MUST):** A destination folder name MUST be rejected with an explanation if it is empty, consists only of spaces or dots, contains a path separator, is `.` or `..`, is absolute, contains characters not permitted on any of the target platforms (`< > : " / \ | ? *` and control characters), ends with a space or dot, or is a name reserved on Windows (e.g. `CON`, `NUL`, `COM1`). The same rules apply on all platforms so that profiles behave identically everywhere.
- **FR-035 — Name prompt on first use (MUST):** If a slot without a destination folder name is activated, the application MUST ask for a name. Cancelling MUST create neither a folder nor a copy. A confirmed name is saved in the destination profile.
- **FR-036 — Create destination folder (MUST):** When a slot is toggled on and its destination folder does not exist, the application MUST create it as a direct subfolder of the source folder. If a folder whose name differs only in case already exists, that folder MUST be used and no second folder created.
- **FR-037 — Existing destination folder (MUST):** An existing destination folder MUST be used without emptying, renaming or otherwise changing its existing contents. Renaming and deleting happen only through the explicit commands in Section 5.10.
- **FR-038 — Destination folder is not a folder (MUST):** If a file (not a folder) with the destination folder name exists, or the destination folder resolves to a location outside the source folder (symbolic link, junction, alias), the slot MUST be marked as faulty and no file operation MUST take place.
- **FR-039 — No automatic folder deletion (MUST):** A destination folder MUST NOT be deleted as a side effect of toggle off, reconciliation, removing a slot or any other operation, even if it no longer contains any files. It MUST only be deleted by the explicit command in FR-102 to FR-104.
- **FR-040 — Destination profile per source folder (MUST):** Each source folder has its own destination profile, identified by the source folder's absolute, normalized path. The active profile (source folder name and path) MUST be visible. A profile MUST never be applied to a different source folder automatically.
- **FR-041 — New source folder (MUST):** When a source folder without a profile is opened, a new profile MUST be created as a copy of the global slot template. Later changes to the template MUST NOT change existing profiles.
- **FR-042 — Manage template and profiles (MUST):** Users MUST be able to:
  - save the current profile's slots as the global slot template,
  - reset the global slot template to the default slots (FR-031),
  - reset the current profile to the global slot template,
  - assign an existing profile whose source folder no longer exists to the currently opened folder (for moved or renamed folders). This MUST happen only by explicit user choice; the copy register entries of that profile are then checked by reconciliation (FR-070).

### 5.4 Slot Toggle (Copy and Remove)

- **FR-043 — Sidecar files (MUST):** For an image `<stem>.<ext>`, the following files in the source folder are its sidecar files (extensions compared case-insensitively):
  - `<stem>.xmp`
  - `<stem>.<ext>.xmp` (e.g. `IMG_1.jpg.xmp`)
  - `<stem>.aae` (iPhone edit information)
  - `<stem>.<rawext>` where `<rawext>` is on this fixed list of camera RAW extensions: `.nef`, `.nrw` (Nikon), `.cr2`, `.cr3`, `.crw` (Canon), `.arw`, `.srf`, `.sr2` (Sony), `.dng` (Adobe), `.orf` (Olympus/OM System), `.rw2` (Panasonic), `.raf` (Fujifilm), `.pef` (Pentax), `.srw` (Samsung), `.x3f` (Sigma), `.rwl` (Leica), `.3fr` (Hasselblad), `.raw`

  No other files are treated as sidecar files. In particular, Live Photo videos (e.g. `.mov`) with the same stem are not sidecar files and are never copied or moved. RAW files are only sidecar files of an image; they are never listed as images and are not displayed (FR-004). If several images share a stem (e.g. `IMG_1.jpg` and `IMG_1.png`), `<stem>.xmp`, `<stem>.aae` and the RAW file with that stem belong to each of them.
- **FR-044 — Toggle on (MUST):** Activating a slot for an image that is not selected in its destination folder MUST copy the image and all its sidecar files into the destination folder under their original filenames. The operation is a unit: if any of the target names is occupied by a conflict file (FR-047), no file MUST be copied and the conflict MUST be reported. A sidecar file that already exists in the destination as a verified managed copy (shared stem, FR-043) is not copied again.
- **FR-045 — Exact copy (MUST):** Every copy MUST be byte-identical to its source. Files MUST NOT be decoded and re-encoded. This preserves all embedded metadata (EXIF including capture date, camera settings and GPS location; IPTC; XMP).
- **FR-046 — Safe copy procedure (MUST):** Each file MUST first be written to a temporary file in the destination folder with a name reserved by the application, then its content hash MUST be compared with the source file, and only then MUST it receive its final name. Assigning the final name MUST NOT overwrite an existing file. If any step fails, the temporary file MUST be removed and all files of the operation already finalized MUST be removed again, so that no partial result remains. Temporary files left behind by an interrupted run MUST be removed at the next start only if the copy register identifies them as the application's own.
- **FR-047 — Conflict files (MUST):** Before creating a file, the application MUST check whether a file with the same name already exists in the destination folder (compared case-insensitively on all platforms). If that file is not a verified managed copy, it is a conflict file: it MUST NOT be overwritten, modified or deleted, and the application MUST name the conflict in a clear message.
- **FR-048 — Toggle off (MUST):** Activating a slot for an image that is selected in its destination folder MUST permanently delete the verified managed copy of the image and of its sidecar files from that destination folder (no trash, no confirmation). A sidecar copy shared by another image that is still selected in the same destination MUST be kept. The source files MUST remain unchanged.
- **FR-049 — Modified managed copies (MUST):** If, on toggle off, the copy of the image or of one of its sidecar files is a modified managed copy, the application MUST NOT delete anything automatically. It MUST show a dialog naming the affected file(s) and stating that the changes would be lost. Deletion MUST happen only after explicit confirmation; the default choice MUST be “Cancel”.
- **FR-050 — Check before every operation (MUST):** Before every toggle the application MUST check the actual state of the destination folder against the copy register. The decision between toggle on, toggle off and conflict MUST be based on this check, not on the stored status alone. Missing managed copies (e.g. deleted externally) MUST be removed from the copy register, and the image counts as not selected.
- **FR-051 — One operation at a time (MUST):** At most one file operation runs at a time. Slot activations while an operation is running MUST be ignored with brief feedback, not queued. Keyboard auto-repeat of a held slot key MUST be ignored, so that holding a key never toggles more than once.
- **FR-052 — Only the current image (MUST):** A slot action MUST apply only to the image that was current when the key was pressed. Navigating during an operation MUST NOT redirect it to another image.
- **FR-053 — Multiple destinations (MUST):** The same image MAY be selected in several destinations. An operation in one destination MUST NOT affect any other destination.
- **FR-054 — Stay on image (MUST):** After a Copy-mode slot action the current image MUST remain current; the application MUST NOT advance automatically. After a Move-mode slot action FR-123 applies instead.
- **FR-055 — File modification time (SHOULD):** Copies SHOULD keep the source file's modification time. Extended attributes, permissions, ownership, access control lists and other file-system metadata are explicitly not required to be preserved.
- **FR-056 — Success feedback (MUST):** After a successful toggle on or toggle off, the interface MUST briefly show which slot was affected and whether the image was added or removed, using the slot's color plus its key and destination name.
- **FR-057 — Sound (MUST):** After a successful toggle on or a successful move (FR-121), the same short, subtle sound MUST play. Users MUST be able to switch it off. No sound MUST play after toggle off, undo, a conflict, a cancelled action or an error.
- **FR-058 — Failed operations (MUST):** Failures (e.g. missing permission, insufficient space, file in use) MUST be reported (FR-090). The interface MUST NOT indicate success, the copy register MUST reflect the actual state, and the user MUST be able to continue working.

### 5.5 Settings and Application Data

- **FR-060 — Global settings (MUST):** The following MUST be stored as global settings and persist across restarts: user interface language, theme (FR-089), sound on/off, sort direction, reopen last folder (FR-010), global slot template, learned slot key labels (FR-081).
- **FR-061 — Profiles and copy register (MUST):** Destination profiles and the copy register MUST persist across restarts. They MUST be stored only in the application data, never in the source or destination folders.
- **FR-062 — First start (MUST):** If no application data exists, the application MUST create it with default values without asking.
- **FR-063 — Damaged application data (MUST):** If application data exists but cannot be read, the application MUST NOT overwrite or delete it. It MUST report the problem and offer to continue with default values; the damaged data MUST then be kept under a different name. As long as the copy register is unavailable, no toggle off MUST be possible (all same-name destination files are treated as conflict files).
- **FR-064 — Settings dialog (MUST):** All settings in FR-033 and FR-060 MUST be editable in a settings dialog. Changes take effect immediately after saving.

### 5.6 Selection Status and Reconciliation

- **FR-070 — Reconciliation (MUST):** Reconciliation MUST run automatically when a source folder is opened and MUST be available as a manual command (an entry of the drop-down menu of the settings button in the top bar, enabled only while a folder is open and the copy register is available). It MUST:
  - remove copy register entries whose file no longer exists,
  - mark modified managed copies as such,
  - leave all files in the source and destination folders untouched.
- **FR-071 — Adopt existing files (COULD):** Reconciliation COULD offer to record files in a destination folder that are byte-identical to a source image or sidecar file as managed copies. This MUST happen only after explicit user confirmation, listing the files concerned.
- **FR-072 — Selection indicator (MUST):** If the current image is selected in at least one destination, a star (or equivalent symbol) MUST be shown. For every slot the interface MUST show whether the current image is selected in its destination. Indicators MUST NOT cover the central image area and MUST NOT be written into any file.
- **FR-073 — Slot states (MUST):** For each slot, the interface MUST distinguish these states for the current image, not by color alone: *no destination name*, *ready*, *selected*, *modified copy*, *conflict*, *faulty* (FR-038).

### 5.7 Keyboard

- **FR-080 — Keyboard-only operation (MUST):** Navigation, slot actions, refresh and help MUST be usable without a mouse while the main window has focus.
- **FR-081 — Physical key positions and labels (MUST):** Slot keys MUST be stored and recognized by physical key position, so that the action is correct on every keyboard layout from the start. The label of a slot key is determined as follows:
  - Initially, the label MUST show the character of that position on a US-QWERTY keyboard (e.g. `W A S D` for the default slots).
  - As soon as the key is pressed without modifiers and produces a printable character, the label MUST show that character from then on (e.g. `Z Q S D` on AZERTY after each default slot key has been pressed once). Learned labels persist across restarts (FR-060).
  - Assigning a slot key in the settings by pressing it MUST record its position and its label at the same time.

  Known limitation: on layouts other than US-QWERTY, a label can differ from the character on the key until that key has been pressed once. This MUST be explained in the help view (FR-086) and the documentation (NFR-032).
- **FR-082 — Allowed slot keys (MUST):** A slot key MUST be a single key of the main character block (letters, digits, punctuation) pressed without any modifier. Key presses with Shift, Ctrl, Alt, AltGr, Cmd/Win or similar modifiers MUST NOT trigger a slot action; `Ctrl` plus a slot key opens the slot view instead (FR-151). The following keys are reserved and cannot be slot keys: arrow keys, `F1`–`F12`, `Esc`, `Enter`, `Tab`, `Space`, `Backspace`, `Delete` and modifier keys.
- **FR-083 — Fixed application keys (MUST):** `→` next image, `←` previous image, `F1` help and shortcut overview, `F2` show/hide the image panel (FR-131), `F5` refresh image list, `Ctrl+Z` undo the last move or slot-view removal (FR-124), `+` / `-` zoom in / out (FR-142), `Ctrl+0` reset zoom (FR-144), `Esc` close dialog/overlay and leave the slot view (FR-151), `Ctrl+<slot key>` open or leave the slot view (FR-151). The combinations `Ctrl+Z`, `Ctrl+O`, `Ctrl+0` and `Ctrl+,` take precedence over a slot with that key.
- **FR-084 — Text input and dialogs (MUST):** While a text field has focus or a dialog is open, slot keys and navigation keys MUST NOT trigger their actions in the main view (this includes `Ctrl+<slot key>`).

### 5.8 User Interface, Help and Language

- **FR-085 — Language (MUST):** The user interface MUST be available in German, English and French and the language MUST be selectable in the settings. On first start the operating system language MUST be used if it is one of these, otherwise English.
- **FR-086 — Help and shortcut overview (MUST):** `F1` and a visible icon button in the top bar MUST open a help view that lists all application keys and the current slot keys with their destination names and colors, and briefly explains the toggle behavior, the difference between Copy and Move slots, how to undo a move or a slot-view removal with `Ctrl+Z` and its limits (current session only), the slot view (opening with a click, the context menu or `Ctrl+<slot key>`, leaving with `Esc`, removing images with the slot key, returning images from Move slots), the zoom controls, and that source files are changed only by moves of Move slots.
- **FR-087 — Slot bar (MUST):** All slots of the active profile MUST be visible during review in a compact bar outside the central image area, each with key, destination name, color and state (FR-073). With up to 12 slots no slot may be hidden. Each slot tile MUST be clickable with the left mouse button to open or leave its slot view and MUST offer a context menu on the right mouse button (FR-151); in the slot view the tiles of inactive slots are dimmed (FR-153).
- **FR-088 — Appearance (SHOULD):** The interface SHOULD use a modern, flat design in a dark and a light variant:
  - dark variant: dark grey background around the image (approx. `#2B2B2B`), slightly lighter panels (approx. `#383838`), light grey text; light variant: light grey background (approx. `#ECECEC`), white panels, dark grey text,
  - a single accent color for controls; slot colors are used only for slot-related elements and are, where necessary, lightened or darkened for display so that NFR-022 holds in both variants; the stored slot colors are never changed,
  - the operating system's standard sans-serif font, slightly rounded corners, no decorative effects that distract from the image.
- **FR-089 — Theme selection (MUST):** The settings MUST offer the choices “System”, “Light” and “Dark”. The default is “System”: the variant of the operating system is used and, while “System” is selected, follows its changes at runtime; if the operating system does not report a variant, the dark variant is used. A change takes effect immediately after saving the settings, without a restart.
- **FR-090 — Top bar (MUST):** The top bar MUST be a single compact row. From left to right: the button “Open” (icon and text), the refresh icon button (FR-007), the active profile (FR-040), the sort direction button (FR-009), the settings button with a drop-down menu containing “Settings…” and “Reconcile copy register” (FR-070), the help icon button (FR-086) and, as last element, the image-panel button (FR-131). Icon-only buttons MUST have a tooltip with the command name and, where one exists, its key, and an accessible name. Icons MUST be open-source icons recolored to the active theme; they MUST NOT convey state by color alone (NFR-021).

### 5.9 Errors and Logging

- **FR-090 — Error messages (MUST):** Error messages MUST state in plain language what happened, which file or folder is affected and, where possible, what the user can do. Technical details MAY be shown on request. Errors MUST NOT terminate the application.
- **FR-091 — Log file (MUST):** The application MUST write a local log file in JSON Lines format (one JSON object per line) in the application data. Each entry MUST contain at least timestamp (ISO 8601), level, event type and message. Logged events include: start/end, folder opened, every file operation with its result, conflicts, reconciliation results and errors.
- **FR-092 — Log limits (MUST):** The log MUST NOT contain image content or image metadata (e.g. GPS coordinates). Log files MUST be limited in size and rotated (e.g. at most 5 files of 10 MB each). The settings or help view MUST offer a way to open the log folder.

### 5.10 Destination Folder Management

- **FR-100 — Rename destination folder (MUST):** If the user changes the destination folder name of an existing slot of the active profile in the settings dialog and saves, and the slot already had a destination folder name, the application MUST:
  - validate the new name (FR-033, FR-034),
  - look up the old destination folder as in FR-036 (case-insensitive) and FR-038,
  - if the old folder exists: rename it physically to the new name, as a direct subfolder of the source folder, and update every copy register entry of the active profile that refers to the old folder so that it refers to the renamed folder. All entries in the folder, including foreign entries, move with the folder and are not otherwise changed; the selection status of all images is preserved,
  - if the old folder does not exist: change only the name in the profile. No folder is created (FR-036 applies at the next toggle on), and register entries for the missing folder are removed as in FR-050.

  A slot is identified independently of its key, color and position; changing these in the same save does not by itself count as a rename. Resetting the profile to the template, assigning a profile (FR-042) and removing a slot (FR-032) never rename a folder. While the copy register is unavailable (FR-063), renaming MUST NOT be possible. After success, a brief message MUST name the old and the new folder name.
- **FR-101 — Rename conflicts and failures (MUST):**
  - If an entry (file or folder) with the new name already exists in the source folder (compared as in FR-033), the rename MUST be aborted with a visible error (FR-090) naming the old and the new folder. Exception: if the old and new name refer to the same folder (they differ only in case or Unicode normalization), the folder MUST be renamed to the exact new spelling.
  - If the old folder is faulty (FR-038) or the rename fails (e.g. missing permission, folder in use, unsupported by the file system), the rename MUST be aborted with a visible error.
  - A rename MUST never overwrite, replace or merge with an existing entry, also not in a race with another program.
  - After an abort, the folder, its contents, the copy register and the saved profile slots MUST be unchanged, and the settings dialog MUST stay open so the user can correct the name.
  - If one save contains several renames, all of them MUST be checked before the first is carried out. A new name counts as occupied if an entry with that name exists before the save, even if another rename in the same save would free it (swapping two names requires separate saves). If a later rename fails, renames already carried out in that save MUST be reverted.
  - If the application terminates between renaming the folder and updating the copy register and profile, the next start MUST detect this and make folder, register and profile consistent again (complete or revert the rename) before any slot action is possible.
  - Every rename and its result MUST be logged (FR-091).
- **FR-102 — Delete destination folder: command and check (MUST):** The settings dialog MUST offer, for each slot of the active profile with a saved destination folder name, an explicit command to delete its destination folder. The command applies to the saved name and MUST NOT be available while the slot's name has unsaved changes, while a file operation is running (FR-051) or while the copy register is unavailable (FR-063). Before asking for confirmation, the application MUST check the folder against the copy register (as in FR-050) and determine exactly one of these cases:
  - **deletable:** the folder is empty or contains only verified managed copies of the active profile and the application's own temporary files,
  - **foreign entries:** the folder contains at least one foreign entry; moved files (FR-125) always count as foreign entries, so a folder into which images were moved is never deleted by the application,
  - **missing:** the folder does not exist,
  - **faulty:** the destination is faulty (FR-038); it is handled like *foreign entries* and no file operation takes place.
- **FR-103 — Delete destination folder: confirmation (MUST):** Before anything changes, a dialog MUST name the folder and state what will happen: for *deletable*, how many managed copies will be deleted permanently (no trash) and that the folder will be removed; for *foreign entries* and *faulty*, that the folder and all its contents will remain, that the application will stop tracking it, and which foreign entries were found (at least their number and the first names); for *missing*, that only the stored information is removed. The default choice MUST be “Cancel”; `Esc` and closing the dialog MUST act as “Cancel”. Cancelling MUST change nothing.
- **FR-104 — Delete destination folder: execution (MUST):** After confirmation:
  - *deletable:* every managed copy MUST be re-verified immediately before it is deleted (NFR-003, as in FR-048), the application's own temporary files are removed, and then the folder MUST be removed with an operation that only removes an empty folder (never recursively). If an entry appeared in the meantime or a deletion fails, the folder MUST remain, copies already deleted stay deleted and their register entries are removed, the remaining copies stay registered, the slot keeps its name, and an error MUST be shown (FR-058).
  - *foreign entries* and *faulty:* no file or folder MUST be created, changed, moved or deleted. A warning MUST state that the folder contains unknown files and was therefore not deleted, that it must be deleted manually if desired, and that files in it are no longer tracked by the application (a later toggle on into a folder with this name treats them as conflict files, FR-047).
  - In every successful case, including *foreign entries*, *faulty* and *missing*, all copy register entries of the active profile for this folder MUST be removed and the slot's destination folder name MUST be cleared, so that the slot shows the state *no destination name* (FR-073); slot key and color remain. The change to the profile MUST be saved, and the result MUST be logged (FR-091).

### 5.11 Move Mode and Undo

- **FR-120 — Slot mode (MUST):** Every slot has a mode, *Copy* or *Move*. The default is Copy. Users MUST be able to choose the mode per slot in the settings dialog. The mode is part of the slot configuration, i.e. of the global slot template and of the destination profiles, and is stored with them (FR-060, FR-061). Folder name, folder creation, name prompt, rename, deletion, color and key work identically for both modes (FR-033–FR-039, FR-100–FR-104).
- **FR-121 — Move action (MUST):** Activating a slot in the mode Move MUST move the current image and all its sidecar files (FR-043) from the source folder into the destination folder under their original filenames. The operation is a unit: if any target name is occupied by a conflict file (FR-047), nothing MUST be moved and the conflict MUST be reported. Each file MUST be moved with the procedure of FR-046 or an equivalent no-overwrite procedure: it is only removed from the source folder after the file in the destination folder has been completely written and verified; if any step fails, nothing partial remains, files already moved in this operation are moved back, and the source files stay unchanged. A sidecar file that also belongs to another image of the image list (shared stem, FR-043) is copied instead of moved, so that the other image keeps its sidecar file. FR-051 and FR-052 apply. The operation is recorded in the copy register (source folder, original filename, destination folder, destination filename, size, content hash) and logged (FR-091).
- **FR-122 — Move is final per action (MUST):** There is no toggle behavior for Move slots: the moved image leaves the image list, so the slot key cannot be pressed again for it. Reversing a move happens only through undo (FR-124) or manually in the file manager.
- **FR-123 — Behavior after a move (MUST):** After a successful move, the next image of the image list MUST become current (at the end of the list: the previous one; if no image remains: the empty state, FR-006). Progress, selection count and image panel MUST update without a refresh. No confirmation dialog MUST be shown. The interface MUST give brief feedback in the slot's color with key, destination name and the information that the image was moved (FR-056), and the sound of FR-057 plays.
- **FR-124 — Undo (MUST):** `Ctrl+Z` MUST move the most recently moved image of the current session, together with its moved sidecar files, back to the source folder under its original filenames; repeated use steps back through the moves of the session in reverse order. Removals made in the slot view (FR-155, FR-156) are recorded on the same session undo stack, in order with the moves: undoing the removal of a Move slot copy moves the image and its moved sidecar files back into the Move slot's destination folder, undoing the removal of a verified managed copy copies the image again as in FR-044 to FR-046; the removal of a modified managed copy is not undoable. A restored image MUST be inserted into the image list (and, in the slot view, into its list) at its sorted position and become the current image. If an original filename in the source folder is occupied, or a moved file no longer exists at its recorded path, the undo MUST be aborted with an error (FR-090) and nothing MUST be changed, overwritten or deleted. Undo is limited to the current session and the currently open source folder; it is cleared when the folder is closed or another folder is opened or the application ends. There is no redo. Undo does not apply to the toggling of Copy slots in the main view; only the removals of the slot view are undoable (see above). If a name that an undo of a slot-view removal has to create in the destination folder is occupied, or the source file for a repeated copy no longer exists, that undo MUST be aborted in the same way. The limits MUST be explained in the help view (FR-086).
- **FR-125 — Moved files are protected (MUST):** The application MUST never delete a moved file, neither automatically nor through toggle off, reconciliation or destination folder deletion. Moved files count as foreign entries (glossary), so FR-104 never deletes a destination folder that contains moved files. Returning a moved file to the source folder through the slot view (FR-156) is a move, not a deletion.
- **FR-126 — Changing the mode (MUST):** The mode of a slot MAY be changed only while the copy register contains no managed copies for the slot's destination folder. Otherwise saving MUST be rejected with an error (FR-090) naming the folder, and the settings dialog MUST stay open. A changed mode applies only to future actions; existing copies and moved files are not touched.
- **FR-127 — Defaults for existing users (MUST):** When the global slot template or a destination profile created before version 0.8 is loaded, the slot `R` / `trash` (mode Move, bright red) MUST be added automatically if the key position `R` is not used in it, no slot has the destination folder name `trash` (compared as in FR-033) and fewer than 12 slots exist. Otherwise it stays unchanged. A slot added this way can be changed or removed like any other.

### 5.12 Image Panel

- **FR-130 — Image panel (MUST):** The main window MUST offer an image panel on its right side that lists the filenames of all images of the active image list in the current sort direction. The current image MUST be highlighted and scrolled into view. The panel shows no thumbnails. It MUST remain usable with 10,000 images (NFR-011) and MUST be updated after refresh, sort direction change, toggle, move and undo.
- **FR-131 — Show and hide (MUST):** The image panel MUST be collapsible and expandable with a visible control and with the key `F2`. The control is the last (rightmost) element of the top bar; its icon is a side-panel symbol that shows an opening panel while the panel is collapsed and a closing panel while it is expanded. After each start of the application it MUST be collapsed. Its state is not stored.
- **FR-132 — Jump to image (MUST):** Clicking an entry MUST make that image the current image. This triggers no file operation (FR-030).
- **FR-133 — Keyboard focus (MUST):** The image panel MUST NOT take over keyboard focus by clicking; arrow keys, slot keys and all other keys keep acting on the main view (FR-080, FR-084).
- **FR-134 — Selection stars (SHOULD):** For every image, the image panel SHOULD show up to three stars, each in the color of a slot whose destination folder contains a verified managed copy of the image (Copy slots, FR-072). If the image is selected in more than three slots, exactly three stars are shown (the first three in slot order), followed by an ellipsis indicator of three dots (`…`) to show that more selections exist. The slot names MUST be available as text (e.g. tooltip, NFR-021). Moved images are no longer listed (FR-123). The stars always refer to all Copy slots, also in the slot view.

### 5.13 Zoom

- **FR-140 — Zoom range (MUST):** The user MUST be able to zoom into the current image. The zoom level 100 % is the fit view (FR-020); the maximum is 800 %. Zoom-out below 100 % MUST NOT be possible.
- **FR-141 — Mouse wheel (MUST):** The mouse wheel over the image MUST zoom in and out around the position of the mouse pointer.
- **FR-142 — Zoom keys (MUST):** The keys that produce the characters `+` and `-` (including the numeric keypad) MUST zoom in and out around the image center. If such a key is assigned to a slot (FR-082), the slot action takes precedence and the key does not zoom. The zoom keys MUST NOT trigger when modifiers other than Shift are pressed, while a text field has focus or a dialog is open (FR-084).
- **FR-143 — Panning (MUST):** While zoomed in, the user MUST be able to move the visible section by dragging with the mouse. The image MUST NOT be movable completely out of the display area. Arrow keys keep navigating (FR-024).
- **FR-144 — Reset (MUST):** A double click on the image or `Ctrl+0` MUST reset the zoom to 100 %. The zoom MUST also be reset whenever another image becomes current (navigation, jump, move, undo, refresh), when the slot view is opened or left and when another folder is opened.
- **FR-145 — Detail (MUST):** At higher zoom levels the application MUST show the image with the detail of its original resolution, not an enlarged low-resolution version, as soon as it is available. Until then the interface MUST remain responsive (NFR-012). Replacing the displayed image by a version with more detail MUST NOT change the displayed size, the zoom level or the pan position; zooming out MUST always return exactly to the fit view (100 %).
- **FR-146 — Not persisted (MUST):** The zoom level and pan position MUST NOT be stored, neither in settings, profiles or the copy register nor in any image file (NFR-004).

### 5.14 Slot View

- **FR-150 — Slot view (MUST):** The slot view shows only the images of one slot's destination folder. For a Copy slot these are the images of the image list that have a verified managed copy in the destination folder. For a Move slot these are all supported images (FR-004 and FR-005 apply; subfolders are not scanned) directly in the destination folder, determined from the file system, also after a restart. A slot without a destination name, with a missing or faulty destination folder (FR-038) or without images cannot be opened; a brief message states the reason. The slot view is never stored: the application starts in the main view, and opening another source folder leaves the slot view.
- **FR-151 — Open and leave (MUST):** Users MUST be able to open the slot view of a slot with a left click on its tile in the slot bar, with `Ctrl` plus its slot key (physical position, FR-081) and with the entry “Show only this folder” of the tile's context menu (right mouse button). The same three ways, the key `Esc` and a click on the active tile leave it (context menu entry “Leave folder view”). Opening another slot while a slot view is active switches directly to that slot view. No control is added to the top bar. If the current image of the main view is in the new list it stays current, otherwise the first image of the list becomes current; on leaving, the image that was current in the main view becomes current again (FR-007 applies if it no longer exists). The zoom is reset (FR-144). `Ctrl+Z`, `Ctrl+O`, `Ctrl+0` and `Ctrl+,` keep their meaning (FR-083); a slot on one of these keys remains reachable by click or context menu.
- **FR-152 — Display in the slot view (MUST):** Current image, filename, progress text and bar (FR-028), selection count (FR-029) and image panel (FR-130) refer to the list of the slot view. The count shows the number of images in the slot view. Navigation, boundaries (FR-025), sort direction (FR-009), refresh (FR-007), zoom and fast navigation (FR-026, NFR-015) work as in the main view. The stars of the image panel (FR-134) still show the selections in all Copy slots.
- **FR-153 — Recognisability (MUST):** In the slot view a banner between the top bar and the image area MUST show, as text, the slot key, the destination name, the number of images and the hint for leaving and removing. The banner and the frame around the image area use the slot color; the active slot tile is emphasised and all other tiles are dimmed. The window background is not tinted. The banner and the frame MUST NOT cover the image area (FR-072) and MUST NOT rely on color alone (NFR-021). Dimmed tiles are inactive elements and are exempt from NFR-022.
- **FR-154 — Allowed actions (MUST):** In the slot view only the unmodified key of the active slot acts on the current image (FR-155, FR-156). The keys of other slots do not act and give brief feedback. Copying or moving to other destination folders is not available in the slot view. Navigation, zoom, `F1`, `F2`, `F5`, sorting, `Ctrl+Z` and the settings keep working. FR-051 and FR-052 apply.
- **FR-155 — Remove from a Copy slot (MUST):** The slot key of the active Copy slot removes the verified managed copy of the current image and of its sidecar files from the destination folder with the toggle-off behavior of FR-048 to FR-050 (including the confirmation for modified managed copies with “Cancel” preselected, FR-049). The source files stay unchanged. The removal of a verified managed copy is recorded for undo (FR-124); the removal of a modified managed copy is not.
- **FR-156 — Remove from a Move slot (MUST):** The slot key of the active Move slot moves the current image and its sidecar files back to the source folder under their original filenames, as a unit and without overwriting (procedure as undo, FR-124). Sidecar files that also belong to another image remaining in the destination folder stay there; a sidecar file whose name already exists byte-identically in the source folder is removed from the destination folder instead of moved. If an original name in the source folder is occupied by a different file, a moved file no longer exists or a file changed during the operation, nothing is changed and an error is shown (FR-090). The restored image is inserted into the image list at its sorted position (FR-124); no confirmation is asked and no sound plays. The operation is logged (FR-091) and, because it is derived from the file system, also works for images moved in an earlier session. The return is recorded for undo (FR-124): `Ctrl+Z` moves the image and the moved sidecar files back into the destination folder, never overwriting.
- **FR-157 — After removal (MUST):** After a successful removal the next image of the slot view becomes current (at the end of the list: the previous one) with brief feedback in the slot color (FR-056). If no image remains, the slot view stays open with an empty-state message and the hint to leave with `Esc` (FR-006 applies to navigation and slot actions). A failed removal leaves the current image unchanged (FR-058).
- **FR-158 — Concurrency (MUST):** Opening, switching, leaving, removal and undo are subject to FR-051 (one file operation at a time). While an operation is running the slot bar ignores clicks with brief feedback.

## 6. Non-functional Requirements

### 6.1 Data Safety and Privacy

- **NFR-001 — Permitted file operations (MUST):** The application MUST perform no write operation on the file system other than:

  | Location | Permitted operation |
  |---|---|
  | Source folder | Create a destination folder (FR-036); rename a destination folder of the active profile (FR-100, FR-101); remove an empty destination folder of the active profile (FR-104); remove an image and its sidecar files after they were safely moved into a destination folder by a Move slot (FR-121); restore them by undo (FR-124) or by removal from a Move slot in the slot view (FR-156). Nothing else. |
  | Destination folder | Create temporary files and managed copies (FR-046); create moved files (FR-121); delete own temporary files and managed copies (FR-046, FR-048, FR-049, FR-104); move moved files back to the source folder by undo (FR-124) or by removal in the slot view (FR-156); create moved files again by undoing such a removal (FR-124). |
  | Application data | Read and write application data and log files. |

  In particular, files in the source folder MUST never be modified, renamed or deleted, and MUST be moved only by a Move slot (FR-121), its undo (FR-124) or the removal of an image from a Move slot in the slot view (FR-156) and its undo; subfolders of the source folder that are not destination folders of the active profile MUST never be renamed or deleted; a destination folder MUST only be removed when it is empty; and no file outside the source folder and the application data MUST be changed.
- **NFR-002 — Stay inside the source folder (MUST):** Every path the application writes to MUST, after resolving symbolic links, junctions and aliases, lie inside the source folder (or the application data). Paths that resolve to a location outside MUST be rejected.
- **NFR-003 — No deletion without verification (MUST):** A file MUST be deleted only if it is a verified managed copy (FR-048, FR-104) or after explicit confirmation as a modified managed copy (FR-049). A folder MUST be deleted only if it is an empty destination folder of the active profile after confirmation (FR-103, FR-104). Uncertainty about a file's status MUST never be treated as permission to delete or overwrite. Moved files are never deleted by the application (FR-125); returning them is a move (FR-156).
- **NFR-004 — UI effects are not persisted (MUST):** Scaling, zoom level and pan position, rotation, color feedback, stars and other indicators exist only in the interface and MUST NOT be written into any image file.
- **NFR-005 — Local only (MUST):** The application MUST NOT send images, metadata, settings or logs over the network.

### 6.2 Performance

The following values are targets. They are verified on the developer's own computer; no formal reference hardware is defined for V1.

- **NFR-010 — Image change (SHOULD):** On a local drive, the next image SHOULD be displayed within 500 ms for JPEG files up to 20 MB. Preloading neighboring images is permitted, but only after navigation has come to rest (NFR-015).
- **NFR-011 — Folder size (SHOULD):** A source folder with 10,000 supported images SHOULD open and be navigable; the image list SHOULD be available within 5 s on a local drive.
- **NFR-012 — Responsiveness (MUST):** The interface MUST remain responsive while images are loaded and files are copied. Operations taking longer than about 1 s MUST show a busy indicator.
- **NFR-013 — Memory (SHOULD):** Memory use SHOULD NOT grow with the number of images viewed; decoded images not needed for display SHOULD be released.
- **NFR-014 — Network drives (SHOULD):** Network drives and removable media are not an explicit target for V1. Source folders on such drives SHOULD work; slow or lost connections MUST lead to error messages, not to data loss or a crash.
- **NFR-015 — Fast navigation (SHOULD):** When the user skips many images quickly (key repeat, repeated key presses or jumps in the image panel), the image on which the user comes to rest SHOULD be displayed within the time of NFR-010 after the last navigation input, independent of the number of skipped images. Skipped images MUST NOT be loaded or decoded for display, and neighbor preloading and slot status queries MUST wait until navigation has come to rest. Navigation MUST NOT write to the application data.

### 6.3 Usability and Accessibility

- **NFR-020 — Learnability (design goal):** The basic workflow (open folder, navigate, toggle slot) should be understandable without documentation, using the help view (FR-086). This is not formally tested.
- **NFR-021 — Not color alone (MUST):** Slot identity, selection status, slot states and slot modes MUST be recognizable without color perception (key, name, symbol or text in addition to color). This includes the stars in the image panel (FR-134) and the dark red default color of the slot `R`. It also includes the banner and the active slot tile of the slot view (FR-153).
- **NFR-022 — Legibility (MUST):** Text MUST have a contrast ratio of at least 4.5:1 against its background, including slot colors used as text or markers on the slot panel of the active theme (FR-088), such as the red of the default slot `R`. Inactive, dimmed elements (FR-153) and disabled controls are exempt.
- **NFR-023 — Focus (MUST):** The element with keyboard focus MUST be visibly marked.

### 6.4 Maintainability and Quality

- **NFR-030 — Separation (MUST):** User interface, application logic, application data storage and file access MUST be separated so that the application logic can be tested automatically without a visible window and without real user images.
- **NFR-031 — Extensibility (SHOULD):** Additional image formats, RAW extensions and sidecar rules SHOULD be addable by extending the fixed lists (FR-004, FR-043) without restructuring.
- **NFR-032 — Documentation (MUST):** Installation, usage, settings, supported formats (including on which platforms HEIC/HEIF is supported), keyboard shortcuts, test execution and known limitations MUST be documented in the repository.

### 6.5 Compatibility and Distribution

- **NFR-040 — Platforms (MUST):** All functional requirements MUST behave identically on Linux, Windows and macOS, in particular path handling, case-insensitive name comparison, key handling and application data location. The only permitted difference is the platform-dependent format support in FR-004. Minimum operating system versions are determined by the chosen implementation and MUST be documented, not prescribed here.
- **NFR-041 — Filenames (MUST):** Unicode filenames MUST be supported as far as the file system permits. Names MUST be compared after Unicode normalization.
- **NFR-042 — Robustness (MUST):** A single unreadable image or a single failed operation MUST NOT prevent working with the remaining images.
- **NFR-043 — Single instance per folder (MUST):** If a source folder is already open in another instance of the application, opening it again MUST be refused with a message. The lock MUST NOT be stored in the source folder.
- **NFR-044 — Distribution (MUST):** Releases are published as downloads on the project's GitHub page. V1 has no built-in update mechanism. Releases are not code-signed; the documentation MUST explain how to open an unsigned application on each platform.

## 7. Acceptance Criteria

V1 is accepted when all of the following pass on Linux, Windows and macOS:

1. Only files on the fixed format list appear in the image list; other files, hidden files, subfolders and symbolic links pointing outside are ignored (FR-003–FR-005). HEIC/HEIF files are always listed; where they cannot be decoded, an error is shown instead of the image (FR-004, FR-023).
2. Sorting is case-insensitive and natural (`IMG_2` before `IMG_10`); switching direction keeps the current image and updates progress (FR-008, FR-009).
3. `→` shows the next and `←` the previous image; navigation stops at both ends; the progress strip follows the position (FR-024, FR-025, FR-028).
4. Images are displayed according to their EXIF orientation; unreadable images show an error, can be skipped and can still be toggled in a slot (FR-021, FR-023).
5. An unnamed slot asks for a name; cancelling creates neither folder nor copy (FR-035).
6. `Best` and `best` are treated as the same destination folder; invalid names are rejected (FR-033, FR-034, FR-036).
7. Toggle on in a Copy slot creates byte-identical copies of the image and its sidecar files (`.xmp`, `.aae` and RAW files such as `.nef` with the same stem), including all EXIF/IPTC/XMP data; source files are unchanged (FR-043–FR-046).
8. Toggle off deletes exactly the verified managed copies from that destination; source files, other destinations and the (possibly empty) destination folder remain (FR-039, FR-048, FR-053).
9. A modified managed copy is deleted only after explicit confirmation; cancelling leaves it unchanged (FR-049).
10. A pre-existing same-name file in the destination is never overwritten or deleted and is reported as a conflict, also when the names differ only in case (FR-047).
11. An interrupted copy leaves no partial files (FR-046).
12. Holding a slot key toggles exactly once; activations during a running operation are ignored (FR-051).
13. Selection status is restored after restart; externally deleted copies are recognized as not selected (FR-050, FR-061, FR-070).
14. Default slot keys are at the physical positions of `W A S D` and trigger the correct slot on QWERTY, QWERTZ and AZERTY layouts; labels initially show `W A S D` and, after a key has been pressed once, show the character the active layout produces for it, also after a restart; slot keys with modifiers do not trigger (FR-031, FR-081, FR-082).
15. A new source folder receives the global slot template; another folder's profile is never applied automatically (FR-040, FR-041).
16. The sound plays only after a successful toggle on and can be switched off (FR-057).
17. Language can be switched between German, English and French; `F1` shows all shortcuts (FR-085, FR-086).
18. Missing application data is created on first start; damaged application data is kept and does not lead to deletions (FR-062, FR-063).
19. No path outside the source folder and the application data is written, including via symbolic links (NFR-001, NFR-002).
20. The log is valid JSON Lines and contains no image metadata (FR-091, FR-092).
21. Renaming a slot's destination folder renames the folder physically and keeps all files and the selection status of all images; if the new name is already taken (also when it differs only in case), nothing changes and an error is shown; a case-only change of the same folder is applied (FR-100, FR-101).
22. A rename interrupted between folder and register update is made consistent at the next start (FR-101).
23. A destination folder that is empty or contains only verified managed copies is deleted only after confirmation with “Cancel” preselected; cancelling changes nothing (FR-102–FR-104).
24. A destination folder with foreign entries (including hidden files, modified managed copies, moved files and subfolders) is neither changed nor deleted; its register entries are removed, the slot loses its destination name and a warning says the folder must be deleted manually (FR-102–FR-104).
25. The default profile has five slots `W A S D R`; `R` is named `trash`, is bright red, has the mode Move and can be renamed and reconfigured; the other four default slots have the mode Copy. Existing templates and profiles receive `R` / `trash` if the key and name are free and fewer than 12 slots exist (FR-031, FR-127).
26. A Move slot moves the image and its sidecar files into the destination folder, removes them from the source folder only after successful verification, shows the next image and updates progress and image panel without refresh; nothing is moved on a conflict (FR-121–FR-123).
27. `Ctrl+Z` moves the last moved image back and makes it current; it aborts without changes if the original name is occupied; after restart or folder change there is nothing to undo (FR-124).
28. A destination folder containing moved files is never deleted by the application; the mode of a slot cannot be changed while managed copies exist for its folder (FR-125, FR-126).
29. The image panel is collapsed at start, toggles with a button and `F2`, lists the active image list, jumps to the clicked image, never takes keyboard focus, handles 10,000 images and shows at most three stars in slot colors and a three-dot indicator when more selections exist (FR-130–FR-134).
30. Zoom works with mouse wheel (around the pointer) and with `+` / `-` (around the center), between 100 % and 800 %; drag pans; double click and `Ctrl+0` reset; any image change resets; a slot assigned to `+` or `-` wins over zoom; zooming out after a higher-resolution replacement returns exactly to 100 %; zoom is never stored (FR-140–FR-146).
31. Skipping many images quickly displays the image on which the user rests within the time of NFR-010 without loading the skipped images (FR-026, NFR-015).
32. A left click on a slot tile, `Ctrl`+slot key and the context menu open the slot view; `Esc`, a click on the active tile, `Ctrl`+slot key and the context menu leave it; the main image is current again afterwards (FR-151).
33. In the slot view progress, counter, image panel and image names refer only to the slot's images, the progress strip advances by 1/n per image, the stars still show all Copy slots (FR-152).
34. The slot view is recognisable by banner, frame and dimmed tiles without a tinted window background; no control was added to the top bar (FR-153).
35. The slot key of the active Copy slot removes the verified copy (confirmation for modified copies), the slot key of the active Move slot moves the image and its sidecar files back, nothing changes on a conflict, keys of other slots do nothing (FR-154–FR-157).
36. `Ctrl+Z` works in the slot view and the list is updated; a removal from a Copy or Move slot made in the slot view is undone by `Ctrl+Z` and the restored image is current again; the removal of a modified copy is not undoable (FR-124, FR-155, FR-156).
37. The settings offer System, Light and Dark; Light and Dark change all windows and icons immediately; System follows the operating system (FR-088, FR-089).
38. The top bar is a single row as specified in FR-090; the reconcile command is reachable from the drop-down menu of the settings button only; icon buttons have tooltips with their keys.
39. A thin full-width progress strip sits directly below the image; the information line shows “12 of 80 (15 %)” (FR-028).

## 8. Test Requirements

- **Unit tests:** format filter, sidecar matching (FR-043, including RAW extensions, shared stems and case variants), natural case-insensitive sorting in both directions, navigation and boundaries, slot and name validation, key conflict detection, profile/template handling, decision logic for toggle on / toggle off / conflict / modified copy, rename planning (occupied names, case-only renames, several renames in one save), classification of a destination folder before deletion (deletable / foreign entries / missing / faulty).
- **Integration tests with temporary folders:** byte-identical copying including EXIF camera, capture date and GPS fields; safe copy procedure with simulated failures; toggle off; shared sidecar copies; conflict protection with case variants; symbolic links pointing outside; externally deleted or modified copies; reconciliation without file changes; damaged and missing application data; renaming destination folders including occupied names, simulated failures, rollback of several renames and an interrupted rename; deleting destination folders in every case of FR-102, including an entry appearing between check and deletion; source folder unchanged after every test (checked by content hashes).
- **Additional tests (version 0.8):** slot mode in the profile model and its persistence, default profile with five slots, automatic addition of `R` / `trash` to old templates and profiles (key taken, name taken, 12 slots), mode change rejection, move with simulated failures and rollback, shared sidecar files, conflict protection, undo (occupied name, missing file, order, session limit), protection of moved files in destination folder deletion, image panel (focus, 10,000 entries, stars, dots for more than three selections, `F2`), zoom logic (limits, anchor point, reset, slot precedence of `+` / `-`, loading full resolution), fast navigation with an artificially slow decoder (only the resting image is decoded, no status queries during navigation), contrast of all default slot colors including the red of `R` against the slot panel.
- **Additional tests (version 0.9):** slot-view lists for Copy and Move slots (also after restart), empty and faulty destinations, switching between slot views, restoring the main image, navigation/progress/counter/stars in the slot view, removal from Copy slots incl. modified copy confirmation, return from Move slots incl. occupied name, missing file, changed file, shared sidecars, sidecar already in source, undo of removals from Copy and Move slots (order with ordinary move undo entries, conflicts, modified copy not undoable), `Ctrl+<slot key>` precedence of `Ctrl+Z/O/0/,`, zoom return to 100 % after full-resolution replacement, rightmost image-panel control with direction icons, wide progress bar.
- **Additional tests (version 0.10):** contrast of all theme color pairs and of adapted slot colors in both themes, theme setting persistence and migration of settings schema 1 and 2 to 3, theme switching at runtime, icon recoloring, top-bar structure and tooltips, progress percentage rules and progress strip geometry.
- **Manual tests per platform:** keyboard layouts (at least QWERTY, QWERTZ, AZERTY), `Ctrl+<slot key>` on all platforms (macOS: Cmd), key repeat, focus in text fields, all formats including HEIC where supported, EXIF orientation, sound, languages, help view, appearance.
- Automated tests MUST use generated or bundled test images, never the user's personal images.

## 9. Open Decisions

There are currently no open decisions.

## 10. Change History

| Version | Date | Change |
|---|---|---|
| 0.1 | 2026-10-15 | Initial structured requirements draft. |
| 0.2 | 2026-10-15 | Added extensible slots, persistent settings, sorting direction, selection indicators, optional sound, common image formats and Linux/Windows/macOS support. |
| 0.3 | 2026-10-15 | Clarified source-file protection, byte-identical copying, embedded metadata preservation, per-source-folder profiles, per-destination status and non-destructive metadata reconciliation. |
| 0.4 | 2026-10-16 | Replaced copy-only behavior with a per-slot toggle: first activation copies the image and matching sidecars; second activation removes only verified managed copies. |
| 0.5 | 2026-10-16 | HEIC/HEIF always listed; on platforms without decoding support an error is shown instead of the image (FR-004); slot actions stay available for undisplayable images (FR-023). Review results incorporated: glossary with managed/verified/modified copies, copy register and sidecar rules; navigation corrected (→ next, ← previous); permanent deletion on toggle off, confirmation for modified copies; safe copy procedure; one operation at a time; case-insensitive destination names; symbolic links pointing outside rejected; EXIF orientation; maximum of 12 slots; global slot template; physical key positions, unmodified slot keys; HEIC/HEIF platform-dependent and not a release criterion; RAW files and Live Photo videos are not copied as companion files; UI languages DE/EN/FR; help and shortcut overview; JSONL logging; dark design; GitHub distribution; decided items removed; restructured to remove redundancies and technology-specific statements. |
| 0.6 | 2026-10-16 | Slot key labels (FR-081): initially the US-QWERTY character, then the character learned from the first unmodified key press, persisted as a global setting (FR-060); known limitation documented. Acceptance criterion 14 adjusted accordingly. |
| 0.7 | 2026-10-21 | Destination folder management (Section 5.10): renaming a slot's destination name renames the folder physically and updates the copy register; occupied names abort with an error (FR-100, FR-101). Explicit deletion of a destination folder after confirmation with “Cancel” preselected, only if it is empty or contains only verified managed copies; with foreign entries the folder is kept, the stored information is removed and a warning is shown (FR-102–FR-104). Glossary term *foreign entry*; FR-032, FR-037, FR-039, NFR-001, NFR-003, acceptance criteria 21–24 and test requirements adjusted. |
| 0.8 | 2026-10-22 | Slot mode Copy/Move per slot and fifth default slot `R` / `trash` (Move, bright red) (FR-031, FR-120–FR-127, Section 5.11); undo of moves with `Ctrl+Z` for the session (FR-124); moved files protected and treated as foreign entries (FR-125, glossary, FR-102); image panel with jump, `F2`, selection stars (Section 5.12); zoom with wheel and `+` / `-` (Section 5.13); fast navigation without loading skipped images (FR-026, NFR-015); camera RAW files (e.g. `.nef`) are sidecar files (FR-043, NFR-031); more than three selections are shown as three stars plus dots (FR-134). Scope (3.1, 3.2), NFR-001, NFR-003, NFR-004, NFR-010, NFR-021, NFR-022, FR-007, FR-020, FR-024, FR-054, FR-056, FR-057, FR-083, FR-086, acceptance criteria 7, 8, 24–31 and test requirements adjusted. See ADR 0003. |
| 0.9 | 2026-12-18 | Slot view (Section 5.14, FR-150–FR-158): view of one slot's destination folder, removal from Copy and Move slots (return of moved images to the source folder), undo of removals with Ctrl+Z; opening by tile click, context menu and Ctrl+slot key; active image list for progress, count and image panel (FR-028, FR-029, FR-130); FR-082–FR-087, FR-124, FR-125, FR-131, FR-134, FR-144, FR-145, NFR-001, NFR-003, NFR-021, NFR-022, scope, glossary, acceptance criteria 29, 30, 32–36 and test requirements adjusted; change history ordered. See ADR 0004. |
| 0.10 | 2026-12-22 | Light theme and theme setting (FR-088, FR-089, FR-060); icon top bar with reconcile in the settings menu (FR-090, FR-007, FR-009, FR-070, FR-086, FR-131); thin full-width progress strip with percentage text (FR-028); NFR-022, acceptance criteria 37–39 and test requirements adjusted. See ADR 0005. |
