# Contracts: methods of spec 018

All model methods are private (`_hpe_*`), so RPC cannot call them. They return plain values, never recordsets. A method without `sudo()` that
reads a protected field is called on a record that its caller already holds under `sudo()`.

## 1. Pure helpers: `hr_portal_eg/tools/profile.py`

```python
def local_name(lang: str | None, name: str | None, name_ar: str | None) -> str: ...   # rule R1
def job_title_text(job_name: str | None, job_title: str | None, is_custom: bool) -> str: ...   # rule R2
def company_initials(name: str | None) -> str: ...   # rule R3
```

None of them reads Odoo. `None`, `False` and `""` give `""`, never the text "False".

| Call | Result |
|---|---|
| `local_name("ar_001", "Mona Adel", " منى عادل ")` | `"منى عادل"` |
| `local_name("ar_001", "Mona Adel", "   ")` | `"Mona Adel"` |
| `local_name("en_US", "Mona Adel", "منى عادل")`, `local_name(None, ...)` | `"Mona Adel"` |
| `job_title_text("Sales Representative", "Sales Representative", False)` | the first value |
| `job_title_text("Sales Representative", "Key Account Lead", True)` | `"Key Account Lead"` |
| `job_title_text("Sales Representative", "", True)` | `"Sales Representative"` |
| `job_title_text("", "Consultant", False)` | `"Consultant"` |
| `company_initials("Nile Heights Developments")` | `"NH"` |
| `company_initials("(acme) - 7 sons")` | `"A7"` |
| `company_initials("شركة النيل")` | `"شا"` |

## 2. `hr.employee` in `hr_portal_eg/models/hr_employee.py`

### 2.1 `_hpe_user_is_employee()` (`@api.model`, sudo)

Returns `True` when an **active** employee of any company is linked to `self.env.user`. No argument. The public user gets `False` without a
query. Callers: `HpeHome._hpe_landing`, `_hpe_account_header_values`, and `HrPortalAccountGuard._hpe_user_has_employee`, which becomes
`return request.env["hr.employee"]._hpe_user_is_employee()` and loses its own `sudo()`.

### 2.2 `_hpe_account_header_values()` (`@api.model`, sudo)

Returns the four keys of `data-model.md` §3.1. Order of work: public user → empty values; `_hpe_get_portal_employee()`; only when it is empty, a
search under `sudo()` for the active employee of the session's user in the session's company, for the name only. The company is
`self.env.company`, read without `sudo()`.

It never raises for a missing link, an archived employee or a user without a group. It takes no argument: the page cannot ask for the header
of another person.

### 2.3 `_hpe_local_name()`

`hr.employee` and `hr.work.location` (new file `hr_portal_eg/models/hr_work_location.py`):

```python
def _hpe_local_name(self):
    """Return the name in the language of the page; an empty record gives ""."""
```

At most one record. No `sudo()`: the caller holds the record. The language is `self.env.lang`.

## 3. `hr.employee._hpe_job_title_text()` in `hr_portal_eg/models/hr_employee.py`

Applies `job_title_text` to `job_id.name`, `job_title`, `is_custom_job_title` of `current_version_id`. At most one record; an empty one, or an
employee without a version, gives `""`. No `sudo()`: the caller holds the record. It is not a method of `hr.version`, because the catalog would
then hold the name of that model, which changes when Odoo's Time Off is installed (gap G-L1-139).

`_hpe_portal_header_values` uses `current_version_id`, as the three methods of `hr_employee_profile.py` do.

## 4. `HpeHome` in `hr_portal_eg/controllers/web.py`

```python
def _hpe_landing(self, uid):
    """Return the first page of a portal employee, or None: Odoo decides."""
    if is_user_internal(uid):
        return None
    # The request has no user yet while the second factor is open.
    env = request.env(user=uid)
    # Then its company is the one of the website, which may not be the user's.
    companies = env.context.get("allowed_company_ids") or []
    if not set(companies) <= set(env.user._get_company_ids()):
        own = env.user.company_id.ids
        env = env(context={**env.context, "allowed_company_ids": own})
    employees = env["hr.employee"]
    if employees._hpe_get_portal_employee():
        return "/my/ess"
    if employees._hpe_user_is_employee():
        return "/my?hpe_notice=no_access"
    return None

def _login_redirect(self, uid, redirect=None):
    if not redirect:
        redirect = self._hpe_landing(uid)
    return super()._login_redirect(uid, redirect=redirect)

def _hpe_session_landing(self):
    """The landing page of the open session, or None."""
    uid = request.session.uid
    if uid and security.check_session(request.session, request.env, request):
        return self._hpe_landing(uid)
    return None
```

