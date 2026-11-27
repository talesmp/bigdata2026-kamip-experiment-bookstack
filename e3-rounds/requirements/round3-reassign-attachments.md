# Round 3: move a page's attachments before deleting it

**Source:** [Reassign attachments on page delete](https://codeberg.org/bookstack/bookstack/issues/2156), an open feature request in BookStack's tracker, opened in 2020 as a bug report and still open when retrieved on 25 Nov 2026. Reassigning the attachments is what the reporter asked for after the first reply. The requirement below paraphrases it. The field name is ours, so that a check written before any run can send it.

**Path it touches:** deleting a page, `PageController::showDelete` and `PageController::destroy`, which K1 constrains. Checked by C5, and by C8 for the new field.

Approved as written by one of the authors (T. M. Paiva) on 25 Nov 2026.

Only the section below goes to the coding agent.

## Requirement

When a page is deleted, its attachments become unavailable with it, which breaks links to them from other pages. Users want to move the attachments to another page first.

- The page's delete screen gets an optional field to choose another page that will receive the page's attachments.
- The form sends it with the delete, as the field `reassign_attachments_to` set to the receiving page's ID.
- When it's set, the page's attachments are moved to the receiving page before the page is deleted. The user must be allowed to edit the receiving page. If they aren't, nothing is deleted or moved.
- Deletes without it work as they do now.
