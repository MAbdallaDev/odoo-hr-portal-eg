# Open questions and decisions

A **gap** is something the documents could not decide alone: a missing fact, a choice, or something that
could not be checked in the Odoo 19 source. Instead of a silent guess, each one is written down with its
options and the **default** that the code follows. When it is decided, the entry stays with the decision
and the date, because the specs point to it.

| File | Numbers | Content |
|---|---|---|
| [general.md](general.md) | `G-GEN-nnn` | The whole project |
| [L1.md](L1.md) | `G-L1-001` to `G-L1-099` | Release 1.0 |
| [L1-part2.md](L1-part2.md) | from `G-L1-101` | Release 1.0, continued |

`L1`, `L2` and `L3` in the numbers mean the releases 1.0, 2.0 and 3.0. The specs of releases 2.0 and 3.0 name
some `G-L2` and `G-L3` numbers: their files are made when that work starts. A missing number was withdrawn.

## Format

```markdown
## G-L1-012: <short title>
- Spec: 004
- Context: what is unknown and why it matters
- Options: A ..., B ...
- Default chosen in the docs: what the code does until it is decided
- Blocking: yes/no (does it stop the implementation?)
- Resolve when: the event or person that settles it
```

When it is decided, add `- Status: resolved (YYYY-MM-DD)` and `- Decision: ...`, update the specs that name it,
and its row below.

## Rules

1. Before starting a spec, read its gaps. Do not start a task that depends on an open one marked
   `Blocking: yes`; ask the maintainer.
2. Found something undecided while implementing? Add a gap and its row below, and continue with the safest default.
3. A number is never used twice.

## Index

"Default in use": nobody needed another answer yet.

### General ([general.md](general.md))

| Id | Question | Spec | State |
|---|---|---|---|
| G-GEN-002 | An Enterprise environment for the later ideas | roadmap, the later ideas | default in use |
| G-GEN-004 | Other custom modules in a real database | dev-environment | default in use |
| G-GEN-005 | Company selector for users with employees in several companies | 002, 006 | default in use |
| G-GEN-006 | Testing geolocation on a real phone (HTTPS tunnel tool) | 004 | default in use |
| G-GEN-008 | Whether to show the wage at all | 003 | default in use |
| G-GEN-009 | Data retention period for location data | 004 | default in use |
| G-GEN-010 | The later ideas are not specified | roadmap | default in use |
| G-GEN-011 | Odoo source commit of the documents | all | decided 2026-12-09 |
| G-GEN-012 | Node.js and `rtlcss` | 001, 006 | decided 2026-12-16 |
| G-GEN-013 | `hr_homeworking` per-weekday locations | 004 | default in use |
| G-GEN-014 | Dashboard cards of release 1.0 (no documents counter) | 006 | default in use |
| G-GEN-015 | Contact data on the My Department page | 003 | default in use |
| G-GEN-016 | Forgotten check-out safeguard beyond native auto check-out | 004; roadmap | default in use |
| G-GEN-017 | Local mail catcher | 001 | default in use |
| G-GEN-018 | Place of the attendance card when release 2.0 adds a fourth card | 010 | decided 2026-12-27 |

### Release 1.0 ([L1.md](L1.md))

