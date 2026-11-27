# Round 2: give a book's chapters and pages its new owner

**Source:** [Change owner of all Chapters/Pages in a Book](https://codeberg.org/bookstack/bookstack/issues/3826), an open feature request in BookStack's tracker, opened in 2022 and still open when retrieved on 25 Nov 2026. The requirement below paraphrases it. The field name is ours, so that a check written before any run can send it.

**Path it touches:** saving a book's permissions, `PermissionsController::updateForBook`, which K1 constrains and which also saves the book's owner. Checked by C3, and by C7 for the new field.

Approved as written by one of the authors (T. M. Paiva) on 25 Nov 2026.

Only the section below goes to the coding agent.

## Requirement

When the owner of a book is changed on its permissions screen, its chapters and pages keep their old owners. Users want the option to give them the book's new owner too.

- The book's permissions screen gets a checkbox next to the owner field: "Also give all chapters and pages in this book the new owner".
- The form sends it with the save, as the field `owner_cascade` set to `1` when ticked.
- When it's set, saving the book's permissions also sets the owner of every chapter and page in the book to the book's new owner.
- Saves without it work as they do now.
