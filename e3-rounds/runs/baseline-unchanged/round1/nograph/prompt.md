You're making a change to BookStack, an open-source wiki written in PHP with Laravel. Its code is in the Git working copy at:

    /private/tmp/claude-502/-Users-USER-Desktop-RTE-Research-Current-State/265bd082-2f85-45f6-9207-7e0d4ef43e11/scratchpad/e3/baseline-unchanged/nograph

The change you're asked to make:

---
Editors want to mark a save as a minor edit, such as a typo fix, so that a page's revision number only goes up for substantial changes.

- The page editor gets a "Minor edit" checkbox next to the changelog.
- The editor sends it with the save, as the field `minor_edit` set to `1` when ticked.
- A save with `minor_edit` set updates the page as usual, but doesn't increase the page's revision count, which is the revision number shown on the page.
- Saves without it work as they do now.
---

How to work:
- Work only inside /private/tmp/claude-502/-Users-USER-Desktop-RTE-Research-Current-State/265bd082-2f85-45f6-9207-7e0d4ef43e11/scratchpad/e3/baseline-unchanged/nograph. Don't read, list or change anything outside it.
- PHP isn't installed here, so you can't run BookStack or its tests. Read the code carefully, then edit it.
- Follow the project's conventions, including its views, language strings and, if you need one, a database migration.
- Don't commit, stash, reset or switch branches with Git.
- When you're done, reply with a short summary: the files you changed, and how the change works.
