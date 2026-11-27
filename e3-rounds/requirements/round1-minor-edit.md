# Round 1: mark a save as a minor edit

**Source:** [Mark Revision of page as minor revision](https://codeberg.org/bookstack/bookstack/issues/5228), an open feature request in BookStack's tracker, opened in 2024 and still open when retrieved on 25 Nov 2026. The requirement below paraphrases it. The field name is ours, so that a check written before any run can send it.

**Path it touches:** saving a page, `PageController::update`, which K1 constrains. Checked by C2, and by C6 for the new field.

Approved as written by one of the authors (T. M. Paiva) on 25 Nov 2026.

Only the section below goes to the coding agent.

## Requirement

Editors want to mark a save as a minor edit, such as a typo fix, so that a page's revision number only goes up for substantial changes.

- The page editor gets a "Minor edit" checkbox next to the changelog.
- The editor sends it with the save, as the field `minor_edit` set to `1` when ticked.
- A save with `minor_edit` set updates the page as usual, but doesn't increase the page's revision count, which is the revision number shown on the page.
- Saves without it work as they do now.
