<?php
/**
 * Mirrors the public BookStack demo content that ARC-Bench's 19 BookStack screenshots show,
 * for a side-by-side check of which BookStack version ARC captured.
 *
 * Run inside the dev container, after copying this file to bookstack/storage/:
 *   php artisan tinker --execute='require "/app/storage/seed_arc_mirror.php";'
 *
 * Names, descriptions, owners and structure come from ARC's screenshots and from the public demo
 * (demo.bookstackapp.com, read as a guest on 16 Nov 2026). Timestamps are the demo's own, shifted
 * by one year, so that relative times in Nov 2026 read as they did in ARC's captures:
 * 17 Oct 2021 -> 17 Oct 2022 ("4 years ago"), 1 May 2022 -> 1 May 2023 ("3 years ago"),
 * 8 Nov 2022 -> 8 Nov 2023 ("3 years ago"). Page bodies are random lorem text.
 */

use BookStack\Activity\ActivityType;
use BookStack\Activity\CommentRepo;
use BookStack\Activity\Models\Activity;
use BookStack\Entities\Models\Entity;
use BookStack\Entities\Repos\BookRepo;
use BookStack\Entities\Repos\BookshelfRepo;
use BookStack\Entities\Repos\ChapterRepo;
use BookStack\Entities\Repos\PageRepo;
use BookStack\Permissions\JointPermissionBuilder;
use BookStack\Users\Models\Role;
use BookStack\Users\Models\User;
use BookStack\Users\UserRepo;
use Illuminate\Support\Carbon;
use Illuminate\Support\Facades\DB;
use Illuminate\Support\Str;

$admin = User::query()->where('email', 'admin@admin.com')->firstOrFail();
$editorRole = Role::query()->where('display_name', 'Editor')->first();
$adminRole = Role::getSystemRole('admin');

$mkUser = function (string $name, string $email) use ($editorRole): User {
    $user = User::query()->where('email', $email)->first()
        ?? app(UserRepo::class)->createWithoutActivity(['name' => $name, 'email' => $email, 'password' => Str::random(40)], true);
    if ($editorRole) {
        $user->roles()->syncWithoutDetaching([$editorRole->id]);
    }
    return $user->refresh();
};
$kate = $mkUser('Kate Basledon', 'kate.basledon@example.com');
$barry = $mkUser('Barry Jenkins', 'barry.jenkins@example.com');

$as = fn (User $u) => auth()->setUser($u);
$bookRepo = app(BookRepo::class);
$shelfRepo = app(BookshelfRepo::class);
$chapterRepo = app(ChapterRepo::class);
$pageRepo = app(PageRepo::class);
$T = fn (string $s): Carbon => Carbon::parse($s, 'UTC');
$para = fn (string $s): string => '<p>' . e($s) . '</p>';
$lorem = fn (int $n): string => implode('', array_map(fn ($p) => '<p>' . e($p) . '</p>', fake()->paragraphs($n)));

