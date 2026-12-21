# Contract: Python methods of spec 002

Addon `hr_portal_eg`. Names are fixed; later specs and the tests use them. Spec 001 names are reused, never
redefined: `_hpe_get_portal_employee`, `_hpe_today`, `_hpe_portal_header_values`, `_hpe_service_tiles`,
`_hpe_dashboard_cards`, `HrPortal._hpe_employee_or_redirect`, `_hpe_redirect`, `_hpe_render`, `_hpe_breadcrumbs`,
`_hpe_notice_messages`, `_hpe_generic_error`, `_hpe_sort_items`.

Conventions: every public method that changes access starts with the officer check; every `sudo()` carries a
`# sudo:` comment; messages go through `self.env._()`; private cores start with `_hpe_`.

## 1. `hr.employee` (file `models/hr_employee_access.py`)

### 1.1 `_hpe_check_officer(self)`

Raises `AccessError(self.env._("Only HR officers can grant or revoke portal access."))` unless
`self.env.user.has_group("hr_portal_eg.group_hpe_officer")` is true. Returns `None`. Uses `has_group` on the
caller itself (allowed for any user). It is called first by every public method below, and again inside the cores
(defence in depth, because the cores may be reached from the wizard).

### 1.2 `action_hpe_grant_portal_access(self)` (public, button)

- `self.ensure_one()`, `_hpe_check_officer()`.
- Returns `{"type": "ir.actions.act_window", "name": _("Grant Portal Access"), "res_model": "hr.portal.access.wizard",
  "view_mode": "form", "target": "new", "context": {"default_employee_id": self.id}}`.
- Reaching the wizard form for an employee of another company fails on the wizard's record rule when the dialog is
  saved (the employee is checked by the rule `rule_hr_portal_access_wizard_company`, and by the grant core).

### 1.3 `action_hpe_revoke_portal_access(self)` (public, button with confirm)

- `_hpe_check_officer()`, then `self._hpe_revoke_portal_access()` and logs a note per employee.
- Returns a `display_notification` client action: `{"type": "ir.actions.client", "tag": "display_notification",
  "params": {"type": "success", "message": _("Portal access revoked for %(name)s.", name=...), "sticky": False,
  "next": {"type": "ir.actions.client", "tag": "soft_reload"}}}`; for several records the message uses the count
  text of the first one (the button is shown on the single form; lists do not offer it).

### 1.4 `_hpe_grant_portal_access(self, login=None, send_invitation=True)` [STRONG]

Returns a dict `{"created": bool, "invited": bool, "invitation_failed": bool}`. `self.ensure_one()`.

Order of work (all validations before any write; failure raises and the transaction rolls back):

1. `_hpe_check_officer()`; read employee with the caller's rights (`self.check_access("write")`, which covers both
   ACLs and record rules in Odoo 19: an officer of company A cannot grant for company B).
2. `if not self.active:` raise `UserError("Archived employees cannot get portal access.")`.
3. `user = self.user_id`. If `user` (read with `# sudo:` because an officer may not read every user field):
   - not `user.active`: `UserError("The user linked to this employee is archived. Ask an administrator to restore it first.")`;
   - `user.company_id != self.company_id`: `UserError("The main company of the user must be the company of the employee.")`.
4. If no user:
   - `email = tools.email_normalize(login or self.work_email)`; if falsy: `UserError("Please enter a valid email address as the login.")`;
   - search `res.users` with `active_test=False` by `login = email` or `partner_id = self.work_contact_id.id` or
     `email = email` (`# sudo:` search by login only, nothing is returned to the caller); if found:
     `UserError("A user with this email already exists but is not linked to this employee. Ask an administrator to link it on the Settings tab of the employee.")`;
   - `self.work_contact_id` must exist (`_create_work_contacts` is native, called when missing through
     `self.sudo()._create_work_contacts()` under `# sudo:`); the contact email is set to `email` if empty;
   - create: `User = self.env["res.users"].sudo().with_context(no_reset_password=True)` (`# sudo:` the officer has no
     create right on users; the values are built here, none comes from the caller except the normalised email),
     `user = User._create_user_from_template({"login": email, "email": email, "partner_id": self.work_contact_id.id,
     "company_id": self.company_id.id, "company_ids": [Command.set([self.company_id.id])]})`; the result must be a
     portal user (`user._is_portal()`), else `UserError` and rollback (guards against a changed template);
   - link: `self.sudo().write({"user_id": user.id})` (`# sudo:` `user_id` is a restricted employee field).
