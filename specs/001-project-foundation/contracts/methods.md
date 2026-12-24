# Contract: Methods (spec 001)

Signatures are final; later specs call them exactly like this.

## 1. `hr.employee` (`hr_portal_eg/models/hr_employee.py`)

| Method | Signature | Behaviour |
|---|---|---|
| `_hpe_get_portal_employee` | `(self) -> hr.employee` | Employee of `env.user` in `env.company` with `hpe_portal_enabled`, requires `group_hpe_employee`; empty recordset otherwise; never raises; result in the caller's env (not sudo) |
| `_hpe_today` | `(self) -> datetime.date` | `fields.Date.context_today(self.with_context(tz=tz))` with `tz = self.sudo()._get_tz()` (`# sudo:` comment, G-L1-111); `self.ensure_one()` |
| `_hpe_portal_header_values` | `(self) -> dict` | `{"name": str, "job_title": str, "department": str, "company": str}`; plain strings, empty string when missing; reads under `sudo()` with a `# sudo:` comment, restricted to those four fields |
| `_hpe_service_tiles` | `(self) -> list[dict]` | `[]`; tile dict `{key, sequence, title, url, icon, badge}` |
| `_hpe_dashboard_cards` | `(self) -> list[dict]` | `[]`; card dict `{key, sequence, title, value, subtitle, url, tone}` |

## 2. `HrPortal(CustomerPortal)` (`hr_portal_eg/controllers/portal.py`)

| Method | Signature | Behaviour |
|---|---|---|
| `_hpe_employee_or_redirect` | `(self) -> hr.employee \| werkzeug.wrappers.Response` | employee, or `self._hpe_redirect("/my", notice="no_access")`; callers do `employee = ...; if not isinstance(employee, models.BaseModel): return employee` |
| `_hpe_redirect` | `(self, path: str, notice: str \| None = None) -> Response` | `request.redirect(path + "?hpe_notice=" + notice, code=303)` (uses `&` when `path` already has `?`); `path` must start with a single `/`, with no backslash and no control character, else `ValueError` (`/\evil.com` is an open redirect in browsers); unknown notice code allowed (checked when displayed) |
| `_hpe_render` | `(self, template: str, values: dict, page_key: str) -> Response` | pops `employee` and the optional `hpe_title` (the last breadcrumb) from values; adds the values of `_prepare_portal_layout_values()`; sets `page_name="hpe_"+page_key`, `hpe_page_key`, `hpe_employee` (`_hpe_portal_header_values()`), `hpe_nav_items`, `hpe_breadcrumbs`, `hpe_notice`, `hpe_notice_tone`; `request.render(template, values)` with header `Cache-Control: no-store` |
| `_hpe_breadcrumbs` | `(self, title: str \| None) -> list[dict]` | `[{"name": "Home", "url": "/my"}, {"name": "Employee Self-Service", "url": "/my/ess"}, {"name": title, "url": None}]`; last item omitted when `title` is None |
| `_hpe_notice_messages` | `(self) -> dict[str, str]` | `{"no_access": _("Your account does not have access to Employee Self-Service. Please contact HR.")}`; extended with `super()` |
| `_hpe_notice_tones` | `(self) -> dict[str, str]` | `{}`; maps a notice code to its alert tone (`success`, `info`, `warning`, `danger`); extended with `super()`. `_hpe_notice_tone(code)` returns the tone, `warning` for a code that is not in the dict |
| `_hpe_generic_error` | `(self) -> str` | `_("Something went wrong. Please try again or contact HR.")` |
| `_hpe_error_message` | `(self, exc: Exception) -> str` | the text of an `HpeUserError` (§3, fixed text we raised), else `_hpe_generic_error()`; a native `UserError`, `ValidationError`, `AccessError` or `LockError` gives the generic text, because it may name employees or records; never exposes a traceback or SQL |
| `_hpe_sort_items` | `(self, items: list[dict]) -> list[dict]` | stable sort by `(item.get("sequence", 100), item.get("key", ""))` |
| `home` | `(self, **kw)` | carries a bare `@route()` (see `routes.md` §2); `super().home(**kw)`, then adds the notice from `kw.get("hpe_notice")` to `response.qcontext` |
| `hpe_dashboard` | `(self, **kw)` | route `GET /my/ess`, see `routes.md` |

`_` here is `request.env._`. Methods are not routes; they start with `_hpe_` so they cannot be
called remotely.

## 3. `odoo.addons.hr_portal_eg.tools.validation`