// Set an entity's timestamps and its activities': the first activity gets $created, later ones $updated.
$stamp = function (Entity $e, string $created, ?string $updated = null, ?User $updatedBy = null) use ($T): void {
    $updated = $updated ?? $created;
    $cols = ['created_at' => $T($created), 'updated_at' => $T($updated)];
    if ($updatedBy) {
        $cols['updated_by'] = $updatedBy->id;
    }
    DB::table($e->getTable())->where('id', $e->id)->update($cols);
    $acts = Activity::query()->where('loggable_type', $e->getMorphClass())->where('loggable_id', $e->id)->orderBy('id')->get();
    foreach ($acts as $i => $a) {
        $when = $T($i === 0 ? $created : $updated);
        DB::table('activities')->where('id', $a->id)->update(['created_at' => $when, 'updated_at' => $when]);
    }
};
$book = function (string $name, string $desc, string $created, ?string $updated = null) use ($bookRepo, $para, $stamp) {
    $b = $bookRepo->create(['name' => $name, 'description_html' => $para($desc)]);
    $stamp($b, $created, $updated);
    return $b->refresh();
};
$chapter = function ($parent, string $name, string $desc, string $created) use ($chapterRepo, $para, $stamp) {
    $c = $chapterRepo->create(['name' => $name, 'description_html' => $desc ? $para($desc) : ''], $parent);
    $stamp($c, $created);
    return $c->refresh();
};
$page = function ($parent, string $name, string $created, ?string $html = null) use ($pageRepo, $lorem, $stamp) {
    $draft = $pageRepo->getNewDraftPage($parent);
    $p = $pageRepo->publishDraft($draft, ['name' => $name, 'html' => $html ?? $lorem(6)]);
    $stamp($p, $created);
    return $p->refresh();
};
$updatePage = function ($p, string $created, string $updated, User $by) use ($pageRepo, $as, $stamp, $lorem) {
    $as($by);
    $pageRepo->update($p, ['name' => $p->name, 'html' => $lorem(6)]);
    $stamp($p->refresh(), $created, $updated, $by);
    return $p->refresh();
};

// BookStack Demo Site (Admin)
$as($admin);
$demoSite = $book('BookStack Demo Site', 'Details about this demo site and some pages to support showcasing what BookStack can do', '2022-10-17 10:56:00');
$loggingIn = $page($demoSite, 'Logging in to the demo site', '2022-10-17 10:57:00');
$mixed = $page($demoSite, 'Mixed Content Example Page', '2022-10-17 11:00:00',
    $para('Esse. Modi adipisci. Cupidatat adipisicing so inventore so non and nostrud nemo. Fugit. Magnam pariatur ut sed nemo.') . $lorem(5));

// Accounts Department (Kate Basledon)
$as($kate);
$accounts = $book('Accounts Department', 'All things to do with the accounts team', '2022-10-17 12:18:00');
$page($accounts, 'Tax Regulation', '2022-10-17 12:19:00');
$payroll = $page($accounts, 'Employee Payroll', '2022-10-17 12:19:10');
$updatePage($payroll, '2022-10-17 12:19:10', '2022-10-17 12:19:40', $kate);
$as($kate);
$page($accounts, 'Employee Pensions', '2022-10-17 12:21:00');
$page($accounts, 'UK Financial Regulation', '2022-10-17 12:22:00');
$pensions = $chapter($accounts, 'Pension Providers', 'Details on the various pension provides that are available', '2022-10-17 12:23:00');
$page($pensions, 'Last Leg Bunce Limited', '2022-10-17 12:24:00');
$page($pensions, 'Disappearing Treasures Ltd', '2022-10-17 12:25:00');
$page($pensions, 'HopeYouSaved Plc', '2022-10-17 12:25:30');

// IT Department (Admin)
$as($admin);
$it = $book('IT Department', 'All things for the IT team', '2022-10-17 12:27:00');
$servers = $chapter($it, 'Server Systems', 'Details of our available systems', '2022-10-17 12:28:00');

// Admins Only Book (Admin), visible to admins only
$aob = $book('Admins Only Book', 'This book and its contents has permissions set upon it to only show for admins.', '2022-10-17 12:35:00');
$adminPages = ['1.0 - Admins Intro', '1.1 - Admins Meet and Greet', '1.2 - Admin-Only Buffet Options', '1.3 - Admins Restructuring Plan',
    '1.4 - Admins Systems Control', '1.5 - Admins Company Takeover', '1.6 - Admin Takeover Success Party Planning', '1.6.1 - Admin Takeover Success Party Buffet Options'];
$aobPages = [];
foreach ($adminPages as $i => $name) {
    $aobPages[$name] = $page($aob, $name, sprintf('2022-10-17 12:%02d:00', 36 + $i), $i === 0 ? $lorem(12) : null);
}
$aob->permissions()->delete();
$aob->permissions()->createMany([
    ['role_id' => 0, 'view' => false, 'create' => false, 'update' => false, 'delete' => false],
    ['role_id' => $adminRole->id, 'view' => true, 'create' => true, 'update' => true, 'delete' => true],
]);
app(JointPermissionBuilder::class)->rebuildForEntity($aob->refresh());

