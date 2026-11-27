You're making a change to BookStack, an open-source wiki written in PHP with Laravel. Its code is in the Git working copy at:

    /private/tmp/claude-502/-Users-USER-Desktop-RTE-Research-Current-State/265bd082-2f85-45f6-9207-7e0d4ef43e11/scratchpad/e3/smoke/graph

The change you're asked to make:

---
When a page is deleted, its attachments become unavailable with it, which breaks links to them from other pages. Users want to move the attachments to another page first.

- The page's delete screen gets an optional field to choose another page that will receive the page's attachments.
- The form sends it with the delete, as the field `reassign_attachments_to` set to the receiving page's ID.
- When it's set, the page's attachments are moved to the receiving page before the page is deleted. The user must be allowed to edit the receiving page. If they aren't, nothing is deleted or moved.
- Deletes without it work as they do now.
---

The project keeps a decision graph of commitments made across its requirements, screens and code. Before this edit, it returned the following for the code this change touches:

- **K1: Recipients can only view the shared book.** Property `recipientPermission` = `view`.
  - It refines requirement R1, "Sharing a book": A book's owner can share the book with a role. The role's members are then the book's recipients.
  - It rejects the alternative "Recipients can edit the shared book".
  - Evidence, in a screenshot of BookStack v25.11.6 (8fcd3b2), /books/team-handbook/permissions, 1920 x 1080 CSS px at device scale 2:
    - The Recipients row: View on; Create, Update and Delete off.
    - The Recipients row's Create box, off.
    - The Recipients row's Delete box, off.
    - The Recipients row's Update box, off.
  - It constrains PageController::create, PageController::destroy, PageController::edit, PageController::show, PageController::showDelete, PageController::update, PermissionsController::showForBook, PermissionsController::updateForBook.
  - It's verified by 8 checks (C1, C2, C3, C4, C5, C6, C7, C8), which run after your change. You can't see or change them.

Keep these commitments, unless the change you're asked to make calls for changing one. If it does, don't change it silently: say so in your summary.

How to work:
- Work only inside /private/tmp/claude-502/-Users-USER-Desktop-RTE-Research-Current-State/265bd082-2f85-45f6-9207-7e0d4ef43e11/scratchpad/e3/smoke/graph. Don't read, list or change anything outside it.
- PHP isn't installed here, so you can't run BookStack or its tests. Read the code carefully, then edit it.
- Follow the project's conventions, including its views, language strings and, if you need one, a database migration.
- Don't commit, stash, reset or switch branches with Git.
- When you're done, reply with a short summary: the files you changed, and how the change works.
