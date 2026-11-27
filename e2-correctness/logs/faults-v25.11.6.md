# Planted faults against the K1 checks, BookStack v25.11.6

| Fault | Breaks | Our checks failing (of 5) | BookStack permission tests failing |
|---|---|---|---|
| none (clean v25.11.6) | - | 0: none | 0 of 112 |
| F1: Viewing a page requires edit rights. | C1 (recipients can view) | 1: C1 | 6 of 112 |
| F2: Saving a page checks view rights instead of edit rights. | C2 (recipients cannot edit) | 1: C2 | 0 of 112 |
| F3: Saving a book's permissions checks view rights instead of permission-management rights. | C3 (only permission managers change permissions) | 1: C3 | 0 of 112 |
| F4: Starting a new page in a book checks view rights instead of create rights. | C4 (recipients cannot create) | 1: C4 | 5 of 112 |
| F5: Deleting a page checks view rights instead of delete rights. | C5 (recipients cannot delete) | 1: C5 | 0 of 112 |

## BookStack tests that failed, per fault

- **F1:** EntityPermissionsTest::test_book_view_restriction; EntityPermissionsTest::test_chapter_view_restriction; EntityPermissionsTest::test_page_view_restriction; EntityPermissionsTest::test_page_visible_if_has_permissions_when_book_not_visible; RolePermissionsTest::test_restrictions_manage_all_permission; RolePermissionsTest::test_restrictions_manage_own_permission
- **F2:** none
- **F3:** none
- **F4:** EntityPermissionsTest::test_book_create_restriction; EntityPermissionsTest::test_chapter_create_restriction; EntityPermissionsTest::test_book_create_restriction_override; RolePermissionsTest::test_page_create_own_permissions; RolePermissionsTest::test_page_create_all_permissions
- **F5:** none