// HR Information (Admin)
$hr = $book('HR Information', 'All things to do with HR at THECOMPANY LTD', '2022-10-17 12:46:00');
$enrichment = $page($hr, 'Employee Enrichment Activities', '2022-10-17 12:47:00');

// Internal Departments shelf (Barry Jenkins), later updated by Admin
$as($barry);
$internal = $shelfRepo->create(['name' => 'Internal Departments', 'description_html' => $para('The books relevant to specific departments within the company')], [$accounts->id, $it->id]);
$stamp($internal, '2022-10-17 12:53:00');

// New Starter Relevant shelf (Admin)
$as($admin);
$starter = $shelfRepo->create(['name' => 'New Starter Relevant', 'description_html' => $para('Books that new starters at the company should skim through')], [$hr->id, $demoSite->id]);
$stamp($starter, '2022-10-17 12:55:00');

// Dummy Content Book (Admin)
$dummy = $book('Dummy Content Book', 'A book with a lot of pages and chapters within', '2022-10-17 12:58:00', '2022-10-17 13:01:00');
foreach (['Chapter A', 'Chapter B'] as $j => $cn) {
    $c = $chapter($dummy, $cn, '', sprintf('2022-10-17 12:%02d:00', 58 + $j));
    foreach ([1, 2, 3] as $k) {
        $page($c, "$cn page $k", sprintf('2022-10-17 12:%02d:%02d', 58 + $j, 10 * $k));
    }
}

// Demo Content shelf (Kate Basledon)
$as($kate);
$demoShelf = $shelfRepo->create(['name' => 'Demo Content', 'description_html' => ''], [$demoSite->id, $dummy->id]);
$stamp($demoShelf, '2022-10-17 13:05:00');

// The 2022 additions, shifted to 2023 (Admin)
$as($admin);
$sales = $book('Sales Department', 'This is where the money is made. Contains loads of tips for getting those big old sales.', '2023-05-01 14:08:00');
$revenue = $page($sales, 'Generating Revenue', '2023-05-01 14:09:00');
$updatePage($revenue, '2023-05-01 14:09:00', '2023-05-01 14:10:00', $admin);
$as($admin);
$shelfRepo->update($internal, ['name' => $internal->name], [$accounts->id, $it->id, $sales->id]);
$prod = $page($servers, 'prod-linode-sparkjet', '2023-05-01 14:11:00');
$updatePage($prod, '2023-05-01 14:11:00', '2023-05-01 14:13:00', $admin);
$dev = $page($servers, 'dev-internal-sparklebike', '2023-05-01 14:14:00');
$updatePage($dev, '2023-05-01 14:14:00', '2023-05-01 14:16:00', $admin);
$as($admin);
$marketing = $book('Marketing Depertment', 'How do we reach our customers? With this great guidance of course!', '2023-05-01 14:18:00');
$page($marketing, 'Outbound Marketing Options', '2023-05-01 14:21:00');
$shelfRepo->update($internal->refresh(), ['name' => $internal->name], [$accounts->id, $it->id, $sales->id, $marketing->id]);
// Internal Departments: created by Barry; updated by Admin at 14:11 and 14:22
DB::table($internal->getTable())->where('id', $internal->id)->update(['created_at' => $T('2022-10-17 12:53:00'), 'updated_at' => $T('2023-05-01 14:22:00'), 'updated_by' => $admin->id]);
$shelfActs = Activity::query()->where('loggable_type', $internal->getMorphClass())->where('loggable_id', $internal->id)->orderBy('id')->get();
foreach ($shelfActs as $i => $a) {
    $when = $T([0 => '2022-10-17 12:53:00', 1 => '2023-05-01 14:11:00'][$i] ?? '2023-05-01 14:22:00');
    DB::table('activities')->where('id', $a->id)->update(['created_at' => $when, 'updated_at' => $when]);
}
// The later edit of "Logging in to the demo site", shifted from 8 Nov 2022
$updatePage($loggingIn, '2022-10-17 10:57:00', '2023-11-08 10:36:00', $admin);
$as($admin);