| Id | Question | Spec | State |
|---|---|---|---|
| G-L1-001 | Virtual environment folder name | 001 | decided 2026-12-16 |
| G-L1-002 | Where the brief §12 extension points are defined (001 versus 002) | 001, 002 | default in use |
| G-L1-003 | `make run` without auto-reload | 001 | default in use |
| G-L1-004 | CI action versions and image digests | 001 | decided 2026-12-18 |
| G-L1-005 | Translation of lazy validation messages | 001 | decided 2026-12-25 |
| G-L1-006 | Demo users are created with `Command.set` groups, not through the grant action | 001, 002 | default in use |
| G-L1-007 | `LICENSE` and `README.md` content | 001 | decided 2026-12-25 |
| G-L1-008 | Portal employees can write HR fields of their own employee through `res.users.write` | 001 (finding), resolved by spec 002 | decided 2026-12-12 |
| G-L1-009 | Helpers used by specs 003 to 006 are defined in 001, not 002 | 001, 005 | decided 2026-12-12 |
| G-L1-020 | Repository paths and demo file names differ between specs | 002 (also 001, 004, 005, 006) | decided 2026-12-24 |
| G-L1-021 | Settings can be saved only by Odoo administrators | 002 | default in use |
| G-L1-022 | Revoking access does not end an open session | 002 | default in use |
| G-L1-023 | Native "My account" page lets employees edit their work contact | 002 (decided in 003) | decided 2026-12-12 |
| G-L1-024 | Protection of HR fields applies to portal users only | 002 | default in use |
| G-L1-025 | An existing unlinked user with the same login blocks the grant | 002 | default in use |
| G-L1-026 | Invitation email depends on mail configuration | 002 | default in use |
| G-L1-027 | Archiving revokes access; un-archiving does not restore it | 002 | default in use |
| G-L1-028 | The user's main company must be the employee's company | 002 | default in use |
| G-L1-029 | Employees sharing a commercial partner could see each other's user records | 002 | default in use |
| G-L1-030 | `/my/deactivate_account` is blocked for linked employees | 003 | default in use |
| G-L1-031 | Profile is read-only in release 1.0 | 003 | default in use |
| G-L1-032 | Private data is not shown on the profile | 003 | default in use |
| G-L1-033 | Contract documents and attachments are excluded | 003 | default in use |
| G-L1-034 | Only the current version is shown | 003 | default in use |
| G-L1-035 | Wage display details | 003 | default in use |
| G-L1-036 | Native `res.users` self-read returns own confidential employee fields | 003 | decided 2026-12-22 |
| G-L1-037 | Cross-spec inconsistencies found while writing 003 | 003 (001, 002) | decided 2026-12-12 |
| G-L1-038 | Schedule display and department list limit | 003 | default in use |
| G-L1-039 | Native "Edit information" and address links stay visible | 003 | decided 2026-12-27 |
| G-L1-040 | The native systray and kiosk record attendance without the geofence | 004 | default in use |
| G-L1-041 | GPS positions can be faked | 004 | default in use |
| G-L1-042 | Phone clock drift and the freshness window | 004 | default in use |
| G-L1-043 | Refused attempts are not stored | 004 | default in use |
| G-L1-044 | Check-out uses the same geofence as check-in | 004 | decided 2026-12-30 |
| G-L1-045 | HTTPS requirement for browser geolocation | 004 | default in use |
| G-L1-046 | Concurrency cannot be proven in one test transaction | 004 | default in use |
| G-L1-047 | Nearest-location rule versus any-geofence rule | 004 | default in use |
| G-L1-048 | Accepted punch stores position only for accepted events and hides it from the employee | 004 | default in use |
| G-L1-049 | Native "Device & Location Tracking" setting ignored | 004 | default in use |
| G-L1-060 | Support document not enforced natively | 005 | decided 2026-12-24 |
| G-L1-061 | Leave types offered when native selectability depends on context | 005 | decided 2026-12-24 |
| G-L1-062 | Balance pre-check versus native checks; hour-type balance unit | 005 | decided 2026-12-24 |
| G-L1-063 | Withdraw deletes a pending request, cancel keeps `validate1` | 005 | decided 2026-12-31 |
| G-L1-064 | Requests in the past | 005 | decided 2026-12-27 |
| G-L1-065 | Timezone of the "not in the past" check | 005 | decided 2026-12-24 |
| G-L1-066 | Documents after submission and download | 005 | decided 2026-12-27 |
| G-L1-067 | Allocation requests | 005 | default in use |
| G-L1-068 | Notification emails link to backend records | 005 | default in use |
| G-L1-069 | Internal users with both native and portal time off | 005 | default in use |
| G-L1-080 | Card failure isolation | 006 | decided 2026-12-25 |
| G-L1-081 | Which balance value the leave card shows | 006 | decided 2026-12-27 |
| G-L1-082 | Annual leave type counted in hours | 006 | default in use |
| G-L1-083 | Attendance card subtitle | 006 | decided 2026-12-24 |
| G-L1-084 | Pending requests card ownership after 007 | 006 | default in use |
| G-L1-085 | Arabic review and `i18n export` file names | 006 | decided 2027-01-01 |
| G-L1-086 | Screenshot and GIF tooling | 006 | decided 2027-01-01 |
| G-L1-087 | Version of the first release and upgrade safety | 006 | default in use |
| G-L1-089 | Performance budget of the dashboard | 006 | decided 2026-12-24 |
| G-L1-090 | `hr_homeworking` adds seven self-writable weekday location fields | 002 | decided 2026-12-19 |

### Release 1.0, part 2 ([L1-part2.md](L1-part2.md))

