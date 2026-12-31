# Contract: HTTP routes of spec 003

Addon `hr_portal_eg`. New controller files `controllers/profile.py` (class `HrPortalProfile(HrPortal)`) and
`controllers/account_guard.py` (class `HrPortalAccountGuard(HrPortal)`). Spec 003 adds **three GET pages** and
**overrides three native routes**. It adds no POST route, no JSON route and no JavaScript. The conventions of spec 002
`contracts/routes.md` section 1 apply to every route here (employee from the session, 303 to
`/my?hpe_notice=no_access` when none, `Cache-Control: no-store` through `_hpe_render`, fixed texts, 404 for anything not
found or not owned, `readonly=True` for GET).

## 1. The three pages

```python
@route("/my/ess/profile", type="http", auth="user", website=True, readonly=True, methods=["GET"])
def hpe_profile(self, **kw): ...

@route("/my/ess/contract", type="http", auth="user", website=True, readonly=True, methods=["GET"])
def hpe_contract(self, **kw): ...

@route("/my/ess/department", type="http", auth="user", website=True, readonly=True, methods=["GET"])
def hpe_department(self, **kw): ...
```

Common behaviour (processing steps, in this order):

1. `employee = self._hpe_employee_or_redirect()`; `if not isinstance(employee, models.BaseModel): return employee`
   (spec 001 contract: the helper returns the employee **or** a 303 response to `/my?hpe_notice=no_access`).
2. `values = {"employee": employee, "<key>": employee._hpe_<page>_values()}` with key `profile`, `contract` or
   `department`.
3. `return self._hpe_render("hr_portal_eg.portal_hpe_<page>", values, "<page>")`.

`**kw` is accepted so that stray query parameters never raise, and is **not read**: no value of it is used.

| Item | profile | contract | department |
|---|---|---|---|
| Path | `/my/ess/profile` | `/my/ess/contract` | `/my/ess/department` |
| Method | GET only | GET only | GET only |
| Template | `hr_portal_eg.portal_hpe_profile` | `hr_portal_eg.portal_hpe_contract` | `hr_portal_eg.portal_hpe_department` |
| `page_key` (`hpe_page_key`, highlights the tile in the navigation) | `profile` | `contract` | `department` |
| Breadcrumbs | Home > Employee Self-Service > My Profile | ... > My Contract | ... > My Department |
| Query parameters used | none (`hpe_notice` is read by `_hpe_render` only) | none | none |
| Template value | `profile` dict (data-model 2.1) | `sheet` dict, with the `contract` dict (2.2) inside (spec 018) | `department` dict (2.3) |
| Success | 200 | 200 | 200 |
| No portal employee (Sara, Omar with flag off, plain internal user, revoked or archived employee, user without the group) | 303 `Location: /my?hpe_notice=no_access` | same | same |
| Anonymous | 303 to `/web/login?redirect=<path>` (Odoo, `auth="user"`) | same | same |
| Headers | `Cache-Control: no-store` | same | same |
| Other methods (POST, PUT, DELETE) | not routed: never 200, nothing changes | same | same |
| Paths with an id, such as `/my/ess/contract/12` | no route: 404 | 404 | 404 |

### 1.1 Page structures (ids and classes used by tests)

```html
<section class="o_hpe_page o_hpe_profile" id="hpe_profile">
  <h2 class="h4 mb-3">My Profile</h2>
  <div class="card mb-3"><div class="card-body">
    <div class="o_hpe_identity">
      <img class="o_hpe_avatar rounded-circle" src="data:image/..." alt="">  <!-- present when avatar is not empty -->
      <dl class="o_hpe_info mb-0"> <dt class="visually-hidden">Name</dt><dd>...</dd> <dt class="visually-hidden">Job title</dt><dd>...</dd> </dl>
    </div>
    <dl class="o_hpe_info row mb-0"> <dt class="col-sm-4 text-muted">Company</dt><dd class="col-sm-8">...</dd> ... </dl>
  </div></div>
  <p class="text-muted small">These details are managed by HR. To change them, please contact HR.</p>
</section>
```

Beside the photo: Name, Job title (labels only for screen readers). Rows below, in order: Company, Department, Work email, Work phone, Work mobile.

```html
<section class="o_hpe_page o_hpe_contract" id="hpe_contract">
  <h2>My Contract</h2>  <a href="/my/ess/contract/pdf">Download PDF</a>
  <div class="card o_hpe_sheet">                    <!-- portal_hpe_contract_sheet, also used by the PDF -->
    <section id="hpe_contract_parties">             <!-- 1. Parties: Employer, Employee -->
    <section id="hpe_contract_job">                 <!-- 2. Job: Job title, Department, Manager, Work location -->
    <section id="hpe_contract_contract">            <!-- 3. Contract period: Type, Status badge, Start, End, Trial period end -->
    <section id="hpe_contract_schedule">            <!-- 4. Working hours: hours per week, table.o_hpe_week; the name only without rows -->
    <section id="hpe_contract_wage">                <!-- 5. Wage: Monthly gross wage -->
  </div>
</section>
```

Since spec 018 (C-16) the page is one sheet; the route of the PDF is in `specs/018-first-use-changes/contracts/routes.md` §5. The wage part exists only
when the contract values have the key `wage`; the test uses its id. With the switch off the id is absent and so is the label.

