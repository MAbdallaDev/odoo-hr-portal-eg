# Methods: My Requests center

Translations in Python use `self.env._("...")` (constitution, platform constraints).

## Core addon `hr_portal_eg`, model `hr.employee` (file `addons/hr_portal_eg/models/hr_employee.py`)

### `_hpe_collect_requests(self, date_from=None, date_to=None, limit_per_source=HPE_REQUESTS_SOURCE_LIMIT)`

- **Contract**: brief §12 extension point. `self` is one employee (`self.ensure_one()`).
- **Inputs**: `date_from`, `date_to`: naive UTC `datetime` or `None`; rows must satisfy
  `date_from <= row['date'] < date_to` when given. `limit_per_source`: positive `int`.
- **Returns**: `list` of row dicts (see `data-model.md` §2). Core implementation returns `[]`.
- **Extension rule**: every override is
  `rows = super()._hpe_collect_requests(date_from=date_from, date_to=date_to, limit_per_source=limit_per_source)`,
  then `rows.extend(<own rows>)`, then `return rows`. An override MUST NOT remove or modify rows
  of other sources.
- **Raises**: nothing on purpose.
- **Side effects**: none (read-only).
- **Callers**: `HrPortalRequests.hpe_requests`, `_hpe_pending_request_count`.

### `_hpe_requests_utc_bounds(self, date_from, date_to)`

- `self`: one employee. `date_from`, `date_to`: `datetime.date` or `None`.
- Returns `(start_utc, end_utc)`: `start_utc` = local midnight of `date_from` converted to naive
  UTC (or `None`); `end_utc` = local midnight of `date_to + 1 day` converted to naive UTC (or
  `None`). The timezone is `pytz.timezone(self.sudo()._get_tz())` (sudo: portal users cannot read
  `hr.employee`; the record is the session employee). Use `tz.localize(datetime.combine(d, time.min))`
  then `.astimezone(pytz.utc).replace(tzinfo=None)`.
- Raises nothing; no side effect.

### `@api.model _hpe_request_status_labels(self)`

- Returns `{'draft': 'Draft', 'pending': 'Pending', 'returned': 'Returned', 'approved': 'Approved', 'refused': 'Refused', 'done': 'Done', 'cancelled': 'Cancelled'}` translated with `self.env._`.

### `@api.model _hpe_validate_request_row(self, row)`

- Returns `True` when the row respects `data-model.md` §2, else `False`. Never raises (wrap type
  checks so that any unexpected type returns `False`).

### `@api.model _hpe_clean_requests(self, rows)`

- Returns the list of rows for which `_hpe_validate_request_row` is `True`; for each dropped row
  logs `_logger.warning("Dropping invalid My Requests row from source %s", source_key)` where
  `source_key = row.get('source_key') if isinstance(row, dict) else None`.

### `@api.model _hpe_request_source_options(self, rows)`

- Returns `[(source_key, source_label), ...]` without duplicates, sorted by `source_label.casefold()`.

### `@api.model _hpe_filter_requests(self, rows, status='all', source='all', date_from=None, date_to=None, search='', sortby='date_desc')`

- **Inputs**: cleaned rows; filter values already validated by the controller (the method
  re-checks: unknown `status`, `source`, `sortby` behave as their default).
- **Logic**: keep rows where (`status == 'all'` or `row['portal_status'] == status`) and
  (`source == 'all'` or `row['source_key'] == source`) and (`date_from is None` or
  `row['date'] >= date_from`) and (`date_to is None` or `row['date'] < date_to`) and
  (`not search` or `search.casefold() in row['name'].casefold()`).
- **Sort**: `date_desc`: key `(row['date'], row['res_id'])` reverse; `date_asc`: same key, not
  reversed; `name`: key `(row['name'].casefold(), -row['date'].timestamp())`; `status`: key
  `(HPE_REQUEST_STATUSES.index(row['portal_status']), -row['date'].timestamp())`.
- **Returns**: a new list. Pure function: no query, no side effect.

### `_hpe_requests_display_rows(self, rows)`

