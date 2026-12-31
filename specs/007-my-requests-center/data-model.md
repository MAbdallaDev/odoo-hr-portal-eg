# Data model: My Requests center

This spec adds **no model, no field, no table, no ACL and no record rule**. It defines an
in-memory structure (the request row), module constants and the status mapping of every release 2.0
source.

## 1. Constants (in `addons/hr_portal_eg/models/hr_employee.py`, module level)

| Name | Value | Use |
|---|---|---|
| `HPE_REQUEST_STATUSES` | `('draft', 'pending', 'returned', 'approved', 'refused', 'done', 'cancelled')` | Allowed `portal_status` values, in this order (also the "status" sort order). |
| `HPE_REQUEST_STATUS_BADGE` | `{'draft': 'text-bg-secondary', 'pending': 'text-bg-warning', 'returned': 'text-bg-info', 'approved': 'text-bg-success', 'refused': 'text-bg-danger', 'done': 'text-bg-primary', 'cancelled': 'text-bg-light border'}` | CSS classes of the badge. |
| `HPE_REQUEST_SORTINGS` | `('date_desc', 'date_asc', 'name', 'status')` | Allowed `sortby` values; default `date_desc`. |
| `HPE_REQUESTS_SOURCE_LIMIT` | `500` | Default `limit_per_source`. |
| `HPE_REQUESTS_PAGE_SIZE` | `20` | Rows per page. |
| `HPE_REQUESTS_SEARCH_MAX` | `100` | Max length of the search term (longer input is cut). |
| `HPE_REQUEST_ROW_KEYS` | `('source_key', 'source_label', 'res_model', 'res_id', 'name', 'date', 'portal_status', 'state_label', 'url')` | Mandatory keys of a row (brief §12). |

In `addons/hr_portal_eg_leave/models/hr_leave.py`, module level:

| Name | Value |
|---|---|
| `HPE_LEAVE_STATUS_MAP` | `{'confirm': 'pending', 'validate1': 'pending', 'validate': 'approved', 'refuse': 'refused', 'cancel': 'cancelled'}` |

## 2. Request row (plain `dict`, brief §12)

| Key | Type | Required | Rule |
|---|---|---|---|
| `source_key` | `str` | yes | Matches `^[a-z][a-z0-9_]{0,31}$`. Release 2.0 values: `time_off`, `expense`, `maintenance`. Same key as in `_hpe_chatter_sources()` (008). |
| `source_label` | `str` | yes | Translated label of the source ("Time off", "Expenses", "Maintenance"). |
| `res_model` | `str` | yes | Technical model name (`hr.leave`, `hr.expense`, `maintenance.request`). Never shown. |
| `res_id` | `int` | yes | Record id (> 0). |
| `name` | `str` | yes | Display name of the request (may be empty string, never `False`). |
| `date` | `datetime.datetime` (naive, UTC) | yes | Request creation time (`create_date`). |
| `portal_status` | `str` | yes | One of `HPE_REQUEST_STATUSES`. |
| `state_label` | `str` | yes | Translated source-specific status label. |
| `url` | `str` | yes | Relative URL starting with `/my/ess/`. |
| `summary` | `str` | no (extra key) | Short translated text (period, amount, equipment). Empty string when not used. |

Validation (`hr.employee._hpe_validate_request_row(row)`): all mandatory keys present; `res_id`
is a positive `int`; `date` is a `datetime`; `portal_status in HPE_REQUEST_STATUSES`; `url`
is a `str` starting with `/my/ess/` and containing no `//` after the first character and no
`\`; otherwise the row is dropped and `_logger.warning("Dropping invalid My Requests row from
source %s", row.get('source_key'))` is logged (no row content in the log).

## 3. Status mapping per source

### 3.1 Time off (`hr.leave`, this spec)

| Native `state` | `portal_status` | `state_label` (English source string) |
|---|---|---|
| `confirm` | `pending` | Waiting for approval |
| `validate1` | `pending` | Waiting for second approval |
| `validate` | `approved` | Approved |
| `refuse` | `refused` | Refused |
| `cancel` | `cancelled` | Cancelled |

Row values: `source_key='time_off'`, `source_label=_('Time off')`, `res_model='hr.leave'`,
`name=holiday_status_id.name`, `date=create_date`, `url='/my/ess/time-off/%d' % id`,
`summary` = "`<request_date_from>` - `<request_date_to>` · `<duration_display>`" with dates
formatted by `odoo.tools.misc.format_date(env, d)` (single date when both are equal).

### 3.2 Expenses (`hr.expense`, implemented in spec 009)

| Native `state` | `portal_status` | `state_label` |
|---|---|---|
| `draft` | `draft` | Draft |
| `submitted` | `pending` | Waiting for approval |
| `approved` | `approved` | Approved |
| `posted` | `approved` | Approved, awaiting payment |
| `in_payment` | `approved` | Payment in progress |
| `paid` | `done` | Paid (or "Paid by the company" when `payment_mode == 'company_account'`) |
| `refused` | `refused` | Refused |

### 3.3 Maintenance requests (`maintenance.request`, implemented in spec 010)

| Condition (evaluated in this order) | `portal_status` | `state_label` |
|---|---|---|
| `archive` is `True` | `cancelled` | Cancelled |
| `stage_id.done` is `True` | `done` | stage name (translated, for example "Repaired", "Scrap") |
| otherwise | `pending` | stage name (for example "New Request", "In Progress") |

(Gap G-L2-016: no maintenance stage maps to `approved`.)

## 4. Filter state (controller only, not stored)

| Parameter | Type after parsing | Allowed values | Default | Invalid input |
|---|---|---|---|---|
| `status` | `str` | `'all'` or one of `HPE_REQUEST_STATUSES` | `'all'` | `'all'` |
| `source` | `str` | `'all'` or a `source_key` present in the employee's rows | `'all'` | `'all'` |
| `date_from` | `datetime.date` or `None` | any valid date | `None` | `None` + `date_error=True` |
| `date_to` | `datetime.date` or `None` | any valid date `>= date_from` | `None` | `None` + `date_error=True` (both dates dropped when `date_from > date_to`) |
| `search` | `str` | stripped, cut to 100 chars | `''` | — |
| `sortby` | `str` | one of `HPE_REQUEST_SORTINGS` | `'date_desc'` | `'date_desc'` |
| `page` | `int` (route converter) | `>= 1` | `1` | clamped by `pager()` |

## 5. ACLs and record rules

None added. The page reads native records only inside
`hr.employee._hpe_time_off_request_rows()` with `sudo()` and the domain
`[('employee_id', '=', self.id)]`; `group_hpe_employee` keeps zero access to `hr.leave`.
