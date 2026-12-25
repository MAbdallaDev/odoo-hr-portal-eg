# Research: Dashboard, translations, demo data and release 1.0

Odoo source: Odoo 19.0 Community (`docs/odoo19-reference.md`, gap G-GEN-011). Paths are relative to
`odoo-src/odoo/` (`addons/...` for apps, `odoo/...` for the framework). Facts already listed in
`docs/odoo19-reference.md` are not repeated unless this spec depends on them.

## Decisions

### D1. Who builds what on the dashboard

- **Decision**: spec 002 builds the complete page (`hr_portal_eg.portal_hpe_dashboard`: welcome
  line, card section guarded by `t-if="hpe_cards"`, tile grid, empty state) and the two empty hooks
  `hr.employee._hpe_service_tiles()` and `hr.employee._hpe_dashboard_cards()` (decisions v2). Spec
  006 owns: the three card contributors (attendance, leave balance, pending requests), the failure
  isolation around the hooks, the tests of ordering/tones/empty states/queries, the SCSS polish, the
  translations, the demo cross-check and the release files.
- **Rationale**: spec 003 and 004/005 need tiles before 006 exists; one template avoids two specs
  editing the same file.
- **Alternatives**: 006 owns the template (rejected: blocks the 002 acceptance test of `/my/ess`).

### D2. Card contributors live in the source addons

- **Decision** (corrected on 2026-12-24): the attendance card is `_hpe_attendance_status_card()` in
  `hr_portal_eg_attendance/models/hr_employee.py`, written by spec 004 together with its
  `_hpe_dashboard_cards()` override. This spec completes it there and adds no second file. The two leave
  cards are new: `hr_portal_eg_leave/models/hr_employee_dashboard.py`, `_inherit = "hr.employee"`,
  overriding `_hpe_dashboard_cards()` with `super()` (architecture §4.4, G-L1-101).
- **Rationale**: brief §4 (no `if module installed`), brief §12 (`super()` pattern). A second override in
  the attendance addon would show its card twice.
- **Alternatives**: move the attendance card to a file of its own (rejected: a rename without a gain; the
  sudo inventory test and the contract of spec 004 name the method).

### D3. The pending card of level 1 counts time off only

- **Decision**: key `pending_requests`, sequence 20, owned by `hr_portal_eg_leave` in level 1; spec
  007 moves ownership to the core (architecture §7 table, gap G-L1-084). The key and sequence do
  not change, so a later move is invisible to the employee.

### D4. Failure isolation of card and tile contributors

- **Decision**: (1) every contributor catches its own unexpected exceptions around the value
  computation, logs with `_logger.exception` and returns the list from `super()` unchanged (the
  card is simply missing); (2) the controller additionally wraps every hook call:
  on any exception it logs and renders the page without cards (or with the empty state for tiles).
  The tiles hook is also called by `_hpe_render` for the navigation of every page, so that call is
  wrapped too (found on 2026-12-24). (3) `psycopg2.Error` is raised again on both levels: the
  transaction is aborted after it, and Odoo repeats a `readonly` request with a read/write cursor
  only when `ReadOnlySqlTransaction` reaches it (`odoo/http.py:2378-2385`).
  A card is never allowed to produce an HTTP 500 for a normal data state.
- **Rationale**: the hooks form a `super()` chain, so the chain cannot isolate one contributor from
  the next; each contributor must protect itself. Catching `Exception` is deliberate here, justified
  by a comment; `AccessError` and programming errors are therefore logged, not hidden in tests (the
  tests assert that the log line exists). Gap G-L1-080.
- **Alternatives**: collector that calls each contributor separately (rejected: changes the fixed
  brief §12 signature).

### D5. Balance value for the annual leave card

- **Decision**: the card shows `virtual_remaining_leaves` of the company's annual leave type for the
  employee (allocated minus taken minus requested pending), through spec 005's
  `hr.employee._hpe_annual_leave_balance()` which returns `None` (no card) or
  `{"remaining": float, "unit": "days" | "hours"}`. Unit follows the type: days for `request_unit`
  `day`/`half_day`, hours for `hour` (card value "%(amount)s hours", gap G-L1-082). Tone: `neutral` > 0, `warning` == 0, `danger` < 0.
- **Rationale**: it is the number Odoo's own Time Off dashboard shows (gap G-L1-081).
  Verified: `virtual_remaining_leaves` is computed per employee from context.

### D6. Browser messages are translated with the page, without `_t()`

