# Routes: My Requests center

All routes live in `addons/hr_portal_eg/controllers/requests.py`, class
`HrPortalRequests(HrPortal)` (`HrPortal` from `odoo.addons.hr_portal_eg.controllers.portal`,
spec 002).

## `GET /my/ess/requests` and `GET /my/ess/requests/page/<int:page>`

| Item | Value |
|---|---|
| Decorator | `@http.route(['/my/ess/requests', '/my/ess/requests/page/<int:page>'], type='http', auth='user', website=True, methods=['GET'])` |
| Method name | `hpe_requests(self, page=1, status='all', source='all', date_from='', date_to='', search='', sortby='date_desc', **kw)` (`kw` is ignored, never used) |
| CSRF | not applicable (`GET`, read-only) |
| Employee | `employee = self._hpe_employee_or_redirect()`; if the result is not an `hr.employee` recordset, return it unchanged (redirect to `/my` with the fixed message of 002) |
| Ownership | no record id is received; every row comes from `employee._hpe_collect_requests()`, whose sources filter on `employee_id = employee.id` |
| Template | `hr_portal_eg.portal_hpe_requests`, rendered with `self._hpe_render('hr_portal_eg.portal_hpe_requests', values, 'requests')` |

### Parameters

| Name | Source | Validation | On invalid |
|---|---|---|---|
| `page` | route converter `<int:page>` | integer; clamped by `pager()` to `[1, page_count]` | last or first page |
| `status` | query string | `status == 'all' or status in HPE_REQUEST_STATUSES` | `'all'` |
| `source` | query string | `'all'` or a `source_key` present in `source_options` | `'all'` |
| `date_from`, `date_to` | query string, `YYYY-MM-DD` | empty string = not set; otherwise `parse_date(value)` from `odoo.addons.hr_portal_eg.tools.validation` inside `try/except (UserError, ValueError)`; if both set and `date_from > date_to`, both are dropped | value dropped, `date_error = True` |
| `search` | query string | `str(search).strip()[:HPE_REQUESTS_SEARCH_MAX]` | — |
| `sortby` | query string | `sortby in HPE_REQUEST_SORTINGS` | `'date_desc'` |

### Processing (in this order)

1. Resolve `employee` (see above).
2. Parse the parameters as in the table.
3. `start_utc, end_utc = employee._hpe_requests_utc_bounds(date_from, date_to)`.
4. `rows = employee._hpe_collect_requests(date_from=start_utc, date_to=end_utc)`.
5. `Employee = request.env['hr.employee']`; `rows = Employee._hpe_clean_requests(rows)`.
6. `source_options = Employee._hpe_request_source_options(rows)`; validate `source` against it.
7. `filtered = Employee._hpe_filter_requests(rows, status=status, source=source, date_from=start_utc, date_to=end_utc, search=search, sortby=sortby)`.
8. `url_args` = only the non-default filters (`status`, `source`, `date_from`, `date_to` as
   `YYYY-MM-DD`, `search`, `sortby`).
9. `pager_values = pager(url='/my/ess/requests', total=len(filtered), page=page, step=HPE_REQUESTS_PAGE_SIZE, url_args=url_args)`
   (`pager` imported from `odoo.addons.portal.controllers.portal`).
10. `page_rows = employee._hpe_requests_display_rows(filtered[offset:offset + HPE_REQUESTS_PAGE_SIZE])`
    with `offset = pager_values['offset']`.
11. Render.

### Template values (all plain Python values; no recordset)

| Key | Content |
|---|---|
| `rows` | list of display dicts (row keys + `date_display`, `status_label`, `badge_class`) |
| `pager` | dict from `pager()` |
| `filters` | `{'status', 'source', 'date_from' (str or ''), 'date_to' (str or ''), 'search', 'sortby'}` |
| `filters_active` | `bool`: any filter differs from its default |
| `status_options` | list of `(key, label)`: `('all', 'All statuses')` then the seven statuses |
| `source_options` | list of `(key, label)` from step 6 (filter hidden when `len < 2`) |
| `sort_options` | list of `(key, label)`: `date_desc` "Newest first", `date_asc` "Oldest first", `name` "Name", `status` "Status" |
| `date_error` | `bool` |
| `total` | `len(filtered)` |

### Responses

| Case | Response |
|---|---|
| Success | HTTP 200, page `hr_portal_eg.portal_hpe_requests` |
| Anonymous visitor | HTTP 303 redirect to `/web/login?redirect=...` (Odoo `auth='user'`) |
| Logged-in user without portal employee (for example `sara.customer`) | the response of `_hpe_employee_or_redirect()` (redirect to `/my`, fixed message from 002) |
| No request at all (`not rows` and not `filters_active`) | HTTP 200, empty state text "You have not made any request yet." plus the employee's service tiles other than `requests` as links |
| No match (`not filtered` and `filters_active`) | HTTP 200, text "No request matches your filters." and link "Clear filters" to `/my/ess/requests` |
| Invalid date | HTTP 200, alert (`alert alert-warning`) "The date filter was ignored because it is not valid." |
| Any other exception | not caught here (Odoo's standard 500 page); no message built from the exception |

### Fixed user-facing strings (all translatable)

- Page title: "My Requests"
- "You have not made any request yet."
- "No request matches your filters."
- "Clear filters"
- "The date filter was ignored because it is not valid."
- Filter labels: "Status", "Source", "From", "To", "Search", "Sort by", "Apply"
- Status option "All statuses"; source option "All sources"
- Sort labels: "Newest first", "Oldest first", "Name", "Status"
- Column headers: "Request", "Type", "Requested on", "Status"
