# Tasks: Portal access, security model and portal shell

**Input**: `specs/002-portal-access/` (spec, plan, research, data-model, contracts, quickstart)
**Addon**: `addons/hr_portal_eg` (all paths below are relative to the repository root)
**Prerequisites**: spec 001 is implemented (skeleton, groups, flag `hpe_portal_enabled`, `HrPortal` base, layout
templates, `HpeTestCommon` / `HpeHttpCommon`, demo personas).

Format: `- [ ] T001 [P] [US1] Description with exact file path`. `[P]` = can run in parallel with other `[P]` tasks (different
files). `[STRONG]` = touches groups, ACL, record rules, `sudo()`, concurrency, report access or chatter filtering: implement or
review with a strong model. Every task: write the test first, see it fail for the right reason, implement, run the `Test:`
command, then `make test ADDON=hr_portal_eg` and `make lint`. Test command pattern:
`make test ADDON=hr_portal_eg TEST_TAGS=/hr_portal_eg:<Class>[.<method>]`. Test classes are
`@tagged("post_install", "-at_install")`; security classes add `"hpe_security"`. Names, messages and signatures come from
`contracts/methods.md`, `contracts/routes.md` and `data-model.md`; do not invent others. Every `sudo()` carries a `# sudo:`
comment. Fixture names come from spec 001: `company_a/b`, `employee_a/b` (company A), `employee_c` (company B), users `hpe_emp_a/b/c`
(`user_a/b/c`), `user_customer` (`hpe_customer`), `user_officer`, `user_manager`, `user_internal_plain`; helpers `_hpe_login`,
`_hpe_post`, `_hpe_csrf`, `assertHpeNotFound`, `assertRedirectsToLogin`, `assertCallKwDenied(login, model, method, args)`, `_hpe_env_as`.
Fixtures added by T002: `_hpe_make_employee(name, email, company=None, **vals)`, `officer_b` (HR officer of company B),
`_hpe_grant(officer, employee, **kw)`.

## Phase 1: Setup

- [X] T001 Update `addons/hr_portal_eg/__manifest__.py` `data` list in this order: `security/hr_portal_eg_security.xml`,
  `security/ir.model.access.csv`, `security/ir_rules.xml`, `views/hr_portal_access_wizard_views.xml`,
  `views/hr_employee_views.xml`, `views/res_config_settings_views.xml`, `views/menus.xml`, `views/portal_templates.xml`; add
  `web.assets_frontend` entry `hr_portal_eg/static/src/scss/hpe_portal.scss` (keep spec 001 entries). Create every new file
  as a valid empty `<odoo/>` (or a one-line comment for csv header and scss) and empty modules `models/res_users.py`,
  `models/hr_employee_access.py`, `models/hr_portal_access_wizard.py`, `models/res_company.py`,
  `models/res_config_settings.py` imported from `models/__init__.py`. `ir.model.access.csv` holds only the header line now.
  Test: `make test ADDON=hr_portal_eg` still passes (module installs, log clean).
- [X] T002 [P] Create `addons/hr_portal_eg/tests/common_access.py`: `HpeAccessMixin` (`_hpe_access_setup()` creates `officer_b`
  = user `hpe_officer_b` with groups `base.group_user` + `hr_portal_eg.group_hpe_officer` in company B and a plain
  internal user `hpe_noof` with `hr.group_hr_user` only; `_hpe_make_employee(name, email, company=None, **vals)` creates an
  employee with a work contact, no user, flag off; `_hpe_grant(officer, employee, **kw)` returns
  `employee.with_user(officer)._hpe_grant_portal_access(**kw)`), `HpeAccessCommon(HpeAccessMixin, HpeTestCommon)` and
  `HpeAccessHttpCommon(HpeAccessMixin, HpeHttpCommon)`. Add `from . import common_access` to `tests/__init__.py`.
  Test: smoke test `TestAccessFixtures.test_fixtures_exist` in `tests/test_access_fixtures.py` (both users exist, the
  made employee has no user).

