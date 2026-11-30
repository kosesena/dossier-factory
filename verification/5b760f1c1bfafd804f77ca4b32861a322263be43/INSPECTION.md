# Focused inspection

Candidate: `5b760f1c1bfafd804f77ca4b32861a322263be43`. The broad Stage 2 sweep was completed in R3; this covers the changed code.

- `app/web/static/styles.css:150`: tablet ends at 1023 px and phone at 599 px, matching final D2-12. Half/quarter cards occupy one of two tablet columns; full/prominent cards may span both. Wrapping preserves candidate text and chips.
- `app/web/static/js/dom.js:30`: shared `emptyState` creates the state card and a useful secondary card while retaining the required marker. `dossierNotFound` at line 37 reuses it. Names and responsibilities are clear, and duplication is reduced.
- `screens/evidence.js:36`: field sections use half width; candidate ordering, testids, provenance and excerpts are unchanged. List, dossier and contested screens reuse the state helpers. Request, polling, race and retry logic is unchanged and independently regressed.
- `NOTES.md` records the layout check. Run workflow is unchanged; the exact candidate image was built successfully. No new maintainability requirement failure was found.

Actual screenshots were inspected for changed tablet layouts, evidence at 1280, and empty/missing states. Eleven of twelve main-route 375/1280 screenshots are byte-identical to the previously inspected R3 images (`screenshot-reuse.json`); evidence at 1280 is the exception and was inspected directly. Existing palette, typography, monograms, field hierarchy, visible excerpts and spending remain intact. New lavender aside cards reuse the established info colors.

Geometry covers all eleven requested screens/states at ten widths. The corrected 768 px login has two columns; old R3 CSS alone restores one column and is detected after the positive control. The candidate was not modified.