| Function | Signature | Result / errors |
|---|---|---|
| `parse_float` | `(value, minimum=None, maximum=None) -> float` | strips; accepts `,` or `.` as decimal separator; rejects `nan`, `inf`, empty, non-numbers: `HpeUserError("Please enter a valid number.")`; out of range: `HpeUserError("Please enter a number between %(min)s and %(max)s.")`, or "Please enter a valid number." when only one bound is given |
| `parse_int` | `(value, minimum=None, maximum=None) -> int` | same messages; `"1.5"` is invalid |
| `parse_date` | `(value) -> datetime.date` | ISO `YYYY-MM-DD` only: `HpeUserError("Please enter a valid date.")` |
| `parse_datetime_local` | `(value, tz_name) -> datetime.datetime` | `YYYY-MM-DDTHH:MM` in the employee tz, returns naive UTC datetime; invalid: "Please enter a valid date." |
| `clean_text` | `(value, max_len, required=False) -> str` | strips, collapses `\r\n`, removes control characters; too long: `HpeUserError("The text is too long. The maximum is %(max)s characters.")`; empty and required: `HpeUserError("This field is required.")` |
| `validate_upload` | `(file_storage, max_bytes=HPE_DEFAULT_MAX_BYTES, allowed_mimetypes=HPE_ALLOWED_MIMES) -> tuple[str, str, bytes]` | returns `(filename, mimetype, content)` (brief §12); empty: "The file is empty."; too large: "The file is too large. The maximum size is %(max_mb)s MB."; wrong type: "This file type is not allowed. Allowed types: PDF, JPEG, PNG, WEBP." |

`HpeUserError(UserError)` is defined in this module. Later specs raise it, not a plain `UserError`, for every
fixed message that `_hpe_error_message` must show to an employee.

All messages are built with `LazyTranslate(__name__)`; values are passed to it as keyword arguments at the
`raise` line, because a lazy string does not support `%` (G-L1-112).
File names are reduced to their basename, without control, hidden and direction characters, and cut to 100 characters. The
name always ends with an extension of the detected type (`HPE_MIME_EXTENSIONS`): `run.exe` with the content of a PDF
becomes `run.exe.pdf`. A type passed in `allowed_mimetypes` needs an entry there.

## 4. `HpeTestCommon` and `HpeHttpCommon` (`hr_portal_eg/tests/common.py`)

| Item | Signature | Behaviour |
|---|---|---|
| `_hpe_setup_base` | `classmethod (cls) -> None` | idempotent (guard attribute `cls._hpe_ready`); creates fixtures of data-model §6; called explicitly by subclasses in their own `setUpClass`, not by the base `setUpClass` |
| attributes | - | `company_a`, `company_b`, `employee_a`, `employee_b`, `employee_c`, `user_a`, `user_b`, `user_c`, `user_customer`, `user_officer`, `user_manager`, `user_internal_plain` |
| `_hpe_login` | `(self, login: str) -> None` (HttpCase) | `self.authenticate(login, login + "x" * (8 - len(login)))` |
| `_hpe_post` | `(self, path, data=None, files=None)` (HttpCase) | `url_open(path, data={**(data or {}), "csrf_token": self._hpe_csrf()}, files=files, allow_redirects=False)` |
| `_hpe_csrf` | `(self) -> str` (HttpCase) | `odoo.http.Request.csrf_token(self)` |
| `assertHpeNotFound` | `(self, url, method="GET", data=None)` (HttpCase) | asserts status 404 for the logged-in session; POST adds the CSRF token |
| `assertRedirectsToLogin` | `(self, url)` (HttpCase) | anonymous request: status 303 or 302 with `/web/login` in `Location` |
| `assertCallKwDenied` | `(self, login, model, method, args)` (HttpCase) | logs in, posts JSON-RPC `/web/dataset/call_kw/<model>/<method>`, asserts an access error (`odoo.tests.common.JsonRpcException`), with the `odoo.http` logger muted so the expected refusal does not fail the log check |
| `_hpe_env_as` | `(self, user) -> Environment` (HpeTestCommon) | `self.env(user=user)` |

## 5. Scripts

| Script | Usage | Exit |
|---|---|---|
| `scripts/check_odoo_log.sh` | `<log> [--no-tests] [addon...]` | 0 clean; 1 on any ` WARNING `, ` ERROR `, ` CRITICAL ` line or when a named addon ran no test |
| `scripts/release_apps.sh` | `DRY_RUN=1 scripts/release_apps.sh` | lists the three addons; without `DRY_RUN` prepares the `19.0` branch (spec 006 approval needed to push) |

## 6. Makefile

Variables `ADDON` (default: all three), `ADDONS`, `TEST_TAGS`, `DB`, `ODOO_BIN`, `ARGS`, `VENV=venv`.
Targets: `help`, `setup`, `rtlcss`, `run`, `test`, `demo`, `coverage`, `test-ci`, `demo-ci`, `lint`,
`shell`, `release-apps`. Pattern: `make test ADDON=hr_portal_eg TEST_TAGS=/hr_portal_eg:TestGroups.test_implied_groups`.
Ports: 8020; databases `hrp_dev`, `hrp_test`, `hrp_demo`; role `odoo19_hr_portal`.