## Phase 2: Security foundation (blocks everything else)

- [X] T003 [STRONG] [US7] Create `addons/hr_portal_eg/tests/test_access_matrix.py`, class `TestAccessMatrix(HpeAccessHttpCommon)`
  tagged `hpe_security`: `test_module_acl_rows` (rows of `ir.model.access` whose xml id is in module `hr_portal_eg`
  equal exactly `{access_hr_portal_access_wizard_officer}` and no row has `group_id` in `base.group_portal` or
  `group_hpe_employee`; fails until T016), `test_module_rules` (rules of the module are exactly
  `rule_hr_portal_access_wizard_company` and `rule_hr_portal_access_wizard_own`; none names the portal or employee group;
  fails until T016), `test_portal_rpc_denied` (subTest per model `hr.employee`, `hr.version`, `hr.department`, `hr.job`,
  `hr.work.location`, `hr.employee.public`, `res.groups`, `ir.model.access`, `ir.rule`, `hr.portal.access.wizard`:
  `assertCallKwDenied("hpe_emp_a", model, "search_read", [[]])`), `test_users_read_own_only` (RPC `search_read` of
  `res.users` as `hpe_emp_a` returns only her id; `read` of `employee_b`'s user is refused), `test_company_own_only` (`res.company`
  `search_read` as `hpe_emp_a` returns company A only), `test_customer_and_anonymous` (Sara gets the same denials;
  anonymous `call_kw` is refused). Test: `TestAccessMatrix`.
- [X] T004 [STRONG] [US4] Create `addons/hr_portal_eg/tests/test_res_users_protection.py`, class
  `TestResUsersProtection(HpeAccessHttpCommon)` tagged `hpe_security`. Values per field: use a dict `SAMPLE` mapping each of the currently 33
  names (the sentinel test `test_protected_fields_cover_hr_self_writeable` is the real rule) to a valid value (strings for chars, `False` for relational ones allowed by the field, a date for `visa_expire`,
  an integer for `km_home_work`). Tests: `test_each_protected_field_refused` (for each name: `with self.assertRaises(AccessError)`
  of `user_a.with_user(user_a).write({name: SAMPLE[name]})`, `subTest(field=name)`, then the employee value is unchanged),
  `test_message_is_fixed` (message equals "You are not allowed to change these details yourself. Please contact HR."),
  `test_rpc_work_location_refused` (authenticate `hpe_emp_a`, `make_jsonrpc_request("/web/dataset/call_kw/res.users/write",
  {"model": "res.users", "method": "write", "args": [[user_a.id], {"work_location_id": <home id>}], "kwargs": {}})` raises
  `JsonRpcException` with message `odoo.exceptions.AccessError`; `employee_a.work_location_id` is unchanged),
  `test_rpc_weekday_locations_refused` (the same RPC refusal for the seven `hr_homeworking` weekday locations),
  `test_mixed_request_refused` (protected + `lang` in one call writes nothing), `test_customer_refused` (Sara writes `phone`).
  Test: `TestResUsersProtection` (fails until T005).
- [X] T005 [STRONG] [US4] Implement `addons/hr_portal_eg/models/res_users.py` exactly as `contracts/methods.md` §3.1 with the frozenset
  `HPE_PORTAL_PROTECTED_USER_FIELDS` of `data-model.md` §5.5 (currently 33 names, sorted, one name per line; the sentinel test is the real rule) and the message through
  `self.env._()`. Resolves G-L1-008. Test: `TestResUsersProtection`.