- **Decision** (replaced on 2026-12-24): no `ir.http` override. The scripts of specs 004 and 005 contain no
  `_t()`: their texts are rendered by QWeb in hidden `.o_hpe_msg` elements or `data-` attributes, or come
  translated from the server (spec 004 D13, spec 005 plan). `grep -rn "_t(" hr_portal_eg*/static/src` finds
  nothing. Tests in both addons prove it (T014, T015); T010 and T011 are dropped.
- **Rationale**: FR-014 asks for the user's language in the browser, not for a certain mechanism. An override
  without a `_t()` text would be dead code.
- **When a later spec adds `_t()`**: the page asks `/website/translations`, which serves only the modules
  returned by `_get_translation_frontend_modules_name` (base: `['web']`, `portal` adds itself). That addon
  then needs `models/ir_http.py` as in `portal/models/ir_http.py:10-13`.

### D7. One Arabic file per addon, written from the glossary, exported by the Odoo CLI

- **Decision** (corrected on 2026-12-24): `make i18n ADDON=<addon>` (task T009) installs the addons without demo
  data in a fresh database, then runs `i18n loadlang -c odoo.conf -d <db> -l ar` and
  `i18n export -c odoo.conf -d <db> <addon> -l pot ar`. The token `pot` writes the template
  (`odoo/cli/i18n.py`, `_export`). `ar.po` entries are written from `docs/translation-glossary.md`; a test fails when
  any entry has an empty `msgstr`.
- **Three traps** (read in the source, the first one also run): the module names stand before `-l`, because `-l`
  takes every word after it; the exporter leaves `msgstr` empty when it equals the English text; it writes no
  `Language` header (`odoo/tools/translate.py`, `PoFileWriter`).
- **Rationale**: a database with demo data would put the names of the demo records into the catalogs.
- **Alternatives**: Weblate/Transifex (out of scope).

### D8. Query budget tested with a counter difference, not `assertQueryCount`

- **Decision**: `assertQueryCount` fails when the count is higher **and logs only** when lower, and
  needs an exact number per scenario (`odoo/tests/common.py:604-658`), which breaks on every
  harmless Odoo change. The dashboard tests measure `self.cr.sql_log_count` before and after the
  request and assert (a) the count with 25 attendances and 25 leaves equals the count with 1 of each
  (no growth) and (b) it is at most a documented bound (`HPE_DASHBOARD_MAX_QUERIES = 80`, gap
  G-L1-089).
- **Alternatives**: exact `assertQueryCount` (rejected: brittle).

### D9. Cross-addon test placement

- **Decision**: single-addon behaviour is tested in the addon that owns it. Core tests use
  `unittest.mock.patch.object` on `hr.employee._hpe_dashboard_cards` / `_hpe_service_tiles` to feed
  ordering, tone, empty-state cases without any other addon (patching a method of the registry
  class works because `self.env['hr.employee']` instances use the registry class). The
  "all three installed" scenario is `hr_portal_eg_attendance/tests/test_release_dashboard.py`
  (tag `hpe_release`), which calls `self.skipTest(...)` when `hr_portal_eg_leave` is not installed
  (a test-only check; production code never tests for installed modules). `make test` with the
  default addon list installs both, so the test runs there.
- **Rationale**: attendance cannot depend on leave and vice versa (brief §4).

### D10. Release is prepared, not published

- **Decision** (corrected on 2026-12-24): the agent's tasks end at a dry run of `make release-apps`
  (`DRY_RUN=1`). The tag `v1.0.0` belongs on the merged commit of `main` (conventions §7) and is made on the
  author's request (T036, MANUAL). Pushing the tag, pushing the `19.0` branch and pressing Scan in the Apps dashboard
  are separate, explicit actions of the author (FR-023, gap G-L1-088).

### D11. Manifest version stays `19.0.1.0.0`

- **Decision**: brief §3 and conventions §8: level 1 = `19.0.1.0.0`; first release, no migration.
  Upgrade safety is checked with `scripts/check_reinstall.sh` (install, uninstall, reinstall,
  clean log) and by stable XML ids (G-L1-087).

## Verified Odoo 19 facts