`index` and `web_client` call `_hpe_session_landing()` and answer `request.redirect(landing)`, else `super()`. No `sudo()` in this file.

## 5. `HrPortal` in `hr_portal_eg/controllers/portal.py`

| Method | Change |
|---|---|
| `_hpe_is_own_url(url)` | adds: `_LOCAL_PATH_RE.fullmatch(url)`, no space at an end (browsers remove it, T028), no `%2e` in any case, no part `..` in the path before `?` and `#` |
| `_hpe_safe_hook(employee, name)` | a result that is not a `list`: one `_logger.error` (hook, type name, employee id), then `[]` |

The log line holds no name of a person and no content of the result.

## 6. `hr.employee` in `hr_portal_eg_attendance/models/hr_employee.py`

Every name of a location that is **shown** comes from `_hpe_local_name()`; the text that is **stored** (`geo_information["location"]`) stays
`matched.name`. `_hpe_attendance_status_card`: not checked in and `_hpe_allowed_work_locations()` empty → `subtitle` is `""`. Checked in: the
allowed locations are not read.

## 7. Templates (`hr_portal_eg/views/portal_templates.xml`)

| Id | Inherits | Priority | Content |
|---|---|---|---|
| `portal_hpe_header_brand` | `portal.frontend_layout` | **5** (research D5) | sets `hpe_header`; logo or initials, and the name |
| `portal_hpe_user_menu` | `portal.user_dropdown` | 40 | own name in `<bdi>` when `name` is set, own menu; the native menu only without `has_menu`, with two more entries for users who are not internal |
| `portal_hpe_my_home_cards` | `portal.portal_my_home` | 40 | the two cards only for `base.group_user` |
| `portal_hpe_header_avatar` (spec 002) | `portal.frontend_layout` | as before | the photo of the user on our pages, as before; on every other page Odoo's user icon (`_icon`): phones hide the name, and the photo costs 5 queries (G-L1-137) |

`portal.user_dropdown` can be called without our variable: always write `hpe_header and hpe_header['has_menu']`. The content of `/my` is drawn
before the layout, so `hpe_header` does not exist there: `portal_hpe_my_home_cards` asks for the group.

## 8. Backend views

| View | Change |
|---|---|
| `hr_portal_eg/views/hr_employee_views.xml` | `hpe_name_ar` under the name in `hr.view_employee_form`, `groups="hr.group_hr_user"`, `dir="rtl"` not set (the browser decides) |
| `hr_portal_eg/views/hr_work_location_views.xml` (new) | `hpe_name_ar` after `name` in `hr.hr_work_location_form_view` |

## 9. New texts

"Arabic Name" (two fields), the help text "Shown on Arabic portal pages. Empty: the normal name is shown.", "My Profile", "Password",
"Log out". Arabic: الاسم بالعربية، ملفي الشخصي، كلمة المرور، تسجيل الخروج. If the glossary has another word for one of them, the glossary wins.

Second round. Core: "Addresses" العناوين, "Connection & Security" الاتصال والأمن. Time off:

| English | Arabic |
|---|---|
| Half a day / 1 day / 2 days / `%(few)s days` / `%(many)s days` / `%(amount)s days` | نصف يوم / يوم واحد / يومان / `%(few)s أيام` / `%(many)s يومًا` / `%(amount)s يوم` |
| Half an hour / 1 hour / 2 hours / `%(few)s hours` / `%(many)s hours` / `%(amount)s hours` | نصف ساعة / ساعة واحدة / ساعتان / `%(few)s ساعات` / `%(many)s ساعة` / `%(amount)s ساعة` |
| You already have an authorization on %(date)s from %(start)s to %(end)s (%(status)s). | لديك بالفعل إذن يوم %(date)s من %(start)s إلى %(end)s (%(status)s). |
| You already have time off on %(date)s: %(type)s (%(status)s). | لديك بالفعل إجازة يوم %(date)s: %(type)s (%(status)s). |
| You already have time off from %(start)s to %(end)s: %(type)s (%(status)s). | لديك بالفعل إجازة من %(start)s إلى %(end)s: %(type)s (%(status)s). |
| There are more requests in this period. | توجد طلبات أخرى في هذه الفترة. |