5. Group: `group = self.env.ref("hr_portal_eg.group_hpe_employee")`; if `group not in user.all_group_ids`:
   `user.sudo().write({"group_ids": [Command.link(group.id)]})` (`# sudo:` assigning a group needs system rights;
   only this single, fixed group id is ever written).
6. `self.sudo().write({"hpe_portal_enabled": True})` (`# sudo:` field is read-only for the form, write rights of
   officers exist but the helper avoids the readonly check of tracking); no other field is touched.
7. Note: `self.message_post(body=_("Portal access granted by %(user)s.", user=self.env.user.name), subtype_xmlid="mail.mt_note")`.
8. Invitation: when `send_invitation` and (`created` or `user.state == "new"`): try
   `user.sudo().with_context(create_user=True).action_reset_password()` (`# sudo:` same reason as step 4);
   catch `UserError` only, log at info level `"portal invitation not sent for employee %s"` with the employee id
   (no address), set `invitation_failed`.

Idempotent: a second call finds the user, the group and the flag and does nothing visible (a second note is not
posted when nothing changed: the note is posted only when the flag or the group changed).

### 1.5 `_hpe_revoke_portal_access(self)` [STRONG]

Returns `None`. `_hpe_check_officer()` and `self.check_access("write")` unless the call comes from the archive hook (`self.env.context` key
`hpe_auto_revoke` is set by `write` and is only honoured when `self.env.su`, i.e. after the hook's own `sudo()`
(`# sudo:`); the check cannot be skipped by a caller-supplied context because a non-superuser context key is ignored).

For each employee that has the flag or the group:

1. `user = employee.user_id`; `employee.sudo().write({"hpe_portal_enabled": False})` (`# sudo:`).
2. If `user`: `others = self.env["hr.employee"].sudo().with_context(active_test=False).search_count([("user_id", "=", user.id),
   ("hpe_portal_enabled", "=", True), ("id", "!=", employee.id)])` (`# sudo:` count only, across companies).
   When `others == 0` and the group is on the user: `user.sudo().write({"group_ids": [Command.unlink(group.id)]})`.
3. The user is never archived, deleted, retyped, or logged out.
4. Note: "Portal access revoked by %(user)s." (or the archive text from the hook).

Calling it on an employee without flag and group is a no-op.

### 1.6 `write(self, vals)` override (archive hook) [STRONG]

If `vals.get("active") is False`: `flagged = self.filtered("hpe_portal_enabled")`; call `super().write(vals)` first, then
`flagged.with_context(hpe_auto_revoke=True).sudo()._hpe_revoke_portal_access()` with the archive note text.
No other key is inspected. Returns the result of `super()`.

### 1.7 `_compute_hpe_portal_state(self)`

See `data-model.md` §1.1.

### 1.8 `_hpe_max_upload_bytes(self)`

`self.ensure_one()`; returns `self.sudo().company_id.hpe_max_upload_mb * 1024 * 1024` (`# sudo:` read one integer of
the company; used by spec 003/005 upload routes after `_hpe_get_portal_employee()`). Returns the default 10 MB
in bytes when the value is falsy.

### 1.9 Constraint `_check_hpe_portal_user`

See `data-model.md` §3.1.

## 2. `hr.portal.access.wizard` (file `models/hr_portal_access_wizard.py`)

| Method | Behaviour |
|---|---|
| `_compute_user_id(self)` | `wizard.user_id = wizard.employee_id.user_id` (sudo read of the many2one id, `# sudo:`) |
| `_compute_login(self)` | user's login when a user is linked (`# sudo:`), else `tools.email_normalize(employee.work_email) or ""` |
| `default_get` | not overridden; the employee comes from `default_employee_id` of the context |
| `action_grant(self)` | `self.ensure_one()`; `self.employee_id._hpe_check_officer()`; `result = self.employee_id._hpe_grant_portal_access(login=self.login, send_invitation=self.send_invitation)`; returns the same `display_notification` dict as §1.3 with the grant messages of `data-model.md` §5.6 (invitation sent, failed, or none) and `next` `soft_reload` |

A second click on "Grant Access" for the same wizard is harmless (idempotent core).

## 3. `res.users` (file `models/res_users.py`)

### 3.1 `write(self, vals)` [STRONG]

```python
def write(self, vals):
    if not self.env.su and self.env.user._is_portal() and HPE_PORTAL_PROTECTED_USER_FIELDS & set(vals):
        raise AccessError(self.env._("You are not allowed to change these details yourself. Please contact HR."))
    return super().write(vals)
```

