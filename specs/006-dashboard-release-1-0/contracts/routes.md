# Contracts: routes of spec 006

This spec adds **no new route**. It changes how one route of spec 002 behaves and fixes what the
other level 1 routes must answer for the dashboard links.

## `GET /my/ess` (defined in spec 002, `HrPortal.hpe_dashboard`)

| Item | Value |
|---|---|
| Decorator | `@route("/my/ess", type="http", auth="user", website=True, readonly=True)` (002) |
| Methods | GET only; changes nothing |
| CSRF | not applicable (no state change) |
| Parameters | `hpe_notice` (optional notice code, handled by `_hpe_render`); every other parameter ignored |
| Employee | `_hpe_employee_or_redirect()`; none -> redirect to `/my?hpe_notice=no_access` (HTTP 303) |
| Ownership | no id in the URL |

### What this spec changes (task T002)

`hpe_dashboard` obtains the lists through two private helpers of `HrPortal`:

- `_hpe_dashboard_items(employee)` returns `(cards, tiles)`:
  `cards = self._hpe_sort_items(employee._hpe_dashboard_cards())`, `tiles = self._hpe_sort_items(employee._hpe_service_tiles())`.
  Each call is wrapped separately: on any exception the controller logs
  `_logger.exception("Dashboard cards failed for employee %s", employee.id)` (the id only, no name)
  and uses `[]` for that list. Cards whose `tone` is not in `HPE_CARD_TONES` get `tone = "neutral"`.
  Cards whose `url` does not start with `/my/ess` are dropped (defensive, logged at warning level
  in tests only via `assertLogs`).
- The template receives `hpe_cards`, `hpe_tiles` (lists of plain dicts) and the existing values.

### Responses

| Case | Response |
|---|---|
| Employee with portal access, all contributors fine | 200, page with the card section (when `hpe_cards`) and the tile grid |
| No cards returned | 200, no card section in the HTML (no empty container) |
| No tiles returned | 200, shared empty state with the fixed text "No services are available for you yet. Please contact HR." |
| A cards contributor raises | 200, page without the card section; error only in the server log |
| A tiles contributor raises | 200, empty state as above; error only in the server log |
| Anonymous | 303 to `/web/login?redirect=/my/ess` |
| Portal user without `group_hpe_employee` (Sara) | 303 to `/my?hpe_notice=no_access` |
| Employee archived or access revoked | same as Sara |
| Ahmed (second company) | 200, only his own cards and tiles (the hooks work on his employee) |

Fixed user messages added by this spec (translated):

| Where | Text |
|---|---|
| Empty tiles state title | "Nothing to show yet" |
| Empty tiles state text | "No services are available for you yet. Please contact HR." |

## Links that cards and tiles point to (must answer 200 for a normal employee)

| URL | Owner spec |
|---|---|
| `/my/ess/contract`, `/my/ess/department`, `/my/ess/profile` | 003 |
| `/my/ess/attendance` | 004 |
| `/my/ess/time-off` | 005 |

The test `test_every_dashboard_link_returns_200` (T006) opens each `url` of every card and tile as
Mona with all level 1 addons installed and asserts status 200 (follows no redirect).

## Not exposed

- `_hpe_dashboard_cards` and `_hpe_service_tiles` are private model methods (leading underscore):
  `/web/dataset/call_kw` refuses them. Test `test_dashboard_hooks_not_callable_by_rpc` (T003).
- No JSON endpoint for cards; no `/my/counters` change (the `/my` card of spec 002 is untouched).