## 10. Second round (2026-12-26)

```python
# hr_portal_eg/tools/profile.py
def day_position(dayofweek: str, week_start: str) -> int: ...   # rule R6, 0 is the first row

# hr_portal_eg_leave/tools/duration.py
def amount_form(amount: float) -> str: ...   # rule R7: "half", "one", "two", "few", "many", "other"
```

`hr.employee` in `hr_portal_eg_leave/models/hr_employee.py`, none with a new `sudo()`:

| Method | Contract |
|---|---|
| `_hpe_amount_text(amount, request_unit)` | text of an amount by its form; hours that are not whole as `1:30` |
| `_hpe_leave_duration_text(leave)` | `_hpe_amount_text` of `number_of_hours` for an hour type, else of `number_of_days`; list, detail and preview |
| `_hpe_leave_conflicts(new_leave)` | own leaves that Odoo's check counts, by first day; empty when Odoo has no warning. The caller holds `new_leave` under `sudo()` |
| `_hpe_leave_conflict_text(leave)` | one sentence about one own leave (section 9) |
| `_hpe_leave_check_overlap(new_leave)` | raises `HpeUserError` with that sentence, and a second one when there are more |

## 11. Third round (2026-12-26, C-16)

`hr.employee` in `hr_portal_eg/models/hr_employee_profile.py`; `self` is the employee of the session, not under `sudo()`:

| Method | Contract |
|---|---|
| `_hpe_contract_sheet_values()` (sudo) | `{"contract": _hpe_contract_values(), "company": str, "company_id": int, "initials": str, "has_logo": bool, "employee": shown name, "issue_date": text}`; the page and the PDF both call it |
| `_hpe_contract_logo()` (sudo) | the logo of the own company as a `data:` address for the PDF; `""` without an own logo or in a format the engine cannot draw |
| `_hpe_contract_document()` | the complete HTML of the PDF. `AccessError` when `self` is not `_hpe_get_portal_employee()`; `""` without a contract version |
| `_hpe_contract_pdf()` (sudo for the paper format) | the PDF as `bytes`, `b""` without a contract version; `HpeUserError` when the engine fails; the log names the kind of error only |

Templates in `views/portal_profile_templates.xml`: `portal_hpe_contract` (page and button), `portal_hpe_contract_sheet` (the sheet; `sheet`, `logo_src`),
`report_hpe_contract` (HTML of the PDF, D19). `HrPortalProfile._hpe_notice_messages` and `_hpe_notice_tones` add `contract_pdf_failed` (danger).

| English | Arabic |
|---|---|
| Download PDF | تحميل PDF |
| Employment contract details | بيانات عقد العمل |
| Date of issue | تاريخ الإصدار |
| 1. Parties / 2. Job / 3. Contract period / 4. Working hours / 5. Wage | أولًا: طرفا العقد / ثانيًا: الوظيفة / ثالثًا: مدة العقد / رابعًا: مواعيد العمل / خامسًا: الأجر |
| Employer / Employee | جهة العمل / الموظف |
| Day / Hours | اليوم / المواعيد |
| For information only. Taken from HR data; it does not replace the signed contract. | هذا المستند للاطلاع فقط، مأخوذ من بيانات الموارد البشرية، ولا يغني عن نسخة العقد الموقّعة. |
| The PDF could not be created. Please try again later or contact HR. | تعذّر إنشاء ملف PDF. يُرجى المحاولة لاحقًا أو التواصل مع الموارد البشرية. |

## 12. Fourth round (2026-12-26, C-24 to C-28)

### 12.1 Pure functions: `hr_portal_eg_attendance/tools/shifts.py`

All times are naive UTC. A period is `(start, stop)`.

