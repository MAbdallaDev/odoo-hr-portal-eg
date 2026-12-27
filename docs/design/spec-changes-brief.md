# Brief for the main session: changes after the design review

Written 2026-12-17. The look is in [portal-level-1.html](portal-level-1.html), the rules in
[design-guide.md](design-guide.md) (section 8, rows 10 to 16). The maintainer approved the
design on 2026-12-17. The specs 002 to 006 and the demo
data follow this brief since the same day; this file stays as the record of the decisions.

## 1. What the specs must change

| Spec | Before | Change |
|---|---|---|
| 003 | Shows the schedule name and one schedule | Hide the name when day rows exist. A day may show a second allowed time after "or" |
| 003 | Photo above one `<dl>`; labels for name and job title | Photo beside name and job title; their labels only for screen readers (rows 10, 11) |
| 004 | One list of the last 30 days | Four calendar weeks in four tabs, this week first, each with its dates and total. The data starts 21 days before the first day of this week |
| 005 FR-006, D2 | No full or half day choice; a period for the first and last day | Choice for "Half Day" types: full day = `am` to `pm`; half day = one date, the same period twice. Morning and afternoon hours come from the employee's schedule |
| 005 | Balance inside the type's label | Read-only "Available balance" field, filled after the type is chosen |
| 005 | Document only for types that require it; ignored for other types | Always offered and checked; required only when the type requires it. Changes `test_attachment_not_created_when_type_has_no_document_flag` |
| 005 | Hour types are in the time off form; any length | Separate request "Authorization" (إذن), see below |
| 001 / 002 | No rule for Odoo's portal header | White header, company logo, user photo, as wide as the page |

### Authorization (إذن / استئذان)

- Own button "Request authorization" on the Time Off page, own form: date, start time, end time, reason.
- From 1 to 3 hours, in half-hour steps. The end times follow the start time; the server checks again.
- In Odoo it stays a native `hr.leave` with a type counted in hours, so approval, the list and the
  "pending" card keep working. The type is not offered in the time off form.
- Odoo has no minimum or maximum for hours: the limits are ours. Proposal: two company settings, 1 and 3.

### Two start times

- Example in the mockup: Sunday and Thursday 08:00 - 16:00 or 10:00 - 18:00; other days 08:00 - 16:00.
- Proposal: one new optional field on the working schedule, "Second schedule", a schedule that holds only the
  days with a second time. The portal shows both; the employee does not choose and nobody is marked late.

## 2. Decisions of the maintainer (2026-12-17)

1. **Leave on a 10:00 - 18:00 day.** An authorization uses the main schedule only (08:00 - 16:00). The form says to
   contact HR for another time. The second time is information only (G-L1-114).
2. **Monthly limit and balance.** No limit of our own: HR uses Odoo Time Off (the type requires an allocation, with
   an accrual plan, for example 4 hours each month). The demo type is free.
3. **Length.** Two company settings, 1 and 3 hours, and a third that names the authorization type, because Odoo's own
   "Unpaid" type is also counted in hours (G-L1-113).
4. **Company names.** "Nile Heights Developments" and "Nile Heights KSA", without "(Demo)"; XML ids
   `hpe_company_nile_heights` and `hpe_company_nile_heights_ksa`. People, jobs and offices stay.

## 3. Easy to forget

- HR must set a leave type to "Half Day" in Odoo, or the employee cannot choose a half day.
- An overtime rule "Outside of a specific schedule" would count 16:00 - 18:00 as overtime.
- All Arabic text in the mockup is a draft (spec 006).
- G-GEN-018 (place of a fourth dashboard card): resolved 2026-12-27, no card for assets, their number is on the tile.
