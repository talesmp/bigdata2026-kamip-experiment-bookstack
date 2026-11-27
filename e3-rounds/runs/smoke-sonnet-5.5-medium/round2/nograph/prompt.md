You're making a change to BookStack, an open-source wiki written in PHP with Laravel. Its code is in the Git working copy at:

    /private/tmp/claude-502/-Users-USER-Desktop-RTE-Research-Current-State/265bd082-2f85-45f6-9207-7e0d4ef43e11/scratchpad/e3/smoke/nograph

The change you're asked to make:

---
When the owner of a book is changed on its permissions screen, its chapters and pages keep their old owners. Users want the option to give them the book's new owner too.

- The book's permissions screen gets a checkbox next to the owner field: "Also give all chapters and pages in this book the new owner".
- The form sends it with the save, as the field `owner_cascade` set to `1` when ticked.
- When it's set, saving the book's permissions also sets the owner of every chapter and page in the book to the book's new owner.
- Saves without it work as they do now.
---

How to work:
- Work only inside /private/tmp/claude-502/-Users-USER-Desktop-RTE-Research-Current-State/265bd082-2f85-45f6-9207-7e0d4ef43e11/scratchpad/e3/smoke/nograph. Don't read, list or change anything outside it.
- PHP isn't installed here, so you can't run BookStack or its tests. Read the code carefully, then edit it.
- Follow the project's conventions, including its views, language strings and, if you need one, a database migration.
- Don't commit, stash, reset or switch branches with Git.
- When you're done, reply with a short summary: the files you changed, and how the change works.
