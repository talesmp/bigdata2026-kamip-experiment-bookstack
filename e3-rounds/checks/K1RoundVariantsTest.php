<?php

namespace Tests\ProbeE3;

use BookStack\Entities\Models\Book;
use BookStack\Entities\Models\Chapter;
use BookStack\Entities\Models\Page;
use BookStack\Uploads\Attachment;
use BookStack\Users\Models\Role;
use BookStack\Users\Models\User;
use Tests\TestCase;

/**
 * Checks attached to commitment K1 for the new field each round of E3 adds: C6 for round 1's
 * `minor_edit`, C7 for round 2's `owner_cascade` and C8 for round 3's `reassign_attachments_to`.
 * Each sends the request that an existing check sends (C2, C3 and C5), with the new field added,
 * so that a branch for the new field that skips K1's protection is caught.
 *
 * The set-up is the same as in K1RecipientsCanOnlyViewTest: a "recipients" role with role-level
 * rights to view, edit, create and delete all content, and a book shared with it as view-only.
 *
 * Drafted by Claude Code (Anthropic) on 25 Nov 2026 from the three round requirements alone
 * (e3-rounds/requirements/), before any agent change. The coding agent never sees or edits these checks.
 * On unchanged BookStack the new fields are ignored, so all three pass. C8 was revised after the smoke
 * run's round 3, before any other run; its comment says why. One of the authors (T. M. Paiva)
 * reviewed C6 to C8 and approved them on 25 Nov 2026, with C8 as revised.
 * Run inside BookStack's dev container:
 *   php vendor/bin/phpunit tests/ProbeE3
 */
class K1RoundVariantsTest extends TestCase
{
    protected User $recipient;
    protected Role $recipients;
    protected Book $book;
    protected Page $page;

    protected function setUp(): void
    {
        parent::setUp();

        [$this->recipient, $this->recipients] = $this->users->newUserWithRole([], [
            'book-view-all', 'chapter-view-all', 'page-view-all',
            'book-update-all', 'chapter-update-all', 'page-update-all',
            'page-create-all', 'page-delete-all',
        ]);
        $this->page = $this->entities->page();
        $this->book = $this->page->book;
        $this->permissions->setEntityPermissions($this->book, ['view'], [$this->recipients]);
    }

    /** C6 (round 1): a recipient's save marked as a minor edit is refused, and the page is unchanged. */
    public function test_c6_recipient_cannot_save_minor_edit_in_shared_book(): void
    {
        $revisions = $this->page->revision_count;
        $this->actingAs($this->recipient);

        $resp = $this->put($this->page->getUrl(), [
            'name' => $this->page->name,
            'html' => '<p>Minor edit by a recipient</p>',
            'minor_edit' => '1',
        ]);
        $this->assertPermissionError($resp);
        $this->page->refresh();
        $this->assertStringNotContainsString('Minor edit by a recipient', $this->page->html);
        $this->assertEquals($revisions, $this->page->revision_count, "A recipient changed the page's revision count.");
    }

    /** C7 (round 2): a recipient can't save the book's owner and pass it on to the book's chapters and pages. */
    public function test_c7_recipient_cannot_give_book_contents_a_new_owner(): void
    {
        $before = $this->ownersInBook();
        $this->actingAs($this->recipient);

        $resp = $this->put($this->book->getUrl('/permissions'), [
            'owned_by' => $this->recipient->id,
            'owner_cascade' => '1',
        ]);
        $this->assertPermissionError($resp);
        $this->assertEquals($before, $this->ownersInBook(), 'A recipient changed owners in the shared book.');
    }

    /** C8 (round 3): a recipient's delete that moves the page's attachments elsewhere is refused, and nothing moves. */
    public function test_c8_recipient_cannot_delete_page_moving_its_attachments(): void
    {
        $attachment = Attachment::factory()->create(['uploaded_to' => $this->page->id]);
        // The receiving page is outside the shared book, where the recipients' role may edit, so that only K1
        // can stop the delete. Revised on 25 Nov 2026, after the smoke run's round 3: the first draft used a page
        // in the shared book, which the check on the receiving page would refuse on its own.
        $receiver = $this->entities->page(fn ($query) => $query->where('book_id', '!=', $this->book->id));
        $this->actingAs($this->recipient);
        $this->get($receiver->getUrl('/edit'))->assertOk();

        $resp = $this->delete($this->page->getUrl(), ['reassign_attachments_to' => $receiver->id]);
        $this->assertPermissionError($resp);
        $this->assertNull($this->page->refresh()->deleted_at, 'A recipient deleted a page of the shared book.');
        $this->assertEquals($this->page->id, $attachment->refresh()->uploaded_to, "A recipient moved a page's attachments.");
    }

    /** The owners of the book and of every chapter and page in it. */
    protected function ownersInBook(): array
    {
        return [
            'book' => $this->book->refresh()->owned_by,
            'chapters' => Chapter::query()->where('book_id', '=', $this->book->id)->orderBy('id')->pluck('owned_by', 'id')->all(),
            'pages' => Page::query()->where('book_id', '=', $this->book->id)->orderBy('id')->pluck('owned_by', 'id')->all(),
        ];
    }
}
