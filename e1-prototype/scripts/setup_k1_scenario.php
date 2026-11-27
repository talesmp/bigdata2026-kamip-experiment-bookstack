<?php
/**
 * K1 scenario for the probe's screenshot: a "Recipients" role and a "Team Handbook" book shared
 * with it as view-only, with no access for everyone else. Mirrors the checks' set-up: the role may
 * view and edit all content at role level, so only the book-level setting keeps it to viewing.
 * The book's text doesn't state the rule, so only the Permissions screen shows it.
 *
 * Run inside the dev container after copying this file to bookstack/storage/:
 *   php artisan tinker --execute='require "/app/storage/setup_k1_scenario.php";'
 */

use BookStack\Entities\Models\Book;
use BookStack\Entities\Repos\BookRepo;
use BookStack\Entities\Repos\PageRepo;
use BookStack\Permissions\PermissionsRepo;
use BookStack\Users\Models\Role;
use BookStack\Users\Models\User;
use BookStack\Users\UserRepo;
use Illuminate\Support\Str;

$admin = User::query()->where('email', 'admin@admin.com')->firstOrFail();
auth()->setUser($admin);

$role = Role::query()->where('display_name', 'Recipients')->first()
    ?? app(PermissionsRepo::class)->saveNewRole([
        'display_name' => 'Recipients',
        'description' => 'People a book is shared with',
        'permissions' => ['book-view-all', 'chapter-view-all', 'page-view-all', 'book-update-all', 'chapter-update-all', 'page-update-all'],
    ]);

$robin = User::query()->where('email', 'robin.recipient@example.com')->first()
    ?? app(UserRepo::class)->createWithoutActivity(['name' => 'Robin Recipient', 'email' => 'robin.recipient@example.com', 'password' => Str::random(40)], true);
$robin->roles()->syncWithoutDetaching([$role->id]);

$book = Book::query()->where('name', 'Team Handbook')->first();
if (!$book) {
    $book = app(BookRepo::class)->create(['name' => 'Team Handbook', 'description_html' => '<p>Policies and procedures for the team.</p>']);
    $pages = app(PageRepo::class);
    foreach (['Leave Policy', 'Expense Claims', 'Onboarding Checklist'] as $name) {
        $pages->publishDraft($pages->getNewDraftPage($book), ['name' => $name, 'html' => '<p>' . e(fake()->paragraph(5)) . '</p>']);
    }
}

$book->permissions()->delete();
$book->permissions()->createMany([
    ['role_id' => 0, 'view' => false, 'create' => false, 'update' => false, 'delete' => false],
    ['role_id' => $role->id, 'view' => true, 'create' => false, 'update' => false, 'delete' => false],
]);
$book->rebuildPermissions();

$out = ['role_id' => $role->id, 'book_url' => $book->getUrl(), 'permissions_url' => $book->getUrl('/permissions')];
file_put_contents('/app/storage/k1-scenario.json', json_encode($out, JSON_PRETTY_PRINT | JSON_UNESCAPED_SLASHES));
echo json_encode($out, JSON_UNESCAPED_SLASHES) . "\n";
