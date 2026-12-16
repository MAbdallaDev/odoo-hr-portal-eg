# Quickstart: My Requests center

Manual validation with the demo personas of brief §13 (password `demo`, demo database only).

## Prerequisites

- Level 1 merged (specs 001-006) and this spec implemented.
- In WSL, from the repository root `~/odoo_projects/odoo-hr-portal-eg`:

```bash
make test ADDON=hr_portal_eg TEST_TAGS=/hr_portal_eg:TestHpeRequestsFilter,/hr_portal_eg:TestHpeRequestsDashboard,/hr_portal_eg:TestHpeRequestsPage
make test ADDON=hr_portal_eg_leave TEST_TAGS=/hr_portal_eg_leave:TestTimeOffRequestsSource,/hr_portal_eg_leave:TestTimeOffRequestsPage
make demo          # fresh hrp_demo with demo data and Arabic
make run DB=hrp_demo
```

Open `http://localhost:8020/web/login`.

## Data setup (as Hala, HR officer)

1. Log in as `hala`. In Time Off, create for Mona Adel three requests on future working days:
   one left "To Approve", one approved, one refused. Create one request for Youssef Hassan.
2. Note the dates you used.

## Scenario A: the list (User Story 1)

1. Log out, log in as `mona`, open `/my/ess`. The "My Requests" tile is visible with a badge
   showing the number of pending requests.
2. Open the tile. Expected: `/my/ess/requests` lists Mona's requests newest first, each with the
   source "Time off", the leave type name, the period and duration, the request date and a badge:
   Pending (yellow), Approved (green), Refused (red).
3. Click a row: the time-off request page `/my/ess/time-off/<id>` opens (if spec 005 is not
   yet merged, a 404 is expected).
4. Youssef's request is not listed.

## Scenario B: filters, search, sort, pagination (User Story 2)

1. Choose Status = Pending, Apply. Only pending rows remain; the URL contains `status=pending`.
2. Set From/To to a range that contains only one request date. Only that row remains.
3. Search "annual" (or part of a type name). Only matching rows remain, whatever the letter case.
4. Sort by Oldest first, then Name, then Status: the order changes accordingly.
5. Edit the URL to `/my/ess/requests?status=bogus&sortby=bogus&date_from=2026-13-45`: the page
   loads, shows all statuses, newest first, and the warning "The date filter was ignored because
   it is not valid."
6. Set From after To: same warning, both dates ignored.
7. Filters that match nothing: "No request matches your filters." with "Clear filters".
8. Pagination: as Hala, create more than 20 requests for Mona (or use the shell:
   `make shell DB=hrp_demo`), then check that page 2 keeps the filters in its links.

## Scenario C: dashboard card (User Story 3)

1. As `mona`, open `/my/ess`. The card "Pending requests" shows the pending count with a warning
   colour and links to `/my/ess/requests?status=pending`.
2. As Hala, approve the pending requests. As Mona reload: the card shows 0 with a neutral colour
   and the tile has no badge.

## Scenario D: mobile and Arabic

1. In Chrome DevTools, device toolbar, width 360 px: rows become cards, no horizontal scrollbar.
2. Switch Mona's language to Arabic (portal language selector or `/ar/my/ess/requests`): labels,
   badges and dates are in Arabic, the layout is right-to-left, filters stay usable.

## Negative security checks

| Check | Expected |
|---|---|
| Log out, open `/my/ess/requests` | Redirect to `/web/login?redirect=...` |
| Log in as `sara.customer`, open `/my/ess/requests` | Redirect to `/my` with the portal-shell message; no request shown |
| As `mona`, in the browser console: `await fetch('/web/dataset/call_kw', {method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({jsonrpc: '2.0', method: 'call', params: {model: 'hr.leave', method: 'search_read', args: [[]], kwargs: {fields: ['name']}}})}).then(r => r.json())` | The JSON contains an `error` (access error), no records |
| As `ahmed` (second company) | Only Ahmed's own requests (none by default); never Mona's |

## Automated checks to run before closing the spec

```bash
make test ADDON=hr_portal_eg
make test ADDON=hr_portal_eg_leave
make coverage ADDON=hr_portal_eg_leave
make lint
```