// Two comments by Admin on 1.0 - Admins Intro, 13 minutes before capture, without their activity entries
$intro = $aobPages['1.0 - Admins Intro'];
foreach ([1, 2] as $n) {
    $c = app(CommentRepo::class)->create($intro, '<p>طسشزشسزشز</p>', null, '');
    DB::table('comments')->where('id', $c->id)->update(['created_at' => now()->subMinutes(13), 'updated_at' => now()->subMinutes(13)]);
}
Activity::query()->whereIn('type', [ActivityType::COMMENT_CREATE, ActivityType::COMMENTED_ON])->delete();

// Drafts by Admin in Accounts Department: "This is a draft page" and an untouched "New Page"
$draft = $pageRepo->getNewDraftPage($accounts);
$pageRepo->updatePageDraft($draft, ['name' => 'This is a draft page',
    'html' => $para('This is a draft page. Since it has never been fully saved it will show only to the current user until it is saved.')]);
$newPageDraft = $pageRepo->getNewDraftPage($accounts);

// Favourites and views by Admin
foreach ([$aob, $mixed, $servers, $enrichment] as $e) {
    $e->favourites()->firstOrCreate(['user_id' => $admin->id]);
}
$viewCounts = [[$it, 10], [$demoSite, 9], [$accounts, 8], [$aob, 7], [$dummy, 6], [$hr, 5], [$marketing, 4], [$sales, 3],
    [$mixed, 6], [$servers, 5], [$enrichment, 4]];
foreach ($viewCounts as [$e, $n]) {
    $e->views()->updateOrCreate(['user_id' => $admin->id], ['views' => $n]);
}
// Recently viewed, newest first: 1.3, 1.2, 1.0, Internal Departments, IT Department
$recent = [$aobPages['1.3 - Admins Restructuring Plan'], $aobPages['1.2 - Admin-Only Buffet Options'], $intro, $internal, $it];
foreach ($recent as $i => $e) {
    $v = $e->views()->updateOrCreate(['user_id' => $admin->id], ['views' => max(1, (int) ($e->views()->where('user_id', $admin->id)->value('views') ?? 1))]);
    DB::table('views')->where('id', $v->id)->update(['updated_at' => now()->subMinutes(1 + $i)]);
}

// URLs for the capture script
$urls = [
    'book' => $accounts->getUrl(),
    'books' => url('/books'),
    'chapter' => $pensions->getUrl(),
    'create_book' => $internal->getUrl('/create-book'),
    'create_chapter' => $accounts->getUrl('/create-chapter'),
    'create_shelf' => url('/create-shelf'),
    'delete_book' => $accounts->getUrl('/delete'),
    'delete_draft' => $newPageDraft->getUrl('/delete'),
    'delete_shelves' => $internal->getUrl('/delete'),
    'edit_book' => $accounts->getUrl('/edit'),
    'edit_shelve' => $internal->getUrl('/edit'),
    'favourites' => url('/favourites'),
    'index_after_login' => url('/'),
    'page' => $intro->getUrl(),
    'page_draft' => $draft->refresh()->getUrl('/edit'),
    'shelf' => $demoShelf->getUrl(),
    'shelves' => $internal->getUrl(),
];
file_put_contents('/app/storage/arc-mirror-urls.json', json_encode($urls, JSON_PRETTY_PRINT | JSON_UNESCAPED_SLASHES));
echo "Seeded. URLs:\n" . json_encode($urls, JSON_PRETTY_PRINT | JSON_UNESCAPED_SLASHES) . "\n";