- `self`: one employee. Returns new dicts: each row plus `date_display` (`format_date(self.env,
  local_date)` where `local_date` is `row['date']` converted from UTC to the employee timezone),
  `status_label` (from `_hpe_request_status_labels()`), `badge_class` (from
  `HPE_REQUEST_STATUS_BADGE`). Does not modify the input rows.

### `_hpe_pending_request_count(self)`

- `self`: one employee. Returns `len([r for r in self._hpe_clean_requests(self._hpe_collect_requests()) if r['portal_status'] == 'pending'])`.

### Override `_hpe_service_tiles(self)` (contract from 002/006)

- Calls `super()`, appends
  `{'key': 'requests', 'sequence': 15, 'title': self.env._("My Requests"), 'url': '/my/ess/requests', 'icon': 'fa-inbox', 'badge': count or None}`
  where `count = self._hpe_pending_request_count()`. Returns the list.

### Override `_hpe_dashboard_cards(self)` (contract from 006)

- Calls `super()`, appends
  `{'key': 'requests_pending', 'sequence': 20, 'title': self.env._("Pending requests"), 'value': str(count), 'subtitle': self.env._("Waiting for a decision"), 'url': '/my/ess/requests?status=pending', 'tone': 'warning' if count else 'neutral'}`.

## Time-off addon `hr_portal_eg_leave`

### `hr.employee._hpe_collect_requests(...)` override (file `addons/hr_portal_eg_leave/models/hr_employee.py`)

- `rows = super()._hpe_collect_requests(date_from=date_from, date_to=date_to, limit_per_source=limit_per_source)`;
  `rows.extend(self._hpe_time_off_request_rows(date_from=date_from, date_to=date_to, limit=limit_per_source))`; return `rows`.

### `hr.employee._hpe_time_off_request_rows(self, date_from=None, date_to=None, limit=500)`

- `self.ensure_one()`.
- Domain: `[('employee_id', '=', self.id)]` plus `('create_date', '>=', date_from)` and
  `('create_date', '<', date_to)` when given.
- Query: `self.env['hr.leave'].sudo().search_fetch(domain, ['holiday_status_id', 'state', 'create_date', 'request_date_from', 'request_date_to', 'duration_display'], order='create_date desc, id desc', limit=limit)`
  with the comment `# sudo: employees have no ACL on hr.leave; the domain restricts to the session employee`.
- `labels = self.env['hr.leave']._hpe_time_off_state_labels()`; returns `[leave._hpe_request_row(labels) for leave in leaves]`.
- Query budget: 1 query for the leaves + 1 for the leave type names, whatever the number of rows.

### `@api.model hr.leave._hpe_time_off_state_labels(self)` (file `addons/hr_portal_eg_leave/models/hr_leave.py`)

- Returns `{'confirm': self.env._("Waiting for approval"), 'validate1': self.env._("Waiting for second approval"), 'validate': self.env._("Approved"), 'refuse': self.env._("Refused"), 'cancel': self.env._("Cancelled")}`.

### `hr.leave._hpe_request_row(self, labels=None)`

- `self.ensure_one()`; called on a sudo record by the method above.
- Returns
  `{'source_key': 'time_off', 'source_label': self.env._("Time off"), 'res_model': 'hr.leave', 'res_id': self.id, 'name': self.holiday_status_id.name or '', 'date': self.create_date, 'portal_status': HPE_LEAVE_STATUS_MAP.get(self.state), 'state_label': labels.get(self.state, ''), 'url': '/my/ess/time-off/%d' % self.id, 'summary': summary}`
  where `labels = self._hpe_time_off_state_labels()` (computed once per call).
- `summary`: `format_date(self.env, request_date_from)`; when `request_date_to` differs, append
  `" - " + format_date(self.env, request_date_to)`; when `duration_display`, append
  `" · " + duration_display`.
- A state missing from `HPE_LEAVE_STATUS_MAP` (a future Odoo change) gives `portal_status=None`;
  the core drops that row with a warning instead of crashing. The test
  `TestTimeOffRequestsSource.test_every_native_state_is_mapped` enumerates the native selection so
  such a change is caught before release.
- Performance note: `_hpe_time_off_request_rows` calls `_hpe_time_off_state_labels()` once and
  passes the dict down (signature `_hpe_request_row(self, labels=None)`; when `None`, it calls the
  label method itself).
