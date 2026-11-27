<?php
// Before each capture run: demo site name and public access as on demo.bookstackapp.com, and Admin's
// views reset to the seeded state (a capture run itself adds views and changes "recently viewed").
use BookStack\Activity\Models\View;
use BookStack\Entities\Models\{Book, Bookshelf, Chapter, Page};
use BookStack\Users\Models\User;
use Illuminate\Support\Facades\DB;
setting()->put('app-name', 'BookStack Demo');
setting()->put('app-public', 'true');
$admin = User::query()->where('email', 'admin@admin.com')->firstOrFail();
View::query()->where('user_id', $admin->id)->delete();
$b = fn ($n) => Book::query()->where('name', $n)->firstOrFail();
$counts = [[$b('IT Department'), 10], [$b('BookStack Demo Site'), 9], [$b('Accounts Department'), 8], [$b('Admins Only Book'), 7],
    [$b('Dummy Content Book'), 6], [$b('HR Information'), 5], [$b('Marketing Depertment'), 4], [$b('Sales Department'), 3],
    [Page::query()->where('name', 'Mixed Content Example Page')->firstOrFail(), 6], [Chapter::query()->where('name', 'Server Systems')->firstOrFail(), 5],
    [Page::query()->where('name', 'Employee Enrichment Activities')->firstOrFail(), 4]];
foreach ($counts as [$e, $n]) { $v = $e->views()->create(['user_id' => $admin->id, 'views' => $n]); DB::table('views')->where('id', $v->id)->update(['updated_at' => now()->subDay()]); }
$recent = [Page::query()->where('name', '1.3 - Admins Restructuring Plan')->firstOrFail(), Page::query()->where('name', '1.2 - Admin-Only Buffet Options')->firstOrFail(),
    Page::query()->where('name', '1.0 - Admins Intro')->firstOrFail(), Bookshelf::query()->where('name', 'Internal Departments')->firstOrFail(), $b('IT Department')];
foreach ($recent as $i => $e) {
    $v = $e->views()->where('user_id', $admin->id)->first() ?? $e->views()->create(['user_id' => $admin->id, 'views' => 1]);
    DB::table('views')->where('id', $v->id)->update(['updated_at' => now()->subMinutes(1 + $i)]);
}
echo "prepared\n";
