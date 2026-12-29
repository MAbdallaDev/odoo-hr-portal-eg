# Gaps: open decisions

A **gap** is anything the documents could not decide alone: a missing fact, a choice that belongs
to the author, or something that could not be verified in the Odoo 19
source. Gaps are never left as silent guesswork (constitution, brief section 11). Every gap names
the **default chosen in the documents**, so implementation can continue unless the gap is marked
`Blocking: yes`.

## Files and ids

| File | Id scheme | Scope | Written by |
|---|---|---|---|
| `general.md` | `G-GEN-nnn` | Project-wide: ownership, hosting, upgrade, tooling, privacy, future levels | Foundation documents |
| `L1.md` | `G-L1-nnn` | Specs 001-006 and 018 | Level 1 spec writers and implementers |
| `L2.md` | `G-L2-nnn` | Specs 007-011 | Level 2 |
| `L3.md` | `G-L3-nnn` | Specs 012-017 | Level 3 |

Ids are three digits, assigned in order of creation inside the file and never reused. A resolved
gap stays in its file with `Status: resolved`, the decision and the date; it is not deleted, so
references from specs remain valid.

## Format

```markdown
## G-L1-012: <short title>
- Spec: 004
- Context: what is unknown and why it matters
- Options: A ..., B ...
- Default chosen in the docs: what the specs assume
- Blocking: yes/no (does it block implementation?)
- Resolve when: the event or person that settles it
```

When resolved, add `- Status: resolved (YYYY-MM-DD)` and `- Decision: ...`, then update the specs
that cite it.

## Rules

1. Before starting a spec, read its gaps. Do not start a task that depends on a gap marked
   `Blocking: yes` and still open; ask the author.
2. Found something undecided while implementing? Add a gap in the right file (see
   [AGENTS.md](../../AGENTS.md)), add its row below, mention the id in your report, continue with the
   default.
3. A spec cites gaps in its "Related gaps" section; a gap names the spec number.
4. Installing a tool or choosing between Windows and WSL is always a gap for the author, never a
   silent step (see `docs/dev-environment.md`).

## Index

| File | Content | Status |
|---|---|---|
| [general.md](general.md) | G-GEN-001 to G-GEN-019 | Written with the foundation documents |
| [L1.md](L1.md) | `G-L1-nnn`, specs 001-006 | Written by the level 1 agent |
| [L2.md](L2.md) | `G-L2-nnn`, specs 007-011 | Written by the level 2 agent |
| [L3.md](L3.md) | `G-L3-nnn`, specs 012-017 | Written by the level 3 agent |

### General gaps (`general.md`)

| Id | Title | Blocking |
|---|---|---|
| G-GEN-001 | Rights to publish | yes, for publication |
| G-GEN-002 | Odoo.sh access and a version 19 development branch | no |
| G-GEN-003 | Pilot timing | no |
| G-GEN-004 | Other custom modules in a pilot database | no |
| G-GEN-005 | Company selector for users with employees in several companies | no |
| G-GEN-006 | Testing geolocation on a real phone: HTTPS tunnel tool | no |
| G-GEN-007 | Apps Store publishing approval | yes, for publication |
| G-GEN-008 | Whether to show the wage at all | no |
| G-GEN-009 | Retention period for location data | no |
| G-GEN-010 | Levels 4 and 5 specification | no |
| G-GEN-011 | Odoo source commit cited in the brief | no |
| G-GEN-012 | Node.js and `rtlcss` in WSL | no |
| G-GEN-013 | `hr_homeworking` per-weekday locations | no |
| G-GEN-014 | Dashboard cards of level 1 (no documents counter) | no |
| G-GEN-015 | Contact data on the My Department page | no |
| G-GEN-016 | Forgotten check-out safeguard beyond native auto check-out | no |
| G-GEN-017 | Local mail catcher | no |
| G-GEN-018 | Place of the attendance card when level 2 adds a fourth card | no (resolved 2026-12-27) |
| G-GEN-019 | The Apps Store rule on portal users and HR content | yes, for the Apps Store |

### Level gaps

Add one row per gap here when the level files are written:

| Id | File | Title | Spec | Blocking |
|---|---|---|---|---|
| G-L1-005 | [L1.md](L1.md) | Translation of lazy validation messages | 001 | no (resolved 2026-12-25) |
| G-L1-020 | [L1.md](L1.md) | Repository paths and demo file names differ between specs | 002 (001, 004-006) | no (resolved 2026-12-24) |
| G-L1-023 | [L1.md](L1.md) | Native "My account" page lets employees edit their work contact | 002 (decided in 003) | no (resolved 2026-12-12) |
| G-L1-030 | [L1.md](L1.md) | `/my/deactivate_account` is blocked for linked employees | 003 | no |
| G-L1-031 | [L1.md](L1.md) | Profile is read-only in level 1 | 003 | no |
| G-L1-032 | [L1.md](L1.md) | Private data is not shown on the profile | 003 | no |
| G-L1-033 | [L1.md](L1.md) | Contract documents and attachments are excluded | 003 | no |
| G-L1-034 | [L1.md](L1.md) | Only the current version is shown | 003 | no |
| G-L1-035 | [L1.md](L1.md) | Wage display details | 003 | no |
| G-L1-036 | [L1.md](L1.md) | Native `res.users` self-read returns own confidential employee fields | 003 | no (resolved 2026-12-22) |
| G-L1-037 | [L1.md](L1.md) | Cross-spec inconsistencies found while writing 003 | 003 (001, 002) | no (resolved 2026-12-12) |
| G-L1-038 | [L1.md](L1.md) | Schedule display and department list limit | 003 | no |
| G-L1-039 | [L1.md](L1.md) | Native "Edit information" and address links stay visible | 003 | no |
| G-L1-080 | [L1.md](L1.md) | Card failure isolation | 006 | no (resolved 2026-12-25) |
| G-L1-081 | [L1.md](L1.md) | Which balance value the leave card shows | 006 | no |
| G-L1-082 | [L1.md](L1.md) | Annual leave type counted in hours | 006 | no |
| G-L1-083 | [L1.md](L1.md) | Attendance card subtitle | 006 | no (resolved 2026-12-24) |
| G-L1-084 | [L1.md](L1.md) | Pending requests card ownership after 007 | 006 | no |
| G-L1-085 | [L1.md](L1.md) | Arabic review and `i18n export` file names | 006 | no |
| G-L1-086 | [L1.md](L1.md) | Screenshot and GIF tooling | 006 | no |
| G-L1-087 | [L1.md](L1.md) | Version of the first release and upgrade safety | 006 | no |
| G-L1-088 | [L1.md](L1.md) | Apps Store approval and listing | 006 | yes, for publication |
| G-L1-089 | [L1.md](L1.md) | Performance budget of the dashboard | 006 | no (resolved 2026-12-24) |
| G-L1-090 | [L1.md](L1.md) | `hr_homeworking` adds seven self-writable weekday location fields | 002 | no (resolved 2026-12-19) |
| G-L1-101 | [L1-part2.md](L1-part2.md) | Which spec owns the dashboard card code of the leave addon | 005, 006 | no (resolved 2026-12-25) |
| G-L1-107 | [L1-part2.md](L1-part2.md) | Demo approvers change a native demo record | 005, 006 | no (resolved 2026-12-24) |
| G-L1-108 | [L1-part2.md](L1-part2.md) | Demo dates age | 005, 006 | no |
| G-L1-109 | [L1-part2.md](L1-part2.md) | Password of the administrator in the demo database | 006 | no (resolved 2026-12-25) |
| G-L1-110 | [L1-part2.md](L1-part2.md) | Arabic plural forms of "days" and "hours" on cards and balances | 005, 006 | no (resolved 2026-12-26) |
| G-L1-114 | [L1-part2.md](L1-part2.md) | The second allowed time counts for check-in only | 003, 005, 018 | no |
| G-L1-115 | [L1-part2.md](L1-part2.md) | Native error text could pass through `_hpe_error_message` | 001-005 | no |
| G-L1-116 | [L1-part2.md](L1-part2.md) | The PIN marker `MARK-PIN-29` is refused by Odoo's PIN constraint | 003 | no |
| G-L1-117 | [L1-part2.md](L1-part2.md) | `BaseModel.__getitem__` does not see dot-access field reads | 003 | no (resolved 2026-12-22) |
| G-L1-118 | [L1-part2.md](L1-part2.md) | A new address could fill an empty Tax ID on the work contact | 003 | no (resolved 2026-12-22) |
| G-L1-119 | [L1-part2.md](L1-part2.md) | Spec 004 `tasks.md` is not in the format of implementation-guide §2.1 | 004 | no (resolved 2026-12-24) |
| G-L1-120 | [L1-part2.md](L1-part2.md) | Security model disagrees with spec 004 on stored accuracy and on clearing the browser | 004 | no |
| G-L1-121 | [L1-part2.md](L1-part2.md) | `format_duration` writes "08:06", spec 004 writes "8:06" and "0:00" | 004 | no |
| G-L1-122 | [L1-part2.md](L1-part2.md) | `make coverage ADDON=<addon>` fails on the total of all three addons | 004 | no (resolved 2026-12-24) |
| G-L1-123 | [L1-part2.md](L1-part2.md) | Which files of a request the employee sees on the detail page | 005 | no |
| G-L1-124 | [L1-part2.md](L1-part2.md) | Longest period of one time off request | 005 | no |
| G-L1-125 | [L1-part2.md](L1-part2.md) | A portal employee cannot be the manager of another employee | 005 | no |
| G-L1-126 | [L1-part2.md](L1-part2.md) | The country of a shared time off type can hide it without a message | 005 | no |
| G-L1-127 | [L1-part2.md](L1-part2.md) | The release script pushes for every value of `DRY_RUN` except `1` | 006 | no (resolved 2026-12-25) |
| G-L1-128 | [L1-part2.md](L1-part2.md) | The link rule of cards and tiles accepts encoded and final `..` | 006 (002) | no (resolved 2026-12-26) |
| G-L1-129 | [L1-part2.md](L1-part2.md) | A dashboard hook that does not return a list breaks the page | 006 | no (resolved 2026-12-26) |
| G-L1-130 | [L1-part2.md](L1-part2.md) | The attendance card says "Tap to check in" without a work location | 006 (004) | no (resolved 2026-12-26) |
| G-L1-131 | [L1-part2.md](L1-part2.md) | With the `website` addon the header shows the logo of the website | 018 | no |
| G-L1-132 | [L1-part2.md](L1-part2.md) | A job title typed in an Arabic session becomes a custom title | 018 | no |
| G-L1-133 | [L1-part2.md](L1-part2.md) | Some data stays as typed on Arabic pages | 018 | no |
| G-L1-134 | [L1-part2.md](L1-part2.md) | Without the attendance addon only HR managers edit work locations | 018 | no |
| G-L1-135 | [L1-part2.md](L1-part2.md) | An archived employee whose login is still active gets no message | 018 | no |
| G-L1-136 | [L1-part2.md](L1-part2.md) | Internal users keep Odoo's account menu on portal pages | 018 | no |
| G-L1-137 | [L1-part2.md](L1-part2.md) | The photo of the user is only on the pages of the portal suite | 018 | no |
| G-L1-138 | [L1-part2.md](L1-part2.md) | With the `website` addon a logged-in employee cannot open the home page at `/` | 018 | no |
| G-L1-139 | [L1-part2.md](L1-part2.md) | The core addon does not extend `hr.version` | 018 | no |
| G-L1-140 | [L1-part2.md](L1-part2.md) | Annual and casual leave have no shared balance | 018 | no |
| G-L1-141 | [L1-part2.md](L1-part2.md) | Time off types that appear later are on the portal at once | 018 (005) | no |
| G-L1-142 | [L1-part2.md](L1-part2.md) | Nothing limits how often an employee asks for the contract PDF | 018 | no |
| G-L1-143 | [L1-part2.md](L1-part2.md) | An SVG or WebP logo is not in the contract PDF | 018 | no |
| G-L1-144 | [L1-part2.md](L1-part2.md) | Odoo may approve extra hours by itself | 018 (016) | no |
| G-L1-145 | [L1-part2.md](L1-part2.md) | A forgotten check-out counts no hours until HR corrects it | 018 (016) | no |
| G-L1-146 | [L1-part2.md](L1-part2.md) | The monthly quota of authorizations refills only approved time | 018 (005) | no |
| G-L1-147 | [L1-part2.md](L1-part2.md) | The employee and the schedule must have the same timezone | 018 | no |
| G-L1-148 | [L1-part2.md](L1-part2.md) | A day off of one date cuts a shift over midnight | 018 | no |
| G-L1-149 | [L1-part2.md](L1-part2.md) | A later record of HR blocks the check-out of the same day | 018 (016) | no |
| G-L1-150 | [L1-part2.md](L1-part2.md) | When hours cannot show that a check-out was forgotten | 018 | no |
| G-L1-151 | [L1-part2.md](L1-part2.md) | Where HR sees that a request covers worked time | 019 (005) | no |