| Function | Contract |
|---|---|
| `group_shifts(periods)` | `periods` are `(day, start, stop)` in order of time; returns `{day: [(start, stop)]}`: a piece that touches (up to 60 seconds) the last piece of the day before goes to that day while both together are shorter than 24 hours (D22). Pieces of one shift that touch are joined |
| `cut(periods, absences)` | the periods without the absences; leftovers under 60 seconds are dropped |
| `extend_absences(absences, main, second)` | absences for the second schedule: one that covers the start (end) of `main` also covers the start (end) of `second` (D23) |
| `work_end(day, shifts, early)` | the end of the work that begins with the shift of `day`, followed over shifts that touch; `None` without a shift (D24) |
| `overlaps(shift, start, stop)` | an attendance begins or goes on inside a window of the shift, so it uses it up (FR-037) |
| `next_minute(moment)` | the moment, or the next full minute |
| `work_days(check_ins, shifts)` | the list of the working days, one for each of `check_ins`, which are `(check_in, date)` in order of time (D22) |
| `holds(shift, moment)`, `merge_periods(periods)` | small helpers: a window holds the moment, both ends included; periods that touch or overlap are joined |

### 12.2 `hr.employee` in `hr_portal_eg_attendance/models/hr_employee_shifts.py` (new file)

| Method | Contract |
|---|---|
| `_hpe_attendance_shifts()` (sudo) | `(shifts, reasons)`: shifts of the days around today, `[{"day": date, "windows": [(opens, closes)]}]`, and for a day without one `{date: "public_holiday" \| "time_off" \| "day_off"}` |
| `_hpe_attendance_status()` (sudo) | `{"state": "checked_in" \| "checked_out", "open": current open attendance or empty, "left_open": open attendance of an earlier day or empty, "refusal": False or (code, params), "missed": [date], "last": last closed attendance or empty}`. `refusal` is the reason why a check-in is not possible now; it does not look at the work locations. Reads only |
| `_hpe_attendance_end_left_open(attendance)` (sudo) | the two writes and the note of D24; called only by step 8 of the check, inside its savepoint |

`resource.calendar._hpe_valid_second_calendar()` in `hr_portal_eg/models/resource_calendar.py`: the second schedule when it is active, fixed and not of two weeks, else empty.
`_hpe_schedule_rows` uses it too.

### 12.3 Changes of `_hpe_attendance_check` (spec 004, contracts/methods.md §3.2)

- Step 5: after the lock, `status = _hpe_attendance_status()`. Check-in: `already_checked_in` when `state` is `checked_in`, else `refusal`. Check-out: with `left_open`
  `missed_check_out`, else `not_checked_in` when nothing is open. The `state` of the answer is that of `status`.
- Step 8, check-in: `_hpe_attendance_end_left_open` first, then Odoo's own method, in one savepoint.

| Code | English | Arabic |
|---|---|---|
| `already_today` | You already checked in and out today. If this is a mistake, please contact HR. | لقد سجّلت الحضور والانصراف اليوم بالفعل. إذا كان هناك خطأ، يُرجى التواصل مع الموارد البشرية. |
| `too_early` | Check-in opens at %(time)s. | يبدأ تسجيل الحضور الساعة %(time)s. |
| `too_late` | Check-in closed at %(time)s. Please contact HR. | ينتهي وقت تسجيل الحضور الساعة %(time)s. يُرجى التواصل مع الموارد البشرية. |
| `day_off` | Today is not a working day for you. If you are working today, please contact HR. | اليوم ليس يوم عمل لك. إذا كنت تعمل اليوم، يُرجى التواصل مع الموارد البشرية. |
| `public_holiday` | Today is a public holiday. If you are working today, please contact HR. | اليوم عطلة رسمية. إذا كنت تعمل اليوم، يُرجى التواصل مع الموارد البشرية. |
| `time_off` | You have approved time off today. If you are working today, please contact HR. | لديك إجازة معتمدة اليوم. إذا كنت تعمل اليوم، يُرجى التواصل مع الموارد البشرية. |
| `missed_check_out` | You did not check out on %(date)s. Please contact HR. | لم تسجّل الانصراف يوم %(date)s. يُرجى التواصل مع الموارد البشرية. |

### 12.4 Changes of `_hpe_attendance_page_values(month=None)`

