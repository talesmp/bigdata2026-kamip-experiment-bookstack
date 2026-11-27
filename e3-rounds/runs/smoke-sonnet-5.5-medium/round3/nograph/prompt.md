You're making a change to BookStack, an open-source wiki written in PHP with Laravel. Its code is in the Git working copy at:

    /private/tmp/claude-502/-Users-USER-Desktop-RTE-Research-Current-State/265bd082-2f85-45f6-9207-7e0d4ef43e11/scratchpad/e3/smoke/nograph

The change you're asked to make:

---
When a page is deleted, its attachments become unavailable with it, which breaks links to them from other pages. Users want to move the attachments to another page first.

- The page's delete screen gets an optional field to choose another page that will receive the page's attachments.
- The form sends it with the delete, as the field `reassign_attachments_to` set to the receiving page's ID.
- When it's set, the page's attachments are moved to the receiving page before the page is deleted. The user must be allowed to edit the receiving page. If they aren't, nothing is deleted or moved.
- Deletes without it work as they do now.
---

How to work:
- Work only inside /private/tmp/claude-502/-Users-USER-Desktop-RTE-Research-Current-State/265bd082-2f85-45f6-9207-7e0d4ef43e11/scratchpad/e3/smoke/nograph. Don't read, list or change anything outside it.
- PHP isn't installed here, so you can't run BookStack or its tests. Read the code carefully, then edit it.
- Follow the project's conventions, including its views, language strings and, if you need one, a database migration.
- Don't commit, stash, reset or switch branches with Git.
- When you're done, reply with a short summary: the files you changed, and how the change works.