- [X] T006 [STRONG] [US4] Extend `tests/test_res_users_protection.py` with class `TestResUsersProtectionSafety(HpeAccessHttpCommon)`:

  `test_lang_still_allowed` (portal employee writes `lang` through RPC, succeeds), `test_internal_user_still_writes_private`
  (`user_internal_plain` writes own `private_city` through the ORM as himself), `test_sudo_write_allowed` (`user_a.sudo().write({"phone": ...})`),
  `test_protected_fields_cover_hr_self_writeable` (asserts `HPE_PORTAL_PROTECTED_USER_FIELDS >= set(HR_WRITABLE_FIELDS)` and
  `>= set(self.env["res.users"]._get_employee_fields_to_sync())`; failure message says "extend
  HPE_PORTAL_PROTECTED_USER_FIELDS"), `test_protected_field_count` (currently 33; the sentinel test `test_protected_fields_cover_hr_self_writeable` is
  the real rule). Test: `TestResUsersProtectionSafety`.
- [X] T007 [STRONG] [US7] Test then implement the administrator membership: in `tests/test_access_matrix.py` add
  `test_admin_in_manager_group` (`base.user_admin` and `base.user_root` have `group_hpe_manager`); edit
  `addons/hr_portal_eg/security/hr_portal_eg_security.xml`: record `group_hpe_manager` gets `<field name="user_ids"
  eval="[(4, ref('base.user_root')), (4, ref('base.user_admin'))]"/>`. Test: `TestAccessMatrix.test_admin_in_manager_group`.

## Phase 3: User Story 1 - Grant portal access (P1)

- [X] T008 [US1] Create `addons/hr_portal_eg/tests/test_portal_state.py`, class `TestPortalState(HpeAccessCommon)`: `test_not_granted_default`,
  `test_active_state` (employee_a), `test_broken_when_group_missing` (remove `group_hpe_employee` from `user_a` with sudo, state `broken`),
  `test_broken_when_user_archived`, `test_archived_employee_not_granted`, `test_flag_requires_user` (writing the flag True on an
  employee without user raises `ValidationError` with the fixed message), `test_demo_personas_still_valid` (employees with the flag in the
  fixtures have users). Test: `TestPortalState`.
- [X] T009 [US1] Implement in `addons/hr_portal_eg/models/hr_employee_access.py` the field `hpe_portal_state`, `_compute_hpe_portal_state` and
  `_check_hpe_portal_user` of `data-model.md` §1.1 and §3.1 (class `HrEmployee`, `_inherit = "hr.employee"`; the sudo read of the user's groups has a
  `# sudo:` comment). Test: `TestPortalState`.
- [X] T010 [STRONG] [US1] Create `addons/hr_portal_eg/tests/test_grant_permissions.py`, class `TestGrantPermissions(HpeAccessHttpCommon)` tagged `hpe_security`:
  each of `user_a` (employee), `user_customer`, `user_internal_plain`, `hpe_noof` (HR user only), `officer_b` (other company) calling
  `employee.with_user(u).action_hpe_grant_portal_access()` and `_hpe_grant_portal_access()` raises `AccessError`
  (the last one by `subTest`); `test_rpc_grant_denied_for_employee` (`assertCallKwDenied("hpe_emp_a", "hr.employee",
  "action_hpe_grant_portal_access", [[employee_b.id]])`); `test_private_core_not_callable_by_rpc` (RPC call of `_hpe_grant_portal_access`
  is refused by Odoo for underscore methods); `test_officer_allowed` and `test_manager_allowed`; after every refusal the counts of
  users, groups membership and flags are equal to the snapshot taken before. Test: `TestGrantPermissions` (fails until T012).