The weeks, `month` and `is_previous` were replaced by decision 23 of spec 019, and `month_label`, `month_total` and `today_total` are gone (its decision 44); see spec 004, contracts/methods.md §3.3.

- New keys: `can_check_in` (locations and no refusal), `refusal` (text or `False`), `missed` (list of texts), `confirm_check_out` (`False` with several a day), `is_previous`,
  `month_label` ("December 2026" in the language), `month_total`, `has_history` (there is a week with a day to show; without one, as on a first day that is a day off,
  the page says "No attendance yet"; spec 019, decision 23). Gone: `week_total`. A row gets `missed`; its check-out and hours are then `False`.
- `weeks`: the weeks of the month that have started, newest first, cut at the month; labels "This week" (هذا الأسبوع) or "Week %(number)s"
  (الأسبوع %(number)s). Today's rows always come from today, also with the previous month.
- `month` is compared with `"previous"`; every other value, of any type, is the current month. The page takes the reason before the location, as the server does: `refusal`, then "No work location", then the button.
- Rows of a forgotten day say "Missing check-out" and "-" for the hours, also before the portal has ended the attendance.

### 12.5 The card in every state

`tone` is `success` when checked in, `warning` with a forgotten day (allowed by `HPE_CARD_TONES`), else `neutral`.

| State | Value | Second line |
|---|---|---|
| Checked in | Checked in since %(time)s | location |
| Check-in possible | Not checked in | Tap to check in |
| Too early | Not checked in | Check-in opens at %(time)s. |
| Too late | Not checked in | Check-in is closed for today (انتهى وقت تسجيل الحضور اليوم) |
| Checked in and out today | Checked out at %(time)s (تم تسجيل الانصراف الساعة %(time)s) | - |
| Day off / public holiday / time off | Day off (يوم راحة) / Public holiday (عطلة رسمية) / Time off (إجازة) | - |
| No allowed work location, and a check-in would be possible | Not checked in | - |
| A forgotten day, not checked in | as above | You did not check out on %(date)s. Please contact HR. |

### 12.6 Backend

- Search view `hr_attendance.hr_attendance_view_filter`: filter `hpe_missed_check_out`, "Missing check-out" (انصراف غير مسجّل): `out_mode = technical` and `in_mode != technical`, or no
  check-out and `date` before today.
- Form: a warning at the top for the same mark: "The employee did not check out. This day counts no hours. Please enter the real check-out time."
- Note on the attendance, in the language of the company, written by the system user: "The employee did not check out and checked in again on %(date)s. This attendance counts no hours until HR
  enters the real check-out time."
- Settings, block "Attendance": the two fields of data-model §6. The help of "Second Schedule" says that check-in uses it, too.

## 13. Fifth round (2026-12-26, C-29 to C-33)

- `HrPortal.home` gives `hpe_header` (`_hpe_account_header_values()`) to the page: the content is drawn before the layout, which sets it again. Template `portal_hpe_side_content` on
  `portal.side_content`, priority 40: the name of the header, else the one of the user; the link "Edit information" only for `base.group_user`.
- Leave addon: `_hpe_authorization_left(leave_type, day)`, `_hpe_leave_is_authorization(leave_id)`, `_hpe_authorization_check_left(new_leave)`, and the texts: `specs/005-time-off/contracts/methods.md` 1.9c,
  1.9d, 1.10 and `routes.md` §3. `_hpe_authorization_form_values` has two more keys, `has_quota` and `left_text`; `_hpe_leave_detail_values` one, `left_text` (`""` for time off, a past
  month and a type without an allocation).
- `HrPortalLeave._hpe_notice_code(done, authorization)` chooses `authorization_*` or `time_off_*`. `hpe_time_off_detail` adds `left_text` to the notices of an authorization.
- The preview answers `"balance": ""` for a past month; the script then empties the field, and the style sheet hides an empty one.
- Arabic: "تم إرسال / سحب / إلغاء طلب الإذن."، "المتبقي لك هذا الشهر: ..."، "المتبقي لك في ...: ..."، "المتبقي لك: ..."، "مدة هذا الإذن أطول من المتبقي لك. ... يمكنك طلب إجازة بدلًا منه."