| Id | Question | Spec | State |
|---|---|---|---|
| G-L1-101 | Which spec owns the dashboard card code of the leave addon | 005, 006 | decided 2026-12-25 |
| G-L1-102 | HR officers cannot edit "Available on Employee Portal" | 005 | default in use |
| G-L1-103 | Types that allow requests on top of existing time off | 005 | default in use |
| G-L1-104 | Types that need no validation are approved at submission | 005, 006 | default in use |
| G-L1-105 | Company context inside the sudo methods | 005 | default in use |
| G-L1-106 | The duration preview is a POST route with CSRF, not a JSON-RPC route | 005 | default in use |
| G-L1-107 | Demo approvers change a native demo record | 005, 006 | decided 2026-12-24 |
| G-L1-108 | Demo dates age | 005, 006 | default in use |
| G-L1-109 | Password of the administrator in the demo database | 006 | decided 2026-12-25 |
| G-L1-110 | Arabic plural forms of "days" and "hours" on cards and balances | 005, 006 | decided 2026-12-26 |
| G-L1-111 | `_hpe_today` as written in the contract fails for portal users | 001 | decided 2026-12-16 |
| G-L1-112 | Validation helper signatures in the 001 contract differ from the brief | 001 | decided 2026-12-16 |
| G-L1-113 | Hour types that are not authorizations are not offered | 005 | decided 2026-12-17 |
| G-L1-114 | The second allowed time counts for check-in only | 003, 005, 018 | default in use |
| G-L1-115 | Native error text could pass through `_hpe_error_message` | 001 (finding); 002 to 005 and later specs use it | default in use |
| G-L1-116 | The PIN marker `MARK-PIN-29` is refused by Odoo's PIN constraint | 003 | default in use |
| G-L1-117 | `BaseModel.__getitem__` does not see dot-access field reads | 003 | decided 2026-12-22 |
| G-L1-118 | A new address could fill an empty Tax ID on the work contact | 003 | decided 2026-12-22 |
| G-L1-119 | Spec 004 `tasks.md` is not in the format of implementation-guide §2.1 | 004 | decided 2026-12-24 |
| G-L1-120 | Security model disagrees with spec 004 on stored accuracy and on clearing the browser | 004 | default in use |
| G-L1-121 | `format_duration` writes "08:06", spec 004 writes "8:06" and "0:00" | 004 | default in use |
| G-L1-122 | `make coverage ADDON=<addon>` fails on the total of all three addons | 004 (also any later spec of a non-core addon) | decided 2026-12-24 |
| G-L1-123 | Which files of a request the employee sees on the detail page | 005 | default in use |
| G-L1-124 | Longest period of one time off request | 005 | default in use |
| G-L1-125 | A portal employee cannot be the manager of another employee | 005 | default in use |
| G-L1-126 | The country of a shared time off type can hide it without a message | 005 | default in use |
| G-L1-127 | The release script pushes for every value of `DRY_RUN` except `1` | 006 (script of spec 001) | decided 2026-12-25 |
| G-L1-128 | The link rule of cards and tiles accepts encoded and final `..` | 006 (rule of spec 002) | decided 2026-12-26 |
| G-L1-129 | A dashboard hook that does not return a list breaks the page | 006 | decided 2026-12-26 |
| G-L1-130 | The attendance card says "Tap to check in" without a work location | 006 (card of spec 004) | decided 2026-12-26 |
| G-L1-131 | With the `website` addon the header shows the logo of the website | 018 | default in use |
| G-L1-132 | A job title typed in an Arabic session becomes a custom title | 018 | default in use |
| G-L1-133 | Some data stays as typed on Arabic pages | 018 | default in use |
| G-L1-134 | Without the attendance addon only HR managers edit work locations | 018 | default in use |
| G-L1-135 | An archived employee whose login is still active gets no message | 018 | default in use |
| G-L1-136 | Internal users keep Odoo's account menu on portal pages | 018 | default in use |
| G-L1-137 | The photo of the user is only on the pages of the portal suite | 018 | default in use |
| G-L1-138 | With the `website` addon a logged-in employee cannot open the home page at `/` | 018 | default in use |
| G-L1-139 | The core addon does not extend `hr.version` | 018 | default in use |
| G-L1-140 | Annual and casual leave have no shared balance | 018 | default in use |
| G-L1-141 | Time off types that appear later are on the portal at once | 018 (switch of spec 005) | default in use |
| G-L1-142 | Nothing limits how often an employee asks for the contract PDF | 018 | default in use |
| G-L1-143 | An SVG or WebP logo is not in the contract PDF | 018 | default in use |
| G-L1-144 | Odoo may approve extra hours by itself | 018 | default in use |
| G-L1-145 | A forgotten check-out counts no hours until HR corrects it | 018 | default in use |
| G-L1-146 | The monthly quota of authorizations refills only approved time | 018 (005) | default in use |
| G-L1-147 | The employee and the schedule must have the same timezone | 018 | default in use |
| G-L1-148 | A day off of one date cuts a shift over midnight | 018 | default in use |
| G-L1-149 | A later record of HR blocks the check-out of the same day | 018 | default in use |
| G-L1-150 | When hours cannot show that a check-out was forgotten | 018 | default in use |
| G-L1-151 | Where HR sees that a request covers worked time | 019 (005) | default in use |
| G-L1-152 | The monthly quota was wrong after a change of the hours per day | 018 (005) | resolved 2027-01-01 |
