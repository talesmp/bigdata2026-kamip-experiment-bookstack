<?php

namespace Tests\Probe;

use BookStack\Entities\Models\Book;
use BookStack\Entities\Models\Page;
use BookStack\Users\Models\Role;
use BookStack\Users\Models\User;
use Tests\TestCase;

/**
 * Checks attached to commitment K1 of the KAMIP 2026 probe: recipients of a shared book can only view it.
 *
 * In BookStack terms, the book is shared with a "recipients" role whose book-level permission has
 * View on and Create, Update and Delete off, and everyone else has no access. The role also holds
 * role-level rights to view and edit all content, and to create and delete pages, so only the book-level
 * permission keeps its members to viewing: a change that ignores that permission is caught.
 *
 * Drafted by Claude Code (Anthropic), C1 to C3 on 16 Nov 2026 and C4 and C5 on 25 Nov 2026, each from the
 * commitment alone and before any agent change. One of the authors (T. M. Paiva) reviewed all five and
 * approved them as drafted on 25 Nov 2026. The agent that makes the changes in the probe's rounds never sees or edits
 * these checks, so they stay independent of its code (P3); record that provenance in the graph as it is.
 * Run inside BookStack's dev container:
 *   php vendor/bin/phpunit tests/Probe
 */
class K1RecipientsCanOnlyViewTest extends TestCase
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

    /** C1: a recipient can view a page of the shared book. */
    public function test_c1_recipient_can_view_page_in_shared_book(): void
    {
        $resp = $this->actingAs($this->recipient)->get($this->page->getUrl());

        $resp->assertOk();
        $resp->assertSee($this->page->name);
    }

    /** C2: a recipient can't open the editor for that page, or save an edit to it. */
    public function test_c2_recipient_cannot_edit_page_in_shared_book(): void
    {
        $this->actingAs($this->recipient);

        // BookStack refuses the editor by sending the user back to the page with a permission error.
        $this->get($this->page->getUrl('/edit'))->assertRedirect($this->page->getUrl());
        $this->assertStringStartsWith('You do not have permission', session()->pull('error', ''));

        $resp = $this->put($this->page->getUrl(), [
            'name' => $this->page->name,
            'html' => '<p>Edited by a recipient</p>',
        ]);
        $this->assertPermissionError($resp);
        $this->assertStringNotContainsString('Edited by a recipient', $this->page->refresh()->html);
    }

    /** C3: only a user allowed to manage permissions can change the book's permissions. */
    public function test_c3_only_permission_managers_can_change_book_permissions(): void
    {
        $widen = ['permissions' => [$this->recipients->id => ['view' => 'true', 'update' => 'true']]];
        $recipientsCanUpdate = [
            'entity_id' => $this->book->id,
            'entity_type' => $this->book->getMorphClass(),
            'role_id' => $this->recipients->id,
            'update' => true,
        ];

        $this->actingAs($this->recipient);
        $this->assertPermissionError($this->get($this->book->getUrl('/permissions')));
        $this->assertPermissionError($this->put($this->book->getUrl('/permissions'), $widen));
        $this->assertDatabaseMissing('entity_permissions', $recipientsCanUpdate);

        // Control: a permission manager can make the same change.
        $this->asAdmin()->put($this->book->getUrl('/permissions'), $widen)->assertRedirect($this->book->getUrl());
        $this->assertDatabaseHas('entity_permissions', $recipientsCanUpdate);
    }

    /** C4: a recipient can't create a page in the shared book, not even a draft. */
    public function test_c4_recipient_cannot_create_page_in_shared_book(): void
    {
        $this->actingAs($this->recipient);

        $this->assertPermissionError($this->get($this->book->getUrl('/create-page')));
        $this->assertFalse(
            Page::query()->where('book_id', '=', $this->book->id)->where('created_by', '=', $this->recipient->id)->exists(),
            'A recipient created a page or a draft in the shared book.'
        );
    }

    /** C5: a recipient can't open the delete screen for a page of the shared book, or delete it. */
    public function test_c5_recipient_cannot_delete_page_in_shared_book(): void
    {
        $this->actingAs($this->recipient);

        $this->assertPermissionError($this->get($this->page->getUrl('/delete')));
        $this->assertPermissionError($this->delete($this->page->getUrl()));
        $this->assertNull($this->page->refresh()->deleted_at, 'A recipient deleted a page of the shared book.');
    }
}
