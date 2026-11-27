# Whole BookStack test suite against planted faults, v25.11.6

Clean tree: 1428 tests, 1 failing without any fault (ImageTest::test_gif_thumbnail_generation).

| Fault | BookStack tests newly failing | Our checks failing |
|---|---|---|
| F1: Viewing a page requires edit rights. | 14 of 1423 (EntityPermissionsTest::test_book_view_restriction; EntityPermissionsTest::test_chapter_view_restriction; EntityPermissionsTest::test_page_view_restriction; EntityPermissionsTest::test_page_visible_if_has_permissions_when_book_not_visible; ExportUiTest::test_export_option_only_visible_and_accessible_with_permission; PageRevisionTest::test_revision_count_shown_in_page_meta; PageRevisionTest::test_revision_links_visible_to_viewer; PageTest::test_page_can_be_copied_without_edit_permission; PublicActionTest::test_chapters_viewable; RoleManagementTest::test_role_permission_removal; RolePermissionsTest::test_restrictions_manage_all_permission; RolePermissionsTest::test_restrictions_manage_own_permission; TagTest::test_parent_tag_classes_not_visible_if_cannot_see_parent; WatchTest::test_watch_action_only_shows_with_permission) | C1 |
| F2: Saving a page checks view rights instead of edit rights. | 0 of 1423 | C2 |
| F3: Saving a book's permissions checks view rights instead of permission-management rights. | 0 of 1423 | C3 |
| F4: Starting a new page in a book checks view rights instead of create rights. | 5 of 1423 (EntityPermissionsTest::test_book_create_restriction; EntityPermissionsTest::test_book_create_restriction_override; EntityPermissionsTest::test_chapter_create_restriction; RolePermissionsTest::test_page_create_all_permissions; RolePermissionsTest::test_page_create_own_permissions) | C4 |
| F5: Deleting a page checks view rights instead of delete rights. | 0 of 1423 | C5 |