- Runs before `super()`, hence before the native escalation to `sudo()` (F3). `self.env.su` is false for RPC calls
  by the user himself; it is true in the `hr` sync, signup, wizard and every `sudo()` flow, which are therefore
  unaffected.
- The check is on the **caller** (`self.env.user`), not on `self`: a portal user cannot write protected fields of
  another user either (the native rule would also stop him; this is a second layer).
- `HPE_PORTAL_PROTECTED_USER_FIELDS` is defined in the same file (data-model §5.5) and currently has 33 names.
  The real rule is the sentinel test `test_protected_fields_cover_hr_self_writeable`, which fails if a name in
  `HR_WRITABLE_FIELDS` or `_get_employee_fields_to_sync()` is missing from the constant. The set intersection uses
  field names only; `vals` keys of other models do not matter.

## 4. `res.company` and `res.config.settings`

Fields only (data-model §1.2 and §1.3). No methods.

## 5. Controller `HrPortal` (file `controllers/portal.py`, extends the class of spec 001)

### 5.1 `_hpe_dashboard_items(self, employee)`

Returns a tuple `(cards, tiles)`:

```python
cards = self._hpe_sort_items(employee._hpe_dashboard_cards())
tiles = self._hpe_sort_items(self._hpe_clean_tiles(employee._hpe_service_tiles()))
return cards, tiles
```

Card dict keys read by the template: `key`, `sequence`, `title`, `value`, optional `subtitle`, `url`, `tone`.
Tile dict keys: `key`, `sequence`, `title`, `url`, `icon`, `badge`. Missing optional keys use defaults. 006 will wrap
the two calls with failure isolation but keep the name, signature and the tuple.

### 5.2 `_hpe_clean_tiles(self, tiles)`

Static filter. Returns a new list of copies where: `url` is a `str` that starts with `HPE_URL_PREFIX` (`"/my/ess"`)
and not with `"//"` (items failing are dropped); `icon` not matching `HPE_ICON_PATTERN` becomes `HPE_DEFAULT_ICON`;
`title` is coerced to `str`; `sequence` defaults to 100; `badge` stays as is (escaped by the template).

### 5.3 `hpe_dashboard(self, **kw)`

Route `GET /my/ess`, contract in `routes.md`. Flow: `employee = self._hpe_employee_or_redirect()`;
`if not isinstance(employee, models.BaseModel): return employee` (spec 001 returns either the employee
recordset or the redirect response, never a tuple); `cards, tiles = self._hpe_dashboard_items(employee)`;
build `values = {"hpe_cards": cards,
"hpe_tiles": tiles, "employee": employee, "header": employee._hpe_portal_header_values()}`; return
`self._hpe_render("hr_portal_eg.portal_hpe_dashboard", values, "dashboard")`.

This replaces spec 001's minimal route method of the same name and path (task T031 edits it; the route decorator,
URL and template id do not change).

### 5.4 `_prepare_home_portal_values(self, counters)`

```python
values = super()._prepare_home_portal_values(counters)
if not counters and not request.httprequest.path.rstrip("/").endswith("/my/counters"):
    values["hpe_has_access"] = bool(request.env["hr.employee"]._hpe_get_portal_employee())
return values
```

Called with `[]` by `home` (F42). `/my/counters` never receives our key, even when it is called with an empty
`counters` list; the path guard keeps the counters route unchanged.

### 5.5 `_hpe_render` addition

The layout reads `hpe_nav_items`; `_hpe_render` (spec 001) already provides it from `_hpe_service_tiles()`.
Task T027 makes `_hpe_render` pass the items through `_hpe_clean_tiles` and `_hpe_sort_items`, so the navigation
and the grid agree. Signature unchanged.

## 6. Extension points for later specs (guaranteed by 002)

| Need | How |
|---|---|
| Add a tile | override `hr.employee._hpe_service_tiles` and append a dict (spec 001 contract) |
| Add a card | override `hr.employee._hpe_dashboard_cards` |
| Add a settings block | inherit `hr_portal_eg.res_config_settings_view_form`, `//app[@name='hr_portal_eg']` position `inside` |
| Add a backend menu | child of `hr_portal_eg.menu_hpe_root` |
| Read the upload limit | `employee._hpe_max_upload_bytes()` |
| Read the wage switch | `employee.company_id.sudo().hpe_show_wage` (spec 003, with `# sudo:`) |
| Test as an employee | `HpeTestCommon`, `HpeHttpCommon` (spec 001), plus `HpeAccessMixin` of this spec for extra employees |