| Fact | Source |
|---|---|
| Portal pages load JS translations from `/website/translations`, which calls `get_translation_frontend_modules()` and adds the `mods` parameter | `addons/http_routing/controllers/main.py:12-18` |
| Session info carries `translationURL = '/website/translations'` and the translations hash | `addons/http_routing/models/ir_http.py:275-276` |
| `get_translation_frontend_modules()` = names from `_get_translation_frontend_modules_name()` (+ domain-selected installed modules); base list is `['web']` | `addons/http_routing/models/ir_http.py:288-315` |
| `portal` adds itself to that list | `addons/portal/models/ir_http.py:10-13` |
| `website` adds installed modules whose name contains `website` | `addons/website/models/ir_http.py:291-295` |
| Generic web client route `/web/webclient/translations` (`auth='public'`) | `addons/web/controllers/webclient.py:46` |
| Only `.po` entries carrying the `odoo-javascript` comment are served as web translations | `odoo/tools/translate.py:58`, `1905-1913` |
| `_get_translations_for_webclient` returns lang parameters: `direction`, `date_format`, `week_start` | `odoo/addons/base/models/ir_http.py:411-436` |
| `odoo-bin i18n` has sub-commands `import`, `export`, `loadlang`; export has `-l` languages and a `pot` token | `odoo/cli/i18n.py:42-103`, `176-228` |
| `i18n loadlang` calls `load_language(cr, code)` | `odoo/cli/i18n.py:248-252` |
| `PoFileReader` class (reads `.po` rows) | `odoo/tools/translate.py:822` |
| Arabic is `base.lang_ar`, code `ar_001`, direction Right-to-Left, `week_start` `6` | `odoo/addons/base/data/res.lang.csv:4` |
| `res.lang.direction` selection `ltr`/`rtl`; `week_start` selection | `odoo/addons/base/models/res_lang.py:85`, `91` |
| Server option `--with-demo` (default False) and `--without-demo` | `odoo/tools/config.py:238-240` |
| `assertQueryCount(default=0, flush=True, **counters)`: fails above, logs below the expected value | `odoo/tests/common.py:604-658` |
| Cursor attribute `sql_log_count` increments per query | `odoo/sql_db.py:347`, `356`, `451` |
| `format_time(env, value, tz=False, time_format='medium', lang_code=None)`; `format_datetime(env, value, tz=False, dt_format='medium', ...)` | `odoo/tools/misc.py:1531`, `1480` |
| `hr.leave.type.virtual_remaining_leaves` is computed per employee (context) | `addons/hr_holidays/models/hr_leave_type.py:64`, `289-299` |
| `hr.employee.last_attendance_id` (stored), `last_check_in`, `last_check_out`, `attendance_state` (`checked_in`/`checked_out`) | `addons/hr_attendance/models/hr_employee.py:21-33` |
| A real Apps listing: manifest `images`, `static/description/index.html`, `icon.png`, `cover.png` (pattern of the author's previous addon) | `addons/hr/__manifest__.py:10` (`images` key); `odoo-real-estate-eg/addons/real_estate_eg/__manifest__.py:10` |
| Apps Store reads modules at the repository root; the `19.0` branch is generated by `scripts/release_apps.sh` from a `modules` list | `odoo-real-estate-eg/scripts/release_apps.sh:23` (copied by spec 001, list changed to the three addons) |
| Native hr demo makes the default user group imply `hr.group_hr_manager` (demo internal users get HR manager rights) | `addons/hr/data/hr_demo.xml:8-11` |

## Notes

- The file names of `i18n export` are `<addon>/i18n/<addon>.pot` and `<addon>/i18n/ar.po` (the `iso_code` of
  the language): read in `odoo/cli/i18n.py`, `_export`, and seen in a run of `make i18n` (T009) on 2026-12-24.
- An export over an existing `ar.po` loses the Arabic of the Python texts: `_export_file` opens the file for writing
  (`odoo/odoo/cli/i18n.py`) before the reader takes the code translations from the same file
  (`odoo/odoo/tools/translate.py:1861-1903`). Seen on 2026-12-25; `scripts/finish_po.py` takes them back.
- Whether `_t()` strings reach a portal page without the `website` addon was never tested and is no longer
  needed (D6).
- The portal footer has Odoo's language list when two languages are active
  (`addons/portal/views/portal_templates.xml:67-95`). It is the only way for an employee to change the
  language: `/my/account` sends them to the profile (spec 003). Run over HTTP on 2026-12-25 (demo
  database, Mona, user agent of a browser): the link `/ar/my/ess` opens the page with `dir="rtl"` and sets the cookie
  `frontend_lang`; the next pages without `/ar` are sent to their `/ar/...` address. The look is MANUAL (T034, T035).
- Spec 005's method names `_hpe_annual_leave_balance()` and `_hpe_pending_leave_count()` (005
  `contracts/methods.md` 1.15 and 1.17) are the only 005 names this spec relies on; the card
  methods are defined in `contracts/methods.md` of this spec. Architecture §4.4 shows the card in
  `models/hr_employee.py` of the leave addon; the final owner is this spec's
  `models/hr_employee_dashboard.py` (gap G-L1-101).