- [X] T011 [STRONG] [US1] Create `addons/hr_portal_eg/tests/test_grant.py`, class `TestGrant(HpeAccessCommon)`: `test_new_user_is_portal` (employee with
  work email "New.Person@Example.com": result `created True`; user login "new.person@example.com"; `user._is_portal()`; not internal;
  `user.company_ids == employee.company_id`; groups equal portal group plus `group_hpe_employee` only; `employee.user_id == user`; flag True;
  `user.partner_id == employee.work_contact_id`; partner has no `parent_id`), `test_existing_internal_user_kept` (only `group_hpe_employee` added,
  every other group unchanged, still internal), `test_existing_portal_user_kept`, `test_idempotent` (second call: one user, one membership, no second
  note), `test_repairs_missing_group`, `test_grant_reaches_demo_state` (user groups and flag equal those of `employee_a` from the fixtures, G-L1-006),
  `test_refuse_archived_employee`, `test_refuse_no_email`, `test_refuse_invalid_email`, `test_refuse_login_taken` (user with that login, also archived),
  `test_refuse_partner_has_user`, `test_refuse_archived_user`, `test_refuse_company_mismatch`, `test_note_posted` (internal note, subtype `mail.mt_note`,
  text with the officer's name). Each refusal asserts the exact message of `data-model.md` §5.6 and that nothing changed. Test: `TestGrant` (fails until T012).
- [X] T012 [STRONG] [US1] Implement in `addons/hr_portal_eg/models/hr_employee_access.py`: `_hpe_check_officer`, `action_hpe_grant_portal_access`,
  `_hpe_grant_portal_access` steps 1 to 7 of `contracts/methods.md` §1.4 (no invitation yet; return dict with `created`, `invited False`,
  `invitation_failed False`). Every sudo has a `# sudo:` comment; the group id comes from `self.env.ref("hr_portal_eg.group_hpe_employee")` only.
  Test: `TestGrant`, `TestGrantPermissions`.
- [X] T013 [STRONG] [US1] Create `addons/hr_portal_eg/tests/test_grant_invitation.py`, class `TestGrantInvitation(HpeAccessCommon)`: patch
  `odoo.addons.auth_signup.models.res_users.ResUsers._action_reset_password` with `unittest.mock.patch.object`: `test_invitation_requested_once`
  (new user, option on: called once), `test_no_invitation_when_option_off`, `test_no_invitation_for_active_existing_user`, `test_invitation_for_never_logged_user`
  (`state == "new"`), `test_mail_failure_keeps_grant` (patch raises `UserError`: grant stays, result `invitation_failed True`, no address in the log
  via `assertLogs`), `test_no_reset_password_on_create` (no mail is created by `create`: `mail.mail` count unchanged without the patch). Test: `TestGrantInvitation`.
- [X] T014 [STRONG] [US1] Add step 8 (invitation, `user.sudo().with_context(create_user=True).action_reset_password()`, catch `UserError` only, `_logger.info`
  without address) to `_hpe_grant_portal_access` in `models/hr_employee_access.py` per `contracts/methods.md` §1.4. Test: `TestGrantInvitation`.
- [X] T015 [STRONG] [US1] Create `addons/hr_portal_eg/tests/test_grant_wizard.py`, class `TestGrantWizard(HpeAccessCommon)`: `test_action_opens_wizard` (returned dict, target `new`,
  context default employee), `test_login_prefilled_normalised`, `test_login_of_linked_user_shown`, `test_wizard_grant_new_user`, `test_wizard_notification` (client action
  `display_notification` with `next` `soft_reload`, message text per case), `test_wizard_denied_for_non_officer` (create refused for `user_a`, `hpe_noof`),
  `test_wizard_other_company_denied` (`officer_b` creates a wizard for `employee_a`: `AccessError` from the company rule), `test_wizard_own_only` (a second officer cannot read
  the first one's wizard record), `test_wizard_delete_not_allowed` (unlink refused, perm 0). Test: `TestGrantWizard` (fails until T016).
- [X] T016 [STRONG] [US1] Implement the wizard: `addons/hr_portal_eg/models/hr_portal_access_wizard.py` (`data-model.md` §2, `contracts/methods.md` §2),
  `security/ir.model.access.csv` (header plus the single row of `data-model.md` §5.2), `security/ir_rules.xml` (two rules of §5.3, `noupdate="1"`),
  `views/hr_portal_access_wizard_views.xml` (form of §6.1). Test: `TestGrantWizard`, `TestAccessMatrix.test_module_acl_rows`, `TestAccessMatrix.test_module_rules`.

## Phase 4: User Story 5 - Revoke access (P2)

- [X] T017 [STRONG] [US5] Create `addons/hr_portal_eg/tests/test_revoke.py`, class `TestRevoke(HpeAccessHttpCommon)`: `test_revoke_clears_flag_and_group`, `test_user_kept_active_and_type`
  (user active, still portal, login unchanged), `test_shared_user_keeps_group` (the same user linked to an employee of company A and one of company B, both flagged: revoking
  one keeps the group; revoking the second removes it), `test_idempotent`, `test_denied_for_non_officer` (`user_a`, `user_customer`, `hpe_noof`, `officer_b`: `AccessError`, state unchanged),
  `test_rpc_denied_for_employee`, `test_note_posted`, `test_notification_soft_reload`, `test_context_flag_ignored_for_non_su` (a caller passing `hpe_auto_revoke=True` without
  superuser still gets the officer check). Test: `TestRevoke` (fails until T018).
- [X] T018 [STRONG] [US5] Implement `_hpe_revoke_portal_access` and `action_hpe_revoke_portal_access` in `models/hr_employee_access.py` per `contracts/methods.md` §1.3 and §1.5.
  Test: `TestRevoke`.
- [X] T019 [STRONG] [US5] Add tests in `tests/test_revoke.py`, class `TestArchiveRevokes(HpeAccessCommon)`: `test_archive_revokes` (flag off, group removed, note with the archive text),
  `test_unarchive_does_not_restore`, `test_archive_without_flag_noop`, `test_archive_by_hr_user_without_officer_group` (archiving done by a user of `hr.group_hr_user` only still
  revokes: the hook runs as superuser), `test_other_write_does_not_revoke` (writing `name` leaves access). Test: `TestArchiveRevokes` (fails until T020).
- [X] T020 [STRONG] [US5] Implement the `write` override of `contracts/methods.md` §1.6 in `models/hr_employee_access.py` (call `super()` first, then revoke the previously flagged employees
  with `with_context(hpe_auto_revoke=True).sudo()`; `# sudo:` comment; `_hpe_revoke_portal_access` honours the context key only when `self.env.su`). Test: `TestArchiveRevokes`, `TestRevoke`.

## Phase 5: User Stories 2 and 3 - Portal shell (P1)

- [X] T021 [US2] Create `addons/hr_portal_eg/tests/test_portal_shell.py`, class `TestDashboardItems(HpeAccessCommon)`: patch `hr.employee._hpe_service_tiles` and `_hpe_dashboard_cards`
  (`mock.patch.object(type(self.env["hr.employee"]), ...)`): `test_sorted_by_sequence_then_key`, `test_external_url_dropped` (`https://evil.test`, `//evil.test`, `/web`, `javascript:x`, `None`),
  `test_bad_icon_defaults` (`"fa-x\" onclick=..."` becomes `fa-circle`), `test_missing_keys_use_defaults`, `test_empty_lists_return_empty_tuple_items`, `test_returns_tuple_of_two_lists`. Test: `TestDashboardItems`.
- [X] T022 [US2] Implement `_hpe_dashboard_items` and `_hpe_clean_tiles` plus constants `HPE_URL_PREFIX`, `HPE_ICON_PATTERN`, `HPE_DEFAULT_ICON` in `addons/hr_portal_eg/controllers/portal.py` per
  `contracts/methods.md` §5.1 and §5.2 (do not define `HPE_CARD_TONES` or try/except isolation: spec 006). Test: `TestDashboardItems`.
- [X] T023 [STRONG] [US3] In `tests/test_portal_shell.py` add class `TestPortalShellSecurity(HpeAccessHttpCommon)` tagged `hpe_security`: `test_anonymous_redirected_to_login`, `test_customer_redirected_with_notice`
  (303, `Location` ends `/my?hpe_notice=no_access`, followed page shows the message and no `portal_hpe_category`), `test_internal_without_flag_redirected`, `test_internal_with_flag_ok`,
  `test_mid_session_revoke` (login Mona, GET 200, officer revokes via `action_hpe_revoke_portal_access`, same session GET 303, `/my` 200 without the card, grant again: 200 without new login),
  `test_archive_blocks_next_request`, `test_group_removed_blocks`, `test_flag_cleared_blocks`, `test_dashboard_isolation` (Mona's page contains her name, never Youssef's or Ahmed's; Ahmed's page the reverse),
  `test_cache_header_no_store`, `test_post_not_allowed` (POST with CSRF is not 200). Test: `TestPortalShellSecurity` (fails until T024).
- [X] T024 [US2] Implement the route `hpe_dashboard` (decorator of `contracts/routes.md` §2) in `controllers/portal.py` replacing spec 001's minimal method, and the dashboard in
  `addons/hr_portal_eg/views/portal_templates.xml`: template `portal_hpe_dashboard` per `contracts/routes.md` §2 (welcome with `header` values, `t-out` everywhere, card and tile loops,
  replacing the simple `o_hpe_welcome` block of spec 001; empty state through `portal_hpe_empty_state` with the texts of `data-model.md` §5.6). Add to the same test file class `TestPortalShell(HpeAccessHttpCommon)` first: `test_welcome_values`,
  `test_tiles_order_and_links`, `test_badge_only_when_truthy`, `test_cards_two_per_row_and_tone_class`, `test_no_card_container_without_cards`, `test_empty_state_texts`, `test_title_html_escaped`,
  `test_company_b_header`. Test: `TestPortalShell`, `TestPortalShellSecurity`.
- [X] T025 [P] [US2] Extend `addons/hr_portal_eg/static/src/scss/hpe_portal.scss` (file created by 001) with the look of `docs/design/design-guide.md`: rules for `.o_hpe_card`,
  `.o_hpe_card_neutral|success|warning|danger`, `.o_hpe_tile` (block, centred, icon sizes of section 3 of the guide),
  `.o_hpe_nav`, and Odoo's header (`body:has(.o_hpe_page) header .navbar`, FR-027, copied from `docs/design/portal-level-1.html`), using logical properties only (`margin-inline-*`, `padding-inline-*`, `text-align: center`), no hard-coded left/right, no colours outside Bootstrap variables (Odoo 19 has no `bs-` prefix: `--border-color`).
  Test: `TestPortalShell.test_assets_compile` (GET `/my/ess` as Mona is 200 and `ir.asset` bundle `web.assets_frontend` builds: `self.env["ir.qweb"]._get_asset_bundle("web.assets_frontend").css()` does not raise).
- [X] T026 [US2] Add class `TestPortalNav(HpeAccessHttpCommon)` to `tests/test_portal_shell.py`: patch tiles with three items; a stub page rendered through `_hpe_render` with `page_key="b"` shows the nav with the same
  order as the grid and `active` only on key `b`; the dashboard page shows no nav; nav hidden when there are no tiles; tiles of `_hpe_render` pass through `_hpe_clean_tiles`. Test: `TestPortalNav` (fails until T027).
- [X] T027 [US2] Add template `portal_hpe_nav` to `views/portal_templates.xml` and inherit spec 001's `portal_hpe_layout` (xpath before `<t t-out="0"/>`, `t-if="hpe_page_key != 'dashboard' and hpe_nav_items"`); change
  `_hpe_render` in `controllers/portal.py` so `hpe_nav_items = self._hpe_sort_items(self._hpe_clean_tiles(employee._hpe_service_tiles()))` per `contracts/methods.md` §5.5.
  Header (FR-027): template `portal_hpe_header_avatar` inherits `portal.frontend_layout` and adds `<t t-set="_avatar" t-value="bool(hpe_page_key)"/>` inside the `portal.user_dropdown` call. Tests first, in `TestPortalNav`:
  `test_header_photo_on_our_pages` (`/my/ess` header has the `rounded-circle` image), `test_header_unchanged_elsewhere` (`/my` as `hpe_customer` has none). Test: `TestPortalNav`.
- [X] T028 [STRONG] [US3] Add class `TestMyHomeEntry(HpeAccessHttpCommon)` to `tests/test_portal_shell.py` tagged `hpe_security`: `test_card_for_employee` (id `portal_hpe_category`, link `/my/ess`, title "Employee Self-Service"),
  `test_no_card_for_customer`, `test_no_card_for_internal_without_flag`, `test_no_card_after_revoke_same_session` (card present, revoke, `/my` again without it, with the session counters cache populated by a first
  `/my/counters` call), `test_counters_route_unchanged` (JSON call `/my/counters` with `counters: []` returns no key of ours and does not error), `test_notice_still_shown`. Test: `TestMyHomeEntry` (fails until T029).
- [X] T029 [STRONG] [US3] Implement `_prepare_home_portal_values` override (`contracts/methods.md` §5.4) in `controllers/portal.py` and template `portal_hpe_my_home_entry` in `views/portal_templates.xml` (inherit
  `portal.portal_my_home`, xpath `//div[@id='portal_common_category']` position `before`; card as in `contracts/routes.md` §3, `portal.portal_docs_entry` with `config_card` true and no `placeholder_count`).
  Test: `TestMyHomeEntry`, `TestPortalShellSecurity.test_mid_session_revoke`.

## Phase 6: User Story 8 - Backend views and menus (P3)

- [X] T030 [US8] Create `addons/hr_portal_eg/tests/test_backend_views.py`, class `TestBackendViews(HpeAccessCommon)`: `test_form_has_buttons_and_badge` (`get_view` of `hr.view_employee_form` as officer contains
  the two button names and field `hpe_portal_state`; as `hpe_noof` the buttons are absent), `test_buttons_invisible_conditions` (arch contains the `invisible` expressions of `data-model.md` §6), `test_search_filters_exist`,
  `test_attention_filter_domain` (employee with flag and archived user is found, healthy one is not), `test_list_view_loads` (action `action_hpe_portal_access` list view), `test_menus_visible_for_officer_not_plain`
  (`ir.ui.menu` `_visible_menu_ids` as officer includes `menu_hpe_root`, `menu_hpe_portal_access`; plain internal user: neither; `menu_hpe_settings` only for manager). Test: `TestBackendViews` (fails until T031).
- [X] T031 [US8] Create `addons/hr_portal_eg/views/hr_employee_views.xml`: `hr_employee_view_form_hpe`, `hr_employee_view_search_hpe`, `hr_employee_view_list_hpe_access`, action `action_hpe_portal_access` exactly as
  `data-model.md` §6 (buttons `groups="hr_portal_eg.group_hpe_officer"`, `confirm` text). If the widget `many2one_avatar_user` fails the view test, use the plain field (research §3). Test: `TestBackendViews`.
- [X] T032 [US8] Create `addons/hr_portal_eg/views/menus.xml` with `menu_hpe_root`, `menu_hpe_portal_access`, `menu_hpe_settings` (groups and sequences of `data-model.md` §6; the settings menu points to `action_hpe_config_settings`
  defined in T035; until then keep `menu_hpe_settings` commented in the same file and enable it in T035). Test: `TestBackendViews.test_menus_visible_for_officer_not_plain`.

## Phase 7: User Story 6 - Settings app (P2)

- [X] T033 [US6] Create `addons/hr_portal_eg/tests/test_settings.py`, class `TestSettings(HpeAccessCommon)`: `test_defaults` (`hpe_show_wage False`, `hpe_max_upload_mb 10`), `test_company_scoped` (settings record for company B
  with `with_company`, execute as the administrator: only company B changes), `test_upload_range` (0 and 26 raise `ValidationError` with the fixed message in `mute_logger("odoo.sql_db")`/constraint; 1 and 25 pass),
  `test_view_has_app_and_blocks` (`get_view` of `res.config.settings` contains `//app[@name='hr_portal_eg']`, blocks `hpe_contract_block` and `hpe_uploads_block`, settings `hpe_show_wage_setting`, `hpe_max_upload_setting`),
  `test_view_extensible` (a temporary inherit view with xpath `//app[@name='hr_portal_eg']` position `inside` applies), `test_manager_not_admin_cannot_save` (a manager without `base.group_erp_manager` gets `AccessError`,
  documents G-L1-021), `test_max_upload_bytes` (`employee._hpe_max_upload_bytes() == 10 * 1048576`; after a change 5). Test: `TestSettings` (fails until T034).
- [X] T034 [US6] Implement `models/res_company.py` (fields and `models.Constraint` of `data-model.md` §1.2), `models/res_config_settings.py` (§1.3) and `_hpe_max_upload_bytes` in `models/hr_employee_access.py`
  (`contracts/methods.md` §1.8, `# sudo:` comment). Test: `TestSettings`.
- [X] T035 [US6] Create `addons/hr_portal_eg/views/res_config_settings_views.xml`: view `res_config_settings_view_form` (priority 90, §6.2) and action `action_hpe_config_settings`; enable `menu_hpe_settings` in `views/menus.xml`.
  Test: `TestSettings`, `TestBackendViews`.

## Phase 8: Cross-cutting security proof and polish

- [ ] T036 [STRONG] [US7] Create `addons/hr_portal_eg/tests/test_isolation.py`, class `TestIsolation(HpeAccessHttpCommon)` tagged `hpe_security`: `test_employee_cannot_use_other_employee_ids` (no 002 route takes an id; assert by
  scanning `HrPortal` routes of this addon whose rule contains a path converter: none), `test_company_a_officer_cannot_grant_company_b` (`HttpCase` flow through `call_kw` as `hpe_officer_a`: `AccessError`),
  `test_company_b_employee_sees_only_own_header`, `test_grant_never_sets_parent_id` (G-L1-029), `test_shared_partner_not_exposed` (two employees, work contacts without parent: `res.users` read as one never returns the other),
  `test_wizard_not_listed_for_portal` (`ir.model` access), `test_revoked_user_rpc_still_denied` (after revoke every RPC denial of T003 still holds). Test: `TestIsolation`.
- [ ] T037 [P] Run the full quickstart (`specs/002-portal-access/quickstart.md`) on a demo database, fix any step that does not match, and run `make lint`, `make test ADDON=hr_portal_eg` and
  `make test ADDON=hr_portal_eg TEST_TAGS=hpe_security`; confirm coverage of the files of this spec is at least 90% (`make coverage` or the project command of spec 001). Record the
  coverage number in the pull request description. Test: the commands above all pass.

## Definition of done

- [ ] Every task above is checked and its `Test:` passes; `make test ADDON=hr_portal_eg` and `make lint` are clean.
- [ ] `make test ADDON=hr_portal_eg TEST_TAGS=hpe_security` passes (all `[STRONG]` tests tagged).
- [ ] G-L1-008 closed: the protected list (currently 33; the sentinel test is the real rule), the message and the RPC tests exist (T004 to T006); G-L1-090 is resolved and the gap file says resolved.
- [ ] The addon has exactly one access row and two record rules; none for `base.group_portal` or `group_hpe_employee` (T003).
- [ ] No `sudo()` without a `# sudo:` comment; no template placeholder or leftover marker anywhere in the spec files.
- [ ] A revoked user is refused on the next `/my/ess` request in a live session (T023) and loses the `/my` card (T028).
- [ ] Spec 001, 004, 005, 006 tests still pass (no name they use was changed).
- [ ] Quickstart executed once on `hrp_demo` (T037); coverage of this spec's code is at least 90%.
- [ ] Gaps G-L1-020 to G-L1-029 reviewed; the answers that change behaviour are reflected in the code or the docs.