```html
<section class="o_hpe_page o_hpe_department" id="hpe_department">
  <h2 class="h4 mb-3">My Department</h2>
  <dl class="o_hpe_info row"> Department, Manager </dl>
  <ul class="list-group" id="hpe_department_members"><li class="list-group-item">Name - Job title [You]</li> ...</ul>
  <p class="text-muted small" t-if="truncated">Showing 100 of 130 colleagues.</p>
</section>
```

### 1.2 Error and edge handling

| Case | Answer |
|---|---|
| Employee has no version | contract page shows the empty state "No contract information" (still 200) |
| Employee without department | department page shows the empty state "No department" (200) |
| Any query parameter (`employee_id`, `id`, `version_id`, `department_id`, `wage`) | ignored |
| Exception inside a values method | not caught: Odoo answers 500 and logs; the user never sees the message of the exception. The methods are written not to raise on missing data (all values default to `""`) |
| Language other than English | strings translated by spec 006; dates and amounts follow the language already |

## 2. Overridden native routes (account guard)

Each override is re-decorated with a bare `@route()` (research F51), so the routing (path, methods, auth, CSRF, type) is
inherited from `portal.controllers.portal.CustomerPortal` unchanged.

### 2.1 `GET /my/account` (method `account`)

```python
@route()
def account(self, **kwargs): ...
```

| Case | Answer |
|---|---|
| The partner of the user belongs to an **active** employee (`res.partner.employee_ids`, sudo, bool) and a portal employee resolves | 303 `/my/ess/profile?hpe_notice=contact_managed` |
| The same, but no portal employee resolves (flag off, other company) | 303 `/my?hpe_notice=contact_managed` |
| Anyone else (Sara, other customers) | native `super().account(**kwargs)` |

`/my/account?redirect=/my/addresses` is covered (the query is ignored by the guard).

### 2.2 `POST /my/address/submit` (method `portal_address_submit`)

```python
@route()
def portal_address_submit(self, partner_id=None, **form_data): ...
```

| Case | Answer |
|---|---|
| `partner_id` converts to an int and that partner is the work contact of an active employee (`employee_ids`, sudo, bool) | HTTP 200, body `{"invalid_fields": [], "messages": ["Your contact details are managed by HR. Please contact HR to change them."]}` (string produced by `json.dumps`, like the native method); nothing is written |
| An active employee is linked to the user and `vat` is sent with a value other than the Tax ID of the user's main contact (`commercial_partner_id`), whatever `partner_id` is, also when `vat` is sent as a file part | the same refusal; nothing is written (G-L1-118). The native form sends the current value, so normal edits pass |
| Otherwise: `partner_id` missing, not a number, unknown, or a partner that is not an employee contact (for example a child delivery address, a customer's own partner) | native `super().portal_address_submit(partner_id=partner_id, **form_data)` |
| No CSRF token | Odoo's native 400 (unchanged: the route keeps CSRF) |

The guard runs before the native code, so native validation, `sudo()` writes and creation of new addresses are not
reached for an employee contact.

### 2.3 `POST /my/deactivate_account` (method `deactivate_account`)

```python
@route()
def deactivate_account(self, validation, password, **post): ...
```

| Case | Answer |
|---|---|
| An active employee is linked to the current user (`hr.employee.user_id`, sudo, bool) | 303 `/my?hpe_notice=account_managed`; the user is not deactivated, not logged out; the password is not checked |
| Anyone else | native `super().deactivate_account(validation, password, **post)` |

## 3. Notice codes added (through `HrPortalAccountGuard._hpe_notice_messages`, `super()` first)

| Code | Text |
|---|---|
| `contact_managed` | "Your contact details are managed by HR. Please contact HR to change them." |
| `account_managed` | "Your account is linked to your employee record, so it cannot be deleted here. Please contact HR." |

Both are displayed by spec 001's notice template on `/my` and on every page rendered by `_hpe_render`.

## 4. Routes NOT added or changed

| Not added | Reason |
|---|---|
| Any edit, save, upload or POST route for profile or contract data | decision G-L1-031: employees change nothing in release 1.0 |
| `/my/ess/profile/<id>`, `/my/ess/contract/<id>` | no page takes an id (brief section 6 rule 5) |
| A JSON endpoint for the pages | no JavaScript, no AJAX |
| `/my/security` (password change) | unchanged and allowed |
| `/my/addresses` and `/my/address` (GET) | unchanged (a customer's own addresses); the employee's contact cannot be changed there because the submit is guarded (gap G-L1-039) |

## 5. Test obligations

| Test | Class | Check |
|---|---|---|
| each page 200, `no-store`, values of the session employee | `TestProfilePages`, `TestContractPage`, `TestDepartmentPage` | HTML contains Mona's values |
| query parameters ignored | `TestProfileAccess` | `?employee_id=<B>`, `?id=<B>`, `?version_id=<old>` show A's data |
| id paths 404 | `TestProfileAccess` | `assertHpeNotFound("/my/ess/contract/<B id>")` and for profile |
| non-GET not 200 | `TestProfileAccess` | POST with CSRF to each page: status in (400, 404, 405) and no change |
| anonymous redirect | `TestProfileAccess` | `assertRedirectsToLogin` for each page |
| Sara, Omar, plain internal, Karim (internal, not flagged) | `TestProfileAccess` | 303 `/my?hpe_notice=no_access` |
| revoke, archive, group removed, flag cleared mid-session | `TestProfileAccess` | 200 then 303 in one session |
| Ahmed isolation and per-company wage | `TestWageExposure` | own values; wage follows his company |
| account guard | `TestAccountGuard` | Mona refused on three paths, Sara unchanged, nothing written |
