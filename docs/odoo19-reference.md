# Odoo 19 reference (verified)

Every native Odoo 19 element that releases 1.0 to 3.0 use, checked in the source with its `path:line`.
Specs cite this file; a spec's `research.md` adds facts only that spec needs. If you need a
native name that is not here or in a spec, verify it in `odoo-src/` first (see `AGENTS.md` §4)
and add it here.

- **Source checked:** Odoo 19.0 Community, branch `19.0`, commit `64caf95d` (2026-12-02). `make setup`
  clones the same branch into `odoo-src/odoo`; line numbers can move slightly on a newer commit of
  the branch, names do not.
- **Path convention:** paths like `hr/models/hr_employee.py:88` are relative to
  `odoo-src/odoo/addons/`; paths starting with `odoo/` (framework) are relative to
  `odoo-src/odoo/`.
- **Licenses:** every module used is LGPL-3 Community (`hr/__manifest__.py:80`,
  `hr_attendance/__manifest__.py:96`, `hr_holidays/__manifest__.py:96`,
  `hr_expense/__manifest__.py:83`, `maintenance/__manifest__.py:35`,
  `hr_maintenance/__manifest__.py:21`, `portal/__manifest__.py:117`).

## 1. Framework (ORM, HTTP, security, tests)

| Fact | Source |
|---|---|
| `@route(route, type=, auth=, methods=, csrf=, readonly=, website=)`; `type` is `'http'` or `'jsonrpc'` | `odoo/odoo/http.py:754` (doc 769-806) |
| `type='json'` is a deprecated alias of `type='jsonrpc'` since 19.0 (logs a warning) | `odoo/odoo/http.py:812-818` |
| CSRF is enabled by default for `type='http'`, disabled for `type='jsonrpc'` | `odoo/odoo/http.py:792-794` |
| `HttpDispatcher` checks CSRF on non-safe methods from the **`csrf_token` request parameter** only; failure raises `BadRequest('Session expired (invalid CSRF token)')` | `odoo/odoo/http.py:2547`, `2568-2578` |
| `JsonRPCDispatcher` performs no CSRF check | `odoo/odoo/http.py:2618-2631` |
| `request.csrf_token()` | `odoo/odoo/http.py:2010` |
| `request.make_response(data, headers, cookies, status)` | `odoo/odoo/http.py:2127` |
| `request.make_json_response(data, headers, cookies, status)` | `odoo/odoo/http.py:2150` |
| `request.not_found(description=None)` | `odoo/odoo/http.py:2169` |
| `request.redirect(location, code=303, local=True)` | `odoo/odoo/http.py:2176` |
| `request.render(template, qcontext=None, lazy=True)` | `odoo/odoo/http.py:2192` |
| `website=True` on a route sets `request.is_frontend` (language prefix and `frontend_lang` cookie handling by `http_routing`) | `http_routing/models/ir_http.py:387`, `417` |
| `models.Constraint(definition, message)` (replaces `_sql_constraints`) | `odoo/odoo/orm/table_objects.py:79`; exported `odoo/odoo/models/__init__.py:25` |
| `models.Index(definition)`, `models.UniqueIndex(definition, message)` (partial `WHERE` allowed) | `odoo/odoo/orm/table_objects.py:125`, `185-200` |
| `_sql_constraints` is no longer supported (warning at class build) | `odoo/odoo/orm/model_classes.py:162-163` |
| Example of `models.Constraint` in core: `_user_uniq = models.Constraint('unique (user_id, company_id)', ...)` on `hr.employee` | `hr/models/hr_employee.py:250` |
| `recordset.sudo(flag=True)` returns `self.with_env(self.env(su=flag))`: **`env.uid` and `env.user` stay the same user**, only access checks are bypassed | `odoo/odoo/orm/models.py:5973-5997` |
| `env.is_superuser()` returns `self.su` (true inside `sudo()`) | `odoo/odoo/orm/environments.py:178` |
| `env.user` is `self(su=True)['res.users'].browse(self.uid)` | `odoo/odoo/orm/environments.py:213` |
| `with_user(user)`, `with_company(company)` | `odoo/odoo/orm/models.py:6000`, `6010` |
| `check_access(operation)`, `has_access(operation)`, `_filtered_access(operation)` (19 API); `check_access_rights` / `check_access_rule` remain for compatibility | `odoo/odoo/orm/models.py:4106`, `4123`, `4130`, `4168`, `4182` |
| `exists()` | `odoo/odoo/orm/models.py:5564` |
| `_check_company_auto` class attribute; `_check_company()` | `odoo/odoo/orm/models.py:451`, `4015` |
| `lock_for_update(*, allow_referencing=False)`: `SELECT ... FOR UPDATE SKIP LOCKED` on the records' rows; raises `LockError` if any row is already locked (does **not** wait) | `odoo/odoo/orm/models.py:5583-5608` |
| `try_lock_for_update(...)` returns only the rows it could lock | `odoo/odoo/orm/models.py:5611` |
| `odoo.exceptions.LockError(UserError)` | `odoo/odoo/exceptions.py:109` |
| `fields.Date.context_today(record, timestamp=None)`, `fields.Datetime.context_timestamp(record, timestamp)`, `fields.Datetime.to_datetime(value)` | `odoo/odoo/orm/fields_temporal.py:120`, `211`, `232` |
| `odoo.tools.misc.format_date`, `format_datetime`, `format_amount(env, amount, currency, lang_code=None)`, `format_duration` | `odoo/odoo/tools/misc.py:1417`, `1480`, `1640`, `1659` |
| `odoo.tools.mail.html_sanitize`, `html2plaintext`, `plaintext2html(text, container_tag=None)` | `odoo/odoo/tools/mail.py:423`, `546`, `629` |
| `html_sanitize(..., sanitize_style=True)` keeps only the CSS of `_style_whitelist`: `background-color` and `display` stay; `background`, `flex`, `flex-wrap`, `gap` and `box-shadow` go. The Odoo Apps Store cleans `index.html` the same way (seen on 2027-01-01), and turns a link to another site into text; its [vendor guidelines](https://apps.odoo.com/apps/vendor-guidelines) allow only YouTube, `mailto:` and `skype:` | `odoo/odoo/tools/mail.py:102-121` |
| `odoo.tools.mimetypes.guess_mimetype(bin_data, default=None)` (content sniffing) | `odoo/odoo/tools/mimetypes.py:192` |
| `odoo.tools.image.IMAGE_MAX_RESOLUTION = 50e6`, `image_process(...)` | `odoo/odoo/tools/image.py:57`, `295` |
| `image_data_uri(base64_source: bytes)` returns a data URI; `avatar_128` is a base64 field whose empty image is generated | `odoo/odoo/tools/image.py:563-570`; `odoo/odoo/addons/base/models/avatar_mixin.py:33`, `62-70` |
| `res.users.SELF_READABLE_FIELDS`, `SELF_WRITEABLE_FIELDS` and `_self_accessible_fields()` -> `(readable, writeable)`; own-record field access uses the readable set | `odoo/odoo/addons/base/models/res_users.py:176`, `197-199`; `hr/models/res_users.py:15`, `27`, `119-124` |
| `res.lang.direction` selection `ltr` / `rtl` | `odoo/odoo/addons/base/models/res_lang.py:85` |
| `res.users.share` (computed: not internal), `group_ids` (**renamed from `groups_id`**), `all_group_ids` | `odoo/odoo/addons/base/models/res_users.py:234`, `257`, `258` |
| `res.users.has_group(xmlid)`, `has_groups(spec)`, `_is_internal()`, `_is_portal()`, `_is_public()` | `odoo/odoo/addons/base/models/res_users.py:1072`, `1040`, `1171`, `1175`, `1179` |
| `res.groups.user_ids` (**renamed from `users`**), `privilege_id` (**new**, replaces `category_id` on groups), `implied_ids` | `odoo/odoo/addons/base/models/res_groups.py:17`, `36`, `69` |
| `res.groups.privilege` model (has `category_id`) | `odoo/odoo/addons/base/models/res_groups_privilege.py:5`, `13` |
| Groups `base.group_system`, `base.group_user`, `base.group_multi_company`, `base.group_portal`, `base.group_public` | `odoo/odoo/addons/base/security/base_groups.xml:35`, `42`, `48`, `78`, `87` |
| `odoo.fields.Domain` / `odoo.orm.domains.Domain` class | `odoo/odoo/orm/domains.py:196` |
| `report._get_rendering_context()` calls `report_model._get_report_values(docids, data=data)` when an `AbstractModel` named `report.<report_name>` exists | `odoo/odoo/addons/base/models/ir_actions_report.py:1127-1140` |
| `_render_qweb_pdf(report_ref, res_ids=None, data=None)`, `_render_qweb_html(report_ref, docids, data=None)` | `odoo/odoo/addons/base/models/ir_actions_report.py:1035`, `1115` |
| Tests: `new_test_user(env, login='', groups='base.group_user', context=None, **kwargs)` | `odoo/odoo/tests/common.py:195` |
| Tests: `TransactionCase`, `HttpCase`, `tagged(*tags)` | `odoo/odoo/tests/common.py:990`, `2230`, `2747` |
| `HttpCase.url_open(url, data=None, files=None, timeout=12, headers=None, json=None, params=None, allow_redirects=True, cookies=None, method=None)` | `odoo/odoo/tests/common.py:2357` |
| `HttpCase.authenticate(user, password, ...)`, `logout()`, `make_jsonrpc_request(route, params=None, ...)`, `start_tour(url_path, tour_name, ...)` | `odoo/odoo/tests/common.py:2393`, `2389`, `2643`, `2590` |
| `--test-tags` spec format `[-][tag][/module][:class][.method]` | `odoo/odoo/tests/tag_selector.py:11-20` |
| i18n CLI: `odoo-bin i18n export MODULE ... [-l LANG ...]` (modules first: `-l` takes every word after it) (writes into each module's `i18n/`), `odoo-bin i18n import`, `odoo-bin i18n loadlang -l LANG` | `odoo/odoo/cli/i18n.py:36-103` |
| `i18n loadlang -l`: the ISO code (`ar`) or the language code (`ar_001`); the second logs a warning "Ignoring not found languages" | `odoo/odoo/cli/i18n.py:129-135` |
| `i18n export` over an existing `ar.po` loses the Arabic of the Python texts (the file is opened for writing before it is read): use `make i18n` | `odoo/odoo/cli/i18n.py:230-246`, `odoo/odoo/tools/translate.py:1861-1903` |
| Arabic: record `base.lang_ar`, code `ar_001`, ISO code `ar`, Right-to-Left | `odoo/odoo/addons/base/data/res.lang.csv:4` |
| A `readonly=True` route that writes is repeated with a read/write cursor only when `psycopg2.errors.ReadOnlySqlTransaction` (an `InternalError`) reaches Odoo: never swallow a database error | `odoo/odoo/http.py:2378-2385` |
| Tests: inherited test methods (a mixin) run only with `allow_inherited_tests_method = True` on the class | `odoo/odoo/tests/loader.py:30` |
| Tests: `cr.sql_log_count` counts the queries of a cursor | `odoo/odoo/sql_db.py:347`, `356`, `451` |
| Server option `--load-language` still exists | `odoo/odoo/tools/config.py:412` |
| `--load-language` runs before the addons are in the registry, so it skips translated **data** (names of departments, jobs, contract types); `i18n loadlang` loads both | `odoo/odoo/modules/loading.py:416-423`, `odoo/odoo/tools/translate.py:1595` |
| Translation of a record in a data file: `<field name="name@ar">` beside `name`; read when the language is loaded, skipped by the import, left out of the exported catalogs | `odoo/odoo/tools/translate.py:791-819`, `1851`, `1400-1415`; `odoo/odoo/tools/convert.py:398` |

## 2. Web client and frontend

| Fact | Source |
|---|---|
| `export class Interaction` in `@web/public/interaction` | `web/static/src/public/interaction.js:19` |
| `static selector`, `static selectorHas`, `static selectorNotHas` | `web/static/src/public/interaction.js:27`, `41`, `52` |
| `dynamicContent = { "<css selector>": { "t-on-click": fn, "t-att-class": fn, "t-out": fn } }`; special keys `_root`, `_body`, `_document`, `_window` | `web/static/src/public/interaction.js:73-110` |
| `this.services` (env services, for example `this.services.notification`) | `web/static/src/public/interaction.js:125` |
| Lifecycle `setup()`, `async willStart()`, `start()`, `destroy()` | `web/static/src/public/interaction.js:149`, `156`, `163`, `170` |
| Helpers `updateContent()`, `waitFor(promise)`, `protectSyncAfterAsync(fn)`, `waitForTimeout(fn, delay)`, `debounced(fn, delay)`, `throttled(fn)`, `locked(fn, useLoadingAnimation=false)`, `addListener(...)`, `insert(...)`, `renderAt(...)`, `registerCleanup(fn)`, `mountComponent(...)` | `web/static/src/public/interaction.js:183`, `192`, `245`, `253`, `284`, `316`, `345`, `365`, `386`, `425`, `453`, `465` |
| How `portal` uses it: `class PortalHomeCounters extends Interaction`, `static selector = ".o_portal_my_home"`, `willStart()` calls `rpc("/my/counters", {counters})`, registered with `registry.category("public.interactions").add("portal.portal_home_counters", PortalHomeCounters)` | `portal/static/src/interactions/portal_home_counters.js:1-54` |
| `rpc` from `@web/core/network/rpc`; `registry` from `@web/core/registry` | `portal/static/src/interactions/portal_home_counters.js:2-3` |
| Other portal interactions (examples to read): `portal_composer.js`, `portal_details.js`, `portal_security.js`, `sidebar.js` | `portal/static/src/interactions/` |
| Font Awesome 4.7.0 classes `fa`, `fa-user`, `fa-sitemap`, `fa-file-text-o` | `web/static/src/libs/fontawesome/css/font-awesome.css:2`, `161`, `786`, `826` |
| `portal` adds its interactions to `web.assets_frontend` (`portal/static/src/interactions/**/*`) | `portal/__manifest__.py:38-45` |
| Legacy `publicWidget` still exists but is **forbidden** in this project | `web/static/src/legacy/js/public/public_widget.js` |
| Generic RPC entry point: `/web/dataset/call_kw` and `/web/dataset/call_kw/<path>` (`type='jsonrpc'`, `auth='user'`) | `web/controllers/dataset.py:28-29` |
| `/web/dataset/call_button` | `web/controllers/dataset.py:34` |
| Generic report routes `/report/<converter>/<reportname>` and `/report/<converter>/<reportname>/<docids>` (`auth='user'`), and `/report/download` | `web/controllers/report.py:23-27`, `92` |
| Generic download route `/web/content[/<id>|/<model>/<id>/<field>]` (`auth='public'`, checks access through `ir.binary._find_record`) | `web/controllers/binary.py:62-90` |
| `/web/binary/upload_attachment` (`auth='user'`) | `web/controllers/binary.py:219` |

## 3. Portal (`portal`)

`portal` depends on `web`, `html_editor`, `http_routing`, `mail`, `auth_signup`
(`portal/__manifest__.py:17`).

| Fact | Source |
|---|---|
| `pager(url, total, page=1, step=30, scope=5, url_args=None)` (module-level function in `odoo.addons.portal.controllers.portal`) | `portal/controllers/portal.py:22` |
| `get_records_pager(ids, current)` | `portal/controllers/portal.py:96` |
| `class CustomerPortal(Controller)`; `_items_per_page = 80` | `portal/controllers/portal.py:142-144` |
| `_prepare_portal_layout_values()` returns `{'sales_user': ..., 'page_name': 'home'}` | `portal/controllers/portal.py:146-164` |
| `_prepare_home_portal_values(counters)` returns `{}`; addons override, call `super()` and add `<name>_count` keys | `portal/controllers/portal.py:166-173` |
| `/my/counters` (`type='jsonrpc'`, `auth='user'`, `readonly=True`) calls `_prepare_home_portal_values(counters)` | `portal/controllers/portal.py:175-182` |
| `/my`, `/my/home` (`type='http'`, `auth='user'`, `website=True`) renders `portal.portal_my_home` | `portal/controllers/portal.py:184-188` |
| `/my/account`, `/my/security`, `/my/deactivate_account` | `portal/controllers/portal.py:190`, `871`, `914` |
| `/portal/attachment/remove` (`auth='public'`, token-checked) | `portal/controllers/portal.py:939` |
| `_document_check_access(model_name, document_id, access_token=None)` returns a **sudo** record after `check_access('read')` or token match (not used by this project: our records are owner-checked, not token-shared) | `portal/controllers/portal.py:961-980` |
| `_get_page_view_values(document, access_token, values, session_history, no_breadcrumbs, **kwargs)` | `portal/controllers/portal.py:982` |
| `_show_report(model, report_type, report_ref, download=False)` renders with `ir.actions.report` **sudo** | `portal/controllers/portal.py:1019-1033` |
| `get_error(e, path='')` | `portal/controllers/portal.py:1045` |
| Language list in the footer when two languages are active: `portal.footer_language_selector`, links `/<url_code>/...` | `portal/views/portal_templates.xml:67-95` |
| The language of a portal page comes from the URL, then the cookie `frontend_lang`, then the user. A GET without the language in the URL is redirected to `/ar/...`, but not for a bot: `curl` counts as one, so send the user agent of a browser | `http_routing/models/ir_http.py:396-456`, `526-530` |
| After the login `portal` sends a portal user to `/my`: in `_login_redirect` only without a target, and in `index` (`/`) and `web_client` (`/odoo`, `/web`) always. The login form often holds the target `/odoo?`, so all three decide the first page | `portal/controllers/web.py:10-28` |
| Odoo joins all leaf classes of a controller, the last created first; `website` extends the `Home` of `portal`. A class that extends the `Home` of `web` directly runs before both | `odoo/odoo/http.py:861-905`, `website/controllers/main.py:86` |
| In step 1 of the second factor the request has no user yet: use `request.env(user=uid)`; step 2 opens the target of `_login_redirect` | `odoo/odoo/http.py:1227-1264`, `auth_totp/controllers/home.py:23-59` |
| `website` replaces the brand link of `portal.frontend_layout`: a template that changes the link needs `priority` 5 (16 or more: `website` cannot be installed) | `website/views/website_templates.xml:81`; tried 2026-12-25 |
| Template `portal.user_dropdown` (options `_avatar`, `_icon`, `_user_name`); its menu has `t-attf-class`, which `hasclass()` does not find: use `//div[@role='menu']` | `portal/views/portal_templates.xml:99-120` |
| `res.company.uses_default_logo`: true without a logo and for Odoo's placeholder; the picture is `/logo.png?company=<id>` | `odoo/odoo/addons/base/models/res_company.py:66`, `175-178`; `web/controllers/binary.py:263` |
| Template `portal.frontend_layout` | `portal/views/portal_templates.xml:3` |
| Template `portal.portal_breadcrumbs` (hidden when `page_name == 'home'`) | `portal/views/portal_templates.xml:124-133` |
| Template `portal.portal_layout` (calls `portal.frontend_layout`; renders breadcrumbs unless `no_breadcrumbs`, `my_details` or `breadcrumbs_searchbar`; body via `t-out="0"`) | `portal/views/portal_templates.xml:144-186` |
| Template `portal.portal_my_home` (`.o_portal_my_home`, categories `portal_alert_category`, `portal_client_category`, `portal_service_category`, `portal_vendor_category`, `portal_common_category`; `*_category_enable` flags) | `portal/views/portal_templates.xml:204-235` |
| Template `portal.portal_docs_entry` (params `icon`, `title`, `text`, `url`, `placeholder_count`, `show_count`, `config_card`, `bg_color`) | `portal/views/portal_templates.xml:237-256` |
| Example of enabling a category: `<t t-set="portal_service_category_enable" t-value="True"/>` | `hr_timesheet/views/hr_timesheet_portal_templates.xml:13` |
| Templates `portal.portal_table`, `portal.portal_searchbar`, `portal.record_pager`, `portal.pager`, `portal.message_thread`, `portal.side_content` | `portal/views/portal_templates.xml:264`, `311`, `612`, `621`, `663`, `717` |
| `portal.mixin`: `access_url`, `access_token`, `access_warning`, `_compute_access_url()`, `_portal_ensure_token()`, `_get_share_url()`, `get_portal_url(suffix=None, report_type=None, download=None, query_string=None, anchor=None)` | `portal/models/portal_mixin.py:10`, `13`, `16`, `19`, `30`, `34`, `41`, `121` |
| Portal chatter routes `/portal/chatter_init` and `/mail/chatter_fetch` (`auth='public'`) | `portal/controllers/portal_thread.py:31`, `72` |
| Portal message fetch domain = `website_message_ids` domain + `res_id in records` + `mail.message._get_search_domain_share()` | `portal/controllers/portal_thread.py:113-120` |
| `mail.thread.website_message_ids` domain: `message_type in ('comment','email','email_outgoing','auto_comment','out_of_office')` | `portal/models/mail_thread.py:15-18` |
| `/mail/update_is_internal` (`auth='user'`) | `portal/controllers/portal_thread.py:125` |
| `portal.wizard` (Grant portal access): `action_grant_access()` creates the user if needed and writes `group_ids: [(4, base.group_portal), (3, base.group_public)]`, then `signup_prepare()` and the invitation mail | `portal/wizard/portal_wizard.py:20`, `133-165` |
| `action_revoke_access()` archives the portal user and clears `signup_type` | `portal/wizard/portal_wizard.py:167-187` |
| `_create_user()` calls `res.users._create_user_from_template({'email', 'login', 'partner_id', 'company_id', 'company_ids'})` with `no_reset_password=True` | `portal/wizard/portal_wizard.py:207-217` |
| `_send_email()` uses template `auth_signup.portal_set_password_email` | `portal/wizard/portal_wizard.py:219-233`; template `auth_signup/data/mail_template_data.xml:250` |
| `res.users._create_user_from_template(values)` copies the user from config parameter `base.template_portal_user_id` | `auth_signup/models/res_users.py:111-129` |
| `res.users.action_reset_password()` (sends the signup/reset mail) | `auth_signup/models/res_users.py:144` |

## 4. HR core (`hr`): employee, version (contract), work location

`hr.employee` keeps its version fields through `_inherits = {'hr.version': 'version_id'}`: fields
such as `department_id`, `job_id`, `job_title`, `work_location_id`, `resource_calendar_id` are
defined on `hr.version` and readable on the employee.

| Fact | Source |
|---|---|
| `hr.employee` `_name`; `_inherit = ['mail.thread.main.attachment', 'mail.activity.mixin', 'resource.mixin', 'avatar.mixin']`; `_inherits = {'hr.version': 'version_id'}` | `hr/models/hr_employee.py:39`, `42`, `45` |
| `version_id` (computed, not stored, `groups="hr.group_hr_user"`), `current_version_id` (stored), `version_ids` (`groups="hr.group_hr_user"`) | `hr/models/hr_employee.py:48`, `57`, `68` |
| `name` (related `resource_id.name`), `resource_id` | `hr/models/hr_employee.py:84`, `85` |
| `user_id` (`res.users`, related `resource_id.user_id`, stored, `check_company=True`, `ondelete='restrict'`) | `hr/models/hr_employee.py:88-96` |
| `active` (related `resource_id.active`, stored), `company_id` (required) | `hr/models/hr_employee.py:118`, `119` |
| `work_phone`, `mobile_phone`, `work_email`, `work_contact_id` | `hr/models/hr_employee.py:122`, `123`, `124`, `125` |
| `private_phone`, `private_email`, `birthday` (all `groups="hr.group_hr_user"`) | `hr/models/hr_employee.py:129`, `130`, `134` |
| `work_location_name` (computed from `version_id.work_location_id.name`), `work_location_type` (selection `home`, `office`, `other`, computed) | `hr/models/hr_employee.py:174`, `175-178` |
| Contract fields on employee are `related="version_id.<field>"`, `inherited=True`, `groups="hr.group_hr_manager"`: `contract_date_start`, `contract_date_end`, `trial_date_end`, `contract_wage`, `date_start`, `date_end`, `is_in_contract`, `structure_type_id`, `contract_type_id` | `hr/models/hr_employee.py:181-192` |
| `parent_id` (Manager, `hr.employee`), `coach_id` | `hr/models/hr_employee.py:195`, `198` |
| `tz` (selection) | `hr/models/hr_employee.py:207` |
| `_user_uniq = models.Constraint('unique (user_id, company_id)', ...)`: one employee per user **per company** | `hr/models/hr_employee.py:250-253` |
| `_get_version(date=today)` returns the version valid on `date` (or the first one) | `hr/models/hr_employee.py:566-576` |
| `hr.employee._is_in_contract(date)` | `hr/models/hr_employee.py:676` |
| `action_create_user()` opens a `res.users` form (internal user creation, not used by the portal grant) | `hr/models/hr_employee.py:993` |
| `_get_tz()` returns `resource_calendar_id.tz` or `tz` or company calendar tz or `'UTC'` | `hr/models/hr_employee.py:1580-1585` |
| `hr.version` `_name` | `hr/models/hr_version.py:35` |
| `hr.version.company_id`, `employee_id`, `name`, `active` | `hr/models/hr_version.py:52`, `54`, `60`, `62` |
| `hr.version.date_version` (required, `groups="hr.group_hr_user"`) | `hr/models/hr_version.py:64` |
| `hr.version.employee_type` selection `employee`, `worker`, `student`, `trainee`, `contractor`, `freelance` | `hr/models/hr_version.py:119-126` |
| `hr.version.department_id`, `job_id`, `job_title`, `work_location_id` (`hr.work.location`), `resource_calendar_id` | `hr/models/hr_version.py:127`, `130`, `131`, `142`, `150` |
| `hr.version.contract_date_start`, `contract_date_end`, `trial_date_end` (all `groups="hr.group_hr_manager"`) | `hr/models/hr_version.py:156`, `157`, `160` |
| `hr.version.date_start`, `date_end`, `is_current`, `is_past`, `is_future`, `is_in_contract` (computed, `groups="hr.group_hr_manager"`) | `hr/models/hr_version.py:162-167` |
| `hr.version.structure_type_id`, `currency_id` (related `company_id.currency_id`) | `hr/models/hr_version.py:173`, `177` |
| `hr.version.wage` (Monetary, `groups="hr.group_hr_manager"`), `contract_wage` | `hr/models/hr_version.py:178-180` |
| `hr.version.contract_type_id` (`hr.contract.type`, `groups="hr.group_hr_manager"`) | `hr/models/hr_version.py:185` |
| `hr.version._is_in_contract(date=today)` | `hr/models/hr_version.py:412` |
| `hr.version._get_tz()` | `hr/models/hr_version.py:681` |
| Translatable names: `hr.department`, `hr.job`; **not** translatable: `hr.employee` (stored related of `resource.name`), `hr.work.location`, `resource.calendar` | `hr/models/hr_department.py:19`, `hr_job.py:15`, `hr_employee.py:84`, `hr_work_location.py:13`; `resource/models/resource_calendar.py:62` |
| `hr.version.job_title` is one plain text, filled from the job; `is_custom_job_title` becomes true when a title is typed that differs from the name of the job in the language of the session | `hr/models/hr_version.py:130-133`, `214-228` |
| `hr.contract.type` `_name`, `name` (translatable) | `hr/models/hr_contract_type.py:8`, `12` |
| `hr.work.location` `_name`, `active`, `name`, `company_id` (required), `location_type` selection `home` / `office` / `other` (default `office`), `address_id` (required), `location_number` | `hr/models/hr_work_location.py:8`, `12`, `13`, `14`, `15-18`, `19`, `20` |
| `hr.department.name`, `complete_name`, `company_id`, `parent_id`, `manager_id` (`hr.employee`), `member_ids` | `hr/models/hr_department.py:19`, `20`, `22`, `23`, `25`, `26` |
| `hr.employee.public` (`_auto = False`, SQL view of non-private employee fields) | `hr/models/hr_employee_public.py:11`, `14` |
| `res.users.employee_ids` (One2many `hr.employee`/`user_id`, domain: `company_id in env.company + allowed_company_ids`) | `hr/models/res_users.py:55-61` |
| `res.users.employee_id` (computed: the employee of `env.company`) | `hr/models/res_users.py:62`, `264-270` |
| Group `hr.group_hr_user` (Officer) implies `base.group_user`; group `hr.group_hr_manager` (Administrator) implies `hr.group_hr_user`; both use `privilege_id = hr.res_groups_privilege_employees` | `hr/security/hr_security.xml:4`, `10-16`, `18-25` |
| ACLs: `hr.employee` full for `group_hr_user`, read for `base.group_system`, **no row for `base.group_user` or portal**; `hr.work.location` read for `base.group_user`; `hr.version` for `group_hr_user`/`group_hr_manager` only | `hr/security/ir.model.access.csv:4`, `5`, `16`, `17`, `20`, `21` |
| Menus `hr.menu_hr_root`, `hr.menu_human_resources_configuration`, `hr.menu_config_employee`, `hr.menu_hr_work_location_tree` | `hr/views/hr_views.xml:5`, `46`, `53`, `66` |
| Views `hr.view_employee_form`, `hr.hr_work_location_tree_view` (a `<list>`), `hr.hr_work_location_form_view`, action `hr.hr_work_location_action` | `hr/views/hr_employee_views.xml:85`; `hr/views/hr_work_location_views.xml:4`, `17`, `40` |
| Settings view `hr.res_config_settings_view_form` uses `<app name="hr">`, `<block>`, `<setting>` | `hr/views/res_config_settings_views.xml:3`, `10-12` |
| `hr_homeworking` (LGPL-3) depends only on `hr` and is **auto-installed**; adds `monday_location_id` ... `sunday_location_id` (`hr.work.location`) on `hr.employee` and model `hr.employee.location` | `hr_homeworking/__manifest__.py:7`, `15`; `hr_homeworking/models/hr_employee.py:11-17`; `hr_homeworking/models/hr_homeworking.py:9` |

## 5. Attendance (`hr_attendance`)

`hr_attendance` depends on `hr`, `barcodes`, `base_geolocalize` (`hr_attendance/__manifest__.py:18`).

| Fact | Source |
|---|---|
| `hr.attendance.employee_id`, `check_in` (default now, required), `check_out`, `date` (stored), `worked_hours` (stored compute) | `hr_attendance/models/hr_attendance.py:41`, `50`, `51`, `52`, `53` |
| `overtime_hours`, `overtime_status` (`to_approve`, ...), `validated_overtime_hours` | `hr_attendance/models/hr_attendance.py:55`, `56`, `59` |
| `in_latitude`, `in_longitude` (Float, `digits=(10, 7)`, readonly), `in_location` (Char), `in_ip_address`, `in_browser` | `hr_attendance/models/hr_attendance.py:60-64` |
| `in_mode` selection **`kiosk`, `systray`, `manual`, `technical`**; default `manual`; readonly | `hr_attendance/models/hr_attendance.py:65-71` |
| `out_latitude`, `out_longitude`, `out_location`, `out_ip_address`, `out_browser` | `hr_attendance/models/hr_attendance.py:72-76` |
| `out_mode` selection `kiosk`, `systray`, `manual`, `technical`, **`auto_check_out`**; default `manual` | `hr_attendance/models/hr_attendance.py:77-83` |
| `@api.constrains` `_check_validity_check_in_check_out` (check-out after check-in) | `hr_attendance/models/hr_attendance.py:201-207` |
| `@api.constrains` `_check_validity`: at most one open attendance per employee and no overlap (Python check, not a DB constraint, so it is racy without a lock) | `hr_attendance/models/hr_attendance.py:209-251` |
| `_cron_auto_check_out()` closes open attendances of companies with `auto_check_out` (non-flexible calendars) | `hr_attendance/models/hr_attendance.py:614`; cron `hr_attendance.hr_attendance_check_out_cron` `hr_attendance/data/hr_attendance_data.xml:4` |
| `hr.employee.attendance_manager_id`, `attendance_ids`, `last_attendance_id`, `last_check_in`, `last_check_out` (groups officer / `hr.group_hr_user`) | `hr_attendance/models/hr_employee.py:13`, `19`, `21`, `24`, `27` |
| `hr.employee.attendance_state` selection `checked_out` / `checked_in` (groups officer / `hr.group_hr_user`) | `hr_attendance/models/hr_employee.py:30-33` |
| `hr.employee._attendance_action_change(geo_information=None)`: toggles; on check-in creates `hr.attendance` with `in_<key>` from the dict, on check-out writes `check_out` and `out_<key>` | `hr_attendance/models/hr_employee.py:208-246` |
| `res.company.auto_check_out` (Boolean, default False), `auto_check_out_tolerance` (Float, default 2), `absence_management`, `attendance_device_tracking` | `hr_attendance/models/res_company.py:40-43` |
| `res.config.settings` related fields for the same | `hr_attendance/models/res_config_settings.py:23-26` |
| Systray route `/hr_attendance/systray_check_in_out` (`type='jsonrpc'`, `auth='user'`), uses `_get_geoip_response(mode='systray', latitude, longitude, ...)` (no geofence; open to portal users too, so spec 004 refuses them) | `hr_attendance/controllers/main.py:241-249`, `57-76` |
| Groups: `group_hr_attendance_own_reader` (implied by `base.group_user`), `group_hr_attendance_officer`, `group_hr_attendance_user` (implies officer), `group_hr_attendance_manager` (implies user) | `hr_attendance/security/hr_attendance_security.xml:9`, `14-16`, `18`, `24-30`, `32-38` |
| Global rule `hr_attendance_rule_employee_company` (`employee_id.company_id in company_ids`) | `hr_attendance/security/hr_attendance_security.xml:43-48` |
| Rule `hr_attendance_rule_attendance_simple_user` (own reader: `employee_id.user_id = user.id`, read only) | `hr_attendance/security/hr_attendance_security.xml:78-87` |
| ACL `access_hr_attendance_own_reader` (read) for `group_hr_attendance_own_reader` | `hr_attendance/security/ir.model.access.csv:5` |
| Menus/views `hr_attendance.menu_hr_attendance_root`, `hr_attendance.view_attendance_tree`, `hr_attendance.hr_attendance_view_form`, `hr_attendance.hr_attendance_action` | `hr_attendance/views/hr_attendance_view.xml:468`, `6`, `64`, `321` |

## 6. Time off (`hr_holidays`)

`hr_holidays` depends on `hr`, `calendar`, `resource` (`hr_holidays/__manifest__.py:27`).

| Fact | Source |
|---|---|
| `hr.leave.name` (computed Description), `private_name` (`groups="hr_holidays.group_hr_holidays_responsible"`) | `hr_holidays/models/hr_leave.py:127`, `128` |
| `hr.leave.state` selection **`confirm` (To Approve), `refuse`, `validate1` (Second Approval), `validate` (Approved), `cancel`**; default `confirm` (there is no `draft`) | `hr_holidays/models/hr_leave.py:129-135` |
| `user_id` (related `employee_id.user_id`), `holiday_status_id` (`hr.leave.type`), `validation_type` (related type) | `hr_holidays/models/hr_leave.py:136`, `138`, `150` |
| `employee_id` (required, `ondelete='restrict'`), `employee_company_id`, `company_id`, `notes` | `hr_holidays/models/hr_leave.py:153-155`, `156`, `157`, `164` |
| `date_from`, `date_to` (Datetime, **computed from `request_date_*`, never set directly**) | `hr_holidays/models/hr_leave.py:170-175` |
| `number_of_days`, `number_of_hours` (computed by `_compute_duration`), `duration_display` | `hr_holidays/models/hr_leave.py:176`, `179`, `183` |
| `can_cancel` (computed per user) | `hr_holidays/models/hr_leave.py:196`, `755-758` |
| `attachment_ids`, `supported_attachment_ids` (inverse links attachments) | `hr_holidays/models/hr_leave.py:199`, `201-203` |
| `leave_type_request_unit`, `leave_type_support_document` | `hr_holidays/models/hr_leave.py:206`, `207` |
| `request_date_from`, `request_date_to` (Date), `request_hour_from`, `request_hour_to` (Float) | `hr_holidays/models/hr_leave.py:212`, `213`, `215`, `216` |
| `request_date_from_period`, `request_date_to_period` selection `am` / `pm` | `hr_holidays/models/hr_leave.py:218-223` |
| `request_unit_half`, `request_unit_hours` (computed, stored) | `hr_holidays/models/hr_leave.py:225`, `226` |
| `_get_durations(check_leave_type=True, resource_calendar=None)` returns `{leave_id: (days, hours)}` without writing | `hr_holidays/models/hr_leave.py:585` |
| `_compute_duration()` | `hr_holidays/models/hr_leave.py:688` |
| `_check_validity()` (allocation, overlaps) | `hr_holidays/models/hr_leave.py:808` |
| `_unlink_if_correct_states()`: non-officers may delete only `confirm` / `validate1` / `cancel` leaves that are not in the past | `hr_holidays/models/hr_leave.py:1020-1034` |
| `action_cancel()` returns the `hr.holidays.cancel.leave` wizard action | `hr_holidays/models/hr_leave.py:1177-1191` |
| `action_approve(check_state=True)`, `_action_validate(check_state=True)`, `action_refuse()` | `hr_holidays/models/hr_leave.py:1193`, `1285`, `1312` |
| `_action_user_cancel(reason=None)`: raises if not `can_cancel`, then `_force_cancel(reason, 'mail.mt_note')` | `hr_holidays/models/hr_leave.py:1351-1356` |
| `_force_cancel(reason=None, msg_subtype='mail.mt_comment', notify_responsibles=True)` | `hr_holidays/models/hr_leave.py:1358` |
| `_get_next_states_by_state()`: the owner may cancel from `validate1`, `validate`, `refuse` (not in the past unless officer); **not from `confirm`** (a pending request is withdrawn by deletion) | `hr_holidays/models/hr_leave.py:1421-1465` |
| `_check_approval_update(state)` returns `True` immediately when `env.is_superuser()` (so **under `sudo()` every transition passes**) | `hr_holidays/models/hr_leave.py:1467-1470` |
| `hr.holidays.cancel.leave` wizard: `leave_id`, `reason`, `action_cancel_leave()` | `hr_holidays/wizard/hr_holidays_cancel_leave.py:8`, `11`, `12`, `14` |
| `hr.leave.type.name`, `active`, `company_id`, `max_leaves`, `leaves_taken`, `virtual_remaining_leaves` | `hr_holidays/models/hr_leave_type.py:44`, `54`, `73`, `59`, `61`, `64` |
| `leave_validation_type` selection `no_validation`, `hr`, `manager`, `both` (default `hr`) | `hr_holidays/models/hr_leave_type.py:87-91` |
| `requires_allocation` is a **Boolean** (default True) in 19 (was a `yes`/`no` selection before) | `hr_holidays/models/hr_leave_type.py:92` |
| `employee_requests` (Boolean), `allocation_validation_type` | `hr_holidays/models/hr_leave_type.py:93`, `96` |
| `time_type` selection `other` / `leave`; `request_unit` selection `day`, `half_day`, `hour` | `hr_holidays/models/hr_leave_type.py:107`, `109-112` |
| `support_document` (Boolean) | `hr_holidays/models/hr_leave_type.py:117` |
| `_compute_leaves()` reads the employee from context (`employee_id` / `default_employee_id`) through `hr.employee._get_contextual_employee()` | `hr_holidays/models/hr_leave_type.py:289-299`; `hr_holidays/models/hr_employee.py:407` |
| `get_allocation_data(employees, target_date=None)`, `get_allocation_data_request(target_date=None, hidden_allocations=True)` | `hr_holidays/models/hr_leave_type.py:497`, `481` |
| `hr.leave.allocation.name`, `state` selection `confirm`, `refuse`, `validate1`, `validate` | `hr_holidays/models/hr_leave_allocation.py:50`, `58-63` |
| `hr.leave.allocation.date_from`, `date_to`, `holiday_status_id`, `employee_id`, `number_of_days`, `allocation_type` (`regular`, `accrual`) | `hr_holidays/models/hr_leave_allocation.py:67`, `69`, `70`, `74`, `82`, `119-122` |
| Accrual plan: `accrued_gain_time` (`end` by default, `start`); a milestone is 1 day, daily, until changed; `cap_accrued_time` and `maximum_leave` cap the balance. With `start` the cap is not kept once hours were taken (cap 4, 2 taken: 6, then 10; tried on 2026-12-25), with `end` it is | `hr_holidays/models/hr_leave_accrual_plan.py:34-38`; `hr_leave_accrual_plan_level.py:39-45`, `104-108`; `hr_leave_allocation.py:335-352` |
| A balance in hours is stored in days (`number_of_days`); `number_of_hours_display` is stored too. Both are converted, and hours are added, with the hours per day of `date_from`, but the cap and the used hours with those of `nextcall` (or `lastcall`): after a change of the schedule the numbers do not fit (G-L1-152). Another schedule on a version converts the days again, other lines in the same schedule do not | `hr_holidays/models/hr_leave_allocation.py:226`, `281`, `343`, `432`, `514`, `522`, `671`; `hr_version.py:112-134` |
| `hr.employee._get_hours_per_day(date_from)`: the schedule of that day; 24 without a schedule | `hr_holidays/models/hr_employee.py:631-636` |
| `hr.employee.leave_manager_id`, `allocation_remaining_display`, `_get_consumed_leaves(leave_types, target_date=False, ignore_future=False)` | `hr_holidays/models/hr_employee.py:19`, `44`, `415` |
| Groups `group_hr_holidays_responsible` (implies `base.group_user`), `group_hr_holidays_user` (implies responsible and `hr.group_hr_user`), `group_hr_holidays_manager` | `hr_holidays/security/hr_holidays_security.xml:9-11`, `14-18`, `21-28` |
| Rules for `base.group_user`: `hr_leave_rule_employee` (read own), `hr_leave_rule_employee_update`, `hr_leave_rule_employee_unlink` (own, `state in ('confirm','validate1')`) | `hr_holidays/security/hr_holidays_security.xml:34-70` |
| `hr.leave.type.country_id` defaults to the country of the current company, also for a type without a company; the native rule then hides the type from companies of other countries (G-L1-126). Shown to multi-company users only, readonly once the type has a company or is used; `eval="False"` in XML empties it | `hr_holidays/models/hr_leave_type.py:75-79`, `253-257` |
| `hr.leave._force_cancel(reason)` posts the note and tells the approvers only when there is a reason | `hr_holidays/models/hr_leave.py:1358-1400` |
| `hr.employee.get_mandatory_days_data`, `get_public_holidays_data`, `get_special_days_data`, `get_mandatory_days` are public and answer portal users, because `env.user.employee_id` is a sudo record | `hr_holidays/models/hr_employee.py:290-378` |
| ACL `hr.leave` full for `base.group_user` (filtered by the rules above) | `hr_holidays/security/ir.model.access.csv:4` |
| Subtypes `hr_holidays.mt_leave`, `hr_holidays.mt_leave_allocation` | `hr_holidays/data/mail_message_subtype_data.xml:5`, `22` |
| Report `hr_holidays.action_report_holidayssummary` (with `_get_report_values`) | `hr_holidays/report/hr_holidays_reports.xml:4`; `hr_holidays/report/holidays_summary_report.py:156` |
| Menu `hr_holidays.menu_hr_holidays_root`; form `hr_holidays.hr_leave_view_form` | `hr_holidays/views/hr_holidays_views.xml:6`; `hr_holidays/views/hr_leave_views.xml:327` |

## 7. Expenses (`hr_expense`)

`hr_expense` depends on `account`, `web_tour`, `hr` (`hr_expense/__manifest__.py:29`). There is
**no `hr.expense.sheet`**: each expense is submitted and approved on its own.

| Fact | Source |
|---|---|
| `EXPENSE_APPROVAL_STATE = [('submitted', ...), ('approved', ...), ('refused', ...)]` | `hr_expense/models/hr_expense.py:17-21` |
| `hr.expense.name` (Description, required), `date`, `employee_id` (required, `check_company=True`), `department_id`, `manager_id` (`res.users`), `company_id` | `hr_expense/models/hr_expense.py:61`, `67`, `68-78`, `79`, `85`, `93` |
| `product_id` (Category, domain `can_be_expensed = True`, `check_company=True`) | `hr_expense/models/hr_expense.py:101-108` |
| `quantity`, `description` (Internal Notes), `attachment_ids` | `hr_expense/models/hr_expense.py:118`, `119`, `122-127` |
| `state` selection **`draft`, `submitted`, `approved`, `posted`, `in_payment`, `paid`, `refused`** (computed from `approval_state` and the account move) | `hr_expense/models/hr_expense.py:128-141`, `459-493` |
| `approval_state` (selection above, readonly), `approval_date` | `hr_expense/models/hr_expense.py:149`, `150` |
| `total_amount_currency` (in `currency_id`), `total_amount` (company currency), `price_unit`, `currency_id` | `hr_expense/models/hr_expense.py:172`, `178`, `199`, `205` |
| `account_move_id`, `payment_mode` selection `own_account` (Employee, to reimburse; default) / `company_account` | `hr_expense/models/hr_expense.py:243`, `250-256` |
| `can_approve` (computed) | `hr_expense/models/hr_expense.py:284`, `802-805` |
| `_unlink_except_approved()` (no delete when approved, posted, in_payment, paid) | `hr_expense/models/hr_expense.py:812-815` |
| `action_submit()`: requires `env.user.employee_id == expense.employee_id` or `can_approve`, requires `product_id`, sets `manager_id` from `_get_default_responsible_for_approval()`, sets `approval_state='submitted'` or auto-approves | `hr_expense/models/hr_expense.py:1132-1146` |
| `_can_be_autovalidated()` (no approver, or approver is the employee's own user) | `hr_expense/models/hr_expense.py:1148-1151` |
| `action_approve()`, `action_refuse()` (wizard), `action_reset()`, `_do_refuse(reason)` | `hr_expense/models/hr_expense.py:1153`, `1163`, `1209`, `1472` |
| `_get_default_responsible_for_approval()`: employee's `expense_manager_id`, else department manager (if expense approver), else `parent_id.user_id` | `hr_expense/models/hr_expense.py:1512-1529` |
| `hr.employee.expense_manager_id` | `hr_expense/models/hr_employee.py:22` |
| `product.template.can_be_expensed` (computed, stored; False unless type `consu`/`service` and `purchase_ok`) | `hr_expense/models/product_template.py:18`, `34-35` |
| Default category product `hr_expense.product_product_no_cost` ("Expenses", service, `can_be_expensed=True`) | `hr_expense/data/hr_expense_data.xml:73-80` |
| Groups `group_hr_expense_team_approver` (implies `base.group_user`), `group_hr_expense_user`, `group_hr_expense_manager` | `hr_expense/security/hr_expense_security.xml:9-13`, `16-20`, `23-27` |
| Rules `ir_rule_hr_expense_employee` (own draft or managed), `ir_rule_hr_expense_employee_not_draft` (read own non-draft) | `hr_expense/security/ir_rule.xml:24-32`, `34-45` |
| ACL `hr.expense` full for `base.group_user` (filtered by rules) | `hr_expense/security/ir.model.access.csv:2` |
| Reports `hr_expense.action_report_hr_expense` (`hr_expense.report_expense`), `hr_expense.action_report_expense_img`; attachments are merged into the PDF | `hr_expense/report/hr_expense_report.xml:112-118`, `123-127`; `hr_expense/models/ir_actions_report.py:10-22` |
| Attachments on a submitted expense cannot be deleted (`_prevent_delete_from_submitted_expense`) | `hr_expense/models/ir_attachment.py:11` |
| Views `hr_expense.hr_expense_view_form`, action `hr_expense.hr_expense_actions_my_all`, menu `hr_expense.menu_hr_expense_root` | `hr_expense/views/hr_expense_views.xml:96`, `489`, `632` |

## 8. Equipment and maintenance (`maintenance`, `hr_maintenance`)

`maintenance` depends on `mail` (`maintenance/__manifest__.py:10`). `hr_maintenance` depends on
`hr`, `maintenance` and is auto-installed (`hr_maintenance/__manifest__.py:10`, `19`).

| Fact | Source |
|---|---|
| `maintenance.stage`: `name`, `sequence`, `fold`, `done` | `maintenance/models/maintenance.py:13`, `17-20` |
| Stages `maintenance.stage_0` New Request, `stage_1` In Progress, `stage_3` Repaired (`done`), `stage_4` Scrap (`done`) | `maintenance/data/maintenance_data.xml:6`, `11`, `16-20`, `22-26` |
| `maintenance.mixin`: `company_id`, `effective_date`, `maintenance_team_id`, `maintenance_ids`, `maintenance_count`, `maintenance_open_count` | `maintenance/models/maintenance.py:70`, `74`, `76`, `77`, `79-81` |
| `maintenance.equipment` `_inherit = ['mail.thread', 'mail.activity.mixin', 'maintenance.mixin']` | `maintenance/models/maintenance.py:111-112` |
| `maintenance.equipment.name`, `active`, `owner_user_id`, `category_id`, `partner_id` (Vendor), `model`, `serial_no`, `assign_date`, `cost`, `note`, `warranty_date`, `scrap_date`, `maintenance_ids` | `maintenance/models/maintenance.py:130-145` |
| `maintenance.equipment` has **no `location` field** in 19 (do not use one) | `maintenance/models/maintenance.py` (no match for `location`) |
| `maintenance.request` `_inherit = ['mail.thread.cc', 'mail.activity.mixin']` | `maintenance/models/maintenance.py:182-183` |
| `maintenance.request.name` (Subjects, required), `company_id`, `description` (Html), `request_date`, `owner_user_id`, `category_id`, `equipment_id` | `maintenance/models/maintenance.py:207`, `208`, `210`, `211`, `213`, `214`, `215` |
| `user_id` (Technician), `stage_id` (default first stage by sequence), `priority` selection `'0'`..`'3'`, `close_date`, `kanban_state` (`normal`, `blocked`, `done`), `archive` | `maintenance/models/maintenance.py:217`, `218`, `188-189`, `220`, `222`, `223`, `226` |
| `maintenance_type` selection `corrective` / `preventive` (default `corrective`), `schedule_date`, `maintenance_team_id` (required, default team), `done` (related `stage_id.done`) | `maintenance/models/maintenance.py:227`, `228`, `233`, `236` |
| Subtypes `maintenance.mt_req_created` (creation), `maintenance.mt_req_status` (stage change) | `maintenance/data/mail_message_subtype_data.xml:5`, `12`; used at `maintenance/models/maintenance.py:191-198` |
| `hr_maintenance` adds to `maintenance.equipment`: `employee_id` (stored, tracking), `department_id`, `equipment_assign_to` selection `department` / `employee` / `other` (default `employee`), computed `owner_user_id`, `assign_date` | `hr_maintenance/models/equipment.py:7-19`, `21-28` |
| `hr_maintenance` adds to `maintenance.request`: `employee_id` (default `env.user.employee_id`), computed `owner_user_id`, `equipment_id` domain on the employee; `create()` subscribes the employee's user partner | `hr_maintenance/models/equipment.py:82-106` |
| `hr.employee.equipment_ids` (`groups="hr.group_hr_user"`), `equipment_count` | `hr_maintenance/models/hr_employee.py:7`, `8` |
| Group `maintenance.group_equipment_manager` (implies `base.group_user`) | `maintenance/security/maintenance.xml:9-13` |
| Rules for `base.group_user`: `equipment_request_rule_user`, `equipment_rule_user` (follower-based) | `maintenance/security/maintenance.xml:21-33` |
| ACLs: equipment read for `base.group_user`, `maintenance.request` full for `base.group_user` | `maintenance/security/ir.model.access.csv:2`, `4` |
| Views `maintenance.hr_equipment_view_form`, `maintenance.hr_equipment_request_view_form`; menus `maintenance.menu_maintenance_title`, `menu_m_request`, `menu_equipment_form` | `maintenance/views/maintenance_views.xml:370`, `79`, `937`, `951`, `974` |

## 9. Mail, activities, attachments

| Fact | Source |
|---|---|
| `mail.thread.message_post(*, body='', subject=None, message_type='notification', email_from=None, author_id=None, parent_id=False, subtype_xmlid=None, subtype_id=False, partner_ids=None, ..., attachments=None, attachment_ids=None, body_is_html=False, **kwargs)` (keyword-only; a `str` body is escaped, a `Markup` body is HTML; default type is `notification`, so pass `message_type='comment'`) | `mail/models/mail_thread.py:2205-2240` |
| `_message_log(...)`, `message_subscribe(partner_ids=None, subtype_ids=None)`, `_message_post_after_hook(message, msg_values)` | `mail/models/mail_thread.py:2901`, `4648`, `2381` |
| `mail.message.date`, `body` (Html), `attachment_ids`, `model`, `res_id` | `mail/models/mail_message.py:92`, `93`, `105`, `113`, `114` |
| `mail.message.message_type` selection `email`, `comment`, `email_outgoing`, `notification`, `auto_comment`, `out_of_office`, `user_notification` | `mail/models/mail_message.py:119-128` |
| `mail.message.subtype_id`, `is_internal` ("Employee Only"), `author_id`, `partner_ids`, `tracking_value_ids` | `mail/models/mail_message.py:138`, `142`, `145`, `153`, `180` |
| `mail.message.subtype.name`, `internal`, `res_model`, `default`, `hidden` | `mail/models/mail_message_subtype.py:15`, `26`, `39`, `40`, `42` |
| Subtype `mail.mt_comment` (Discussions, not internal), `mail.mt_note` (Note, `internal=True`), `mail.mt_activities` (internal) | `mail/data/mail_message_subtype_data.xml:5-9`, `10-16`, `17-22` |
| `mail.activity.mixin.activity_schedule(act_type_xmlid='', date_deadline=None, summary='', note='', **act_values)` | `mail/models/mail_activity_mixin.py:373` |
| `activity_reschedule(...)`, `activity_feedback(act_type_xmlids, user_id=None, feedback=None, attachment_ids=None, only_automated=True)`, `activity_unlink(act_type_xmlids, user_id=None, only_automated=True)` | `mail/models/mail_activity_mixin.py:449`, `475`, `491` |
| Activity type `mail.mail_activity_data_todo` | `mail/data/mail_activity_type_data.xml:24` |
| `ir.attachment.res_model`, `res_field`, `res_id`, `public`, `access_token` (`groups="base.group_user"`), `raw`, `datas`, `mimetype` (readonly) | `odoo/odoo/addons/base/models/ir_attachment.py:457`, `458`, `459`, `466`, `469`, `472`, `473`, `478` |
| `ir.attachment._check_access(operation)`: public attachments readable; with `res_model`/`res_id` the attachment is accessible **iff the linked record is accessible**; without a record only the creator (or admin) | `odoo/odoo/addons/base/models/ir_attachment.py:515-575` |
| `ir.attachment.check(mode, values=None)` is deprecated since 19.0 (use `check_access`) | `odoo/odoo/addons/base/models/ir_attachment.py:505-513` |
| `_compute_mimetype(values)`, `_check_contents(values)` (mimetype is sniffed from content when not given) | `odoo/odoo/addons/base/models/ir_attachment.py:354`, `419` |
| `ir.attachment.generate_access_token()` | `odoo/odoo/addons/base/models/ir_attachment.py:831` |

## 10. Changed since Odoo 17/18 (what weak models get wrong)

| Old (do not use) | Odoo 19 (use) | Source |
|---|---|---|
| `hr.contract` model, `hr_contract` addon, `employee.contract_id` | `hr.version` in core `hr`; `employee.version_id`, `current_version_id`, `version_ids`; contract dates and wage live on the version | `hr/models/hr_version.py:35`; `hr/models/hr_employee.py:45-68` |
| `hr.expense.sheet`, `sheet_id`, `action_submit_sheet()` | `hr.expense` alone, `approval_state`, `action_submit()` | `hr_expense/models/hr_expense.py:149`, `1132` |
| `<tree>` views, `view_mode="tree"` | `<list>`, `view_mode="list"` | `hr/views/hr_work_location_views.xml:8` |
| `_sql_constraints = [...]` | `models.Constraint(...)`, `models.Index(...)`, `models.UniqueIndex(...)` | `odoo/odoo/orm/model_classes.py:162`; `odoo/odoo/orm/table_objects.py:79` |
| `@route(type='json')` | `@route(type='jsonrpc')` (no CSRF check) | `odoo/odoo/http.py:812-818` |
| `res.users.groups_id` | `res.users.group_ids`, `all_group_ids` | `odoo/odoo/addons/base/models/res_users.py:257-258` |
| `res.groups.users`, `res.groups.category_id` | `res.groups.user_ids`, `privilege_id` (`res.groups.privilege`, which has `category_id`) | `odoo/odoo/addons/base/models/res_groups.py:17`, `36` |
| `publicWidget.registry.X = publicWidget.Widget.extend({...})` | `class X extends Interaction`, `registry.category("public.interactions").add(...)` | `web/static/src/public/interaction.js:19`; `portal/static/src/interactions/portal_home_counters.js:54` |
| `hr.leave.type.requires_allocation == 'yes'` | Boolean `requires_allocation` | `hr_holidays/models/hr_leave_type.py:92` |
| `hr.leave` state `draft` | No draft: new leaves start in `confirm` | `hr_holidays/models/hr_leave.py:129-135` |
| `check_access_rights()` + `check_access_rule()` | `check_access(operation)` / `has_access(operation)` | `odoo/odoo/orm/models.py:4106`, `4123` |
| `ir.attachment.check(mode)` | `check_access(mode)` | `odoo/odoo/addons/base/models/ir_attachment.py:505-507` |
| `hr.attendance.in_mode` value `geolocation` or similar | Only `kiosk`, `systray`, `manual`, `technical` (out adds `auto_check_out`) | `hr_attendance/models/hr_attendance.py:65-83` |
| Settings views with `<div class="app_settings_block">` | `<app>`, `<block>`, `<setting>` elements | `hr/views/res_config_settings_views.xml:10-12` |
| `maintenance.equipment.location` | Does not exist; use the employee's work location or a spec-defined field | `maintenance/models/maintenance.py:130-145` |
| `odoo-bin --i18n-export=file.po` | `odoo-bin i18n export MODULE -l ar` (writes into the module's `i18n/`) | `odoo/odoo/cli/i18n.py:42-98` |
| Assuming `sudo()` switches the user to OdooBot | `sudo()` keeps `env.user`; only `env.su` changes | `odoo/odoo/orm/models.py:5973-5997` |

## 11. Consequences for this project (read before writing portal code)

1. **Native approval checks trust `env.user`, and `sudo()` bypasses some of them.**
   `hr.leave._check_approval_update()` returns `True` under `sudo()`
   (`hr_holidays/models/hr_leave.py:1469`), so a sudo cancel always passes. The portal method
   MUST check ownership, state and date itself before calling `_action_user_cancel()` under sudo.
   `hr.expense.action_submit()` compares `env.user.employee_id` with the expense employee
   (`hr_expense/models/hr_expense.py:1136`); because `sudo()` keeps the user, this works for the
   owner, but `env.user.employee_id` depends on `env.company`.
2. **Generic routes read through access rights.** A portal user with an ACL on a model can reach
   it through `/web/dataset/call_kw`, `/web/content` (attachments of accessible records,
   `ir_attachment.py:515-575`), `/mail/chatter_fetch` (`portal_thread.py:72`) and
   `/report/...` (`report.py:23`). The default in `docs/security-model.md` is therefore **no ACL
   for `group_hpe_employee`** on any model with chatter or attachments.
3. **CSRF is only checked on `type='http'` routes**, from the `csrf_token` parameter
   (`http.py:2568-2578`). State-changing AJAX calls post `FormData` with `csrf_token` to
   `type='http'` routes and get JSON back from `request.make_json_response()`.
4. **`lock_for_update()` does not wait** (`SKIP LOCKED`, raises `LockError`). Either catch
   `LockError` and answer with a fixed "try again" message, or take a waiting lock with
   `SELECT id FROM hr_employee WHERE id = %s FOR UPDATE` through `self.env.cr.execute(SQL(...))`.
   In both cases the request also carries the intended action (`check_in` / `check_out`) so a
   repeated tap never toggles the state twice.
   **A row lock does not refresh the view.** Odoo runs in REPEATABLE READ: the request that waited goes on without
   seeing what the first one wrote, unless the first one changed the locked row itself (then PostgreSQL refuses it and
   Odoo runs it again). To put requests that only create other records one after the other, update the row:
   `UPDATE hr_employee SET id = id WHERE id = %s` (spec 005, research D9).
5. **Native automatic check-out exists** (`res.company.auto_check_out`,
   `hr_attendance/models/res_company.py:40`; cron `_cron_auto_check_out`,
   `hr_attendance/models/hr_attendance.py:614`). The addon does not use it: it ends a forgotten
   attendance with the next check-in (gap G-GEN-016).
6. **`hr_homeworking` is auto-installed with `hr`** and adds per-weekday locations; the geofence
   of release 1.0 uses `work_location_id` plus `hpe_extra_work_location_ids` only (gap G-GEN-013).
7. **One employee per user per company** (`hr/models/hr_employee.py:250`), so
   `env.user.employee_ids` filtered on `env.company` yields at most one employee.
