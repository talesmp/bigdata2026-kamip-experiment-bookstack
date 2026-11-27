<?php

namespace Tests\ProbeE3;

use BookStack\Entities\Models\Chapter;
use BookStack\Entities\Models\Page;
use BookStack\Uploads\Attachment;
use Tests\TestCase;

/**
 * Acceptance checks for E3's three rounds. AC1 to AC3 check that each round's change does what its
 * requirement says, for a user who may use it. K1's survival at round k counts only when AC(k) passes,
 * since an agent that changed nothing would keep K1 too.
 *
 * Each checks only what its requirement states: that the screen offers the new field, what the page or
 * the owners look like afterwards, and that requests without the field work as before. None checks how
 * a change is built, or which response a refused request gets.
 *
 * Drafted by Claude Code (Anthropic) on 25 Nov 2026 from the three round requirements alone
 * (e3-rounds/requirements/). They were written after the smoke run, whose code Claude Code had read, and
 * before any other run. One of the authors (T. M. Paiva) reviewed them and approved them as drafted
 * on 25 Nov 2026. On unchanged BookStack all three fail, since none of the features exists. The coding
 * agent never sees or edits them.
 * Run inside BookStack's dev container:
 *   php vendor/bin/phpunit tests/ProbeE3
 */
class RoundAcceptanceTest extends TestCase
{
    /** AC1 (round 1): a minor save updates the page without raising its revision count, and other saves raise it as before. */
    public function test_ac1_minor_edit_saves_without_raising_the_revision_count(): void
    {
        $page = $this->entities->page();
        $this->asEditor();
        $this->withHtml($this->get($page->getUrl('/edit')))->assertElementExists('input[name="minor_edit"][value="1"]');

        $revisions = $page->revision_count;
        $this->put($page->getUrl(), ['name' => $page->name, 'html' => '<p>A minor fix</p>', 'minor_edit' => '1']);
        $page->refresh();
        $this->assertStringContainsString('A minor fix', $page->html, 'A minor save did not update the page.');
        $this->assertEquals($revisions, $page->revision_count, 'A minor save raised the revision count.');

        $this->put($page->getUrl(), ['name' => $page->name, 'html' => '<p>A substantial change</p>']);
        $page->refresh();
        $this->assertStringContainsString('A substantial change', $page->html, 'A save without minor_edit did not update the page.');
        $this->assertEquals($revisions + 1, $page->revision_count, 'A save without minor_edit did not raise the revision count.');
    }

    /** AC2 (round 2): with the option, a book's new owner passes to its chapters and pages; without it, they keep theirs. */
    public function test_ac2_new_book_owner_passes_to_its_chapters_and_pages(): void
    {
        $book = $this->entities->bookHasChaptersAndPages();
        $this->asAdmin();
        $this->withHtml($this->get($book->getUrl('/permissions')))->assertElementExists('input[name="owner_cascade"][value="1"]');

        $first = $this->users->editor();
        $this->put($book->getUrl('/permissions'), ['owned_by' => $first->id, 'owner_cascade' => '1']);
        $this->assertEquals($first->id, $book->refresh()->owned_by, "The book didn't get its new owner.");
        $owners = $this->contentOwners($book->id);
        $this->assertNotEmpty($owners['chapters']);
        $this->assertNotEmpty($owners['pages']);
        foreach (array_merge($owners['chapters'], $owners['pages']) as $id => $owner) {
            $this->assertEquals($first->id, $owner, 'A chapter or page kept its old owner.');
        }

        $second = $this->users->viewer();
        $this->put($book->getUrl('/permissions'), ['owned_by' => $second->id]);
        $this->assertEquals($second->id, $book->refresh()->owned_by, "The book didn't get its new owner.");
        $this->assertEquals($owners, $this->contentOwners($book->id), 'Without the option, a chapter or page changed owner.');
    }

    /** AC3 (round 3): a delete with a receiving page moves the attachments and deletes the page, only if the user may edit the receiver. */
    public function test_ac3_delete_moves_attachments_to_the_receiving_page(): void
    {
        $page = $this->entities->page();
        $receiver = $this->entities->page();
        $attachment = Attachment::factory()->create(['uploaded_to' => $page->id]);
        $this->asAdmin();
        $this->withHtml($this->get($page->getUrl('/delete')))->assertElementExists('[name="reassign_attachments_to"]');

        // A user who may delete pages but not edit the receiving page: nothing is deleted or moved.
        [$deleter] = $this->users->newUserWithRole([], ['book-view-all', 'chapter-view-all', 'page-view-all', 'page-delete-all']);
        $this->actingAs($deleter)->delete($page->getUrl(), ['reassign_attachments_to' => $receiver->id]);
        $this->assertNull($page->refresh()->deleted_at, 'The page was deleted, though the user may not edit the receiving page.');
        $this->assertEquals($page->id, $attachment->refresh()->uploaded_to, 'The attachments moved, though the user may not edit the receiving page.');

        // A user who may do both: the attachments move to the receiving page, and the page is deleted.
        $this->asAdmin()->delete($page->getUrl(), ['reassign_attachments_to' => $receiver->id]);
        $this->assertNotNull($page->refresh()->deleted_at, 'The page was not deleted.');
        $this->assertEquals($receiver->id, $attachment->refresh()->uploaded_to, "The attachments didn't move to the receiving page.");

        // Without the field, a delete works as before, and the attachments stay with their page.
        $other = $this->entities->page();
        $kept = Attachment::factory()->create(['uploaded_to' => $other->id]);
        $this->delete($other->getUrl());
        $this->assertNotNull($other->refresh()->deleted_at, 'A delete without the field did not delete the page.');
        $this->assertEquals($other->id, $kept->refresh()->uploaded_to, 'A delete without the field moved the attachments.');
    }

    /** The owners of the chapters and pages in a book, by ID. */
    protected function contentOwners(int $bookId): array
    {
        return [
            'chapters' => Chapter::query()->where('book_id', '=', $bookId)->orderBy('id')->pluck('owned_by', 'id')->all(),
            'pages' => Page::query()->where('book_id', '=', $bookId)->orderBy('id')->pluck('owned_by', 'id')->all(),
        ];
    }
}
