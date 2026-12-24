# Implementation guide

How to turn a spec folder into working, tested addons with any coding model, how to split work
between a weaker and a strong model, how to review a pull request, and what "done" means for a
task, a spec, a level and a release. Agents also follow [AGENTS.md](../AGENTS.md).

## 1. Before the first task of a spec

1. Environment ready ([dev-environment.md](dev-environment.md)): `make setup` done, `make test`
   green on `main`.
2. Create the branch: `git switch -c NNN-short-name main` (same name as the spec folder).
3. Point Spec Kit at the spec (only needed for the `/speckit-*` skills):
   `export SPECIFY_FEATURE_DIRECTORY=specs/NNN-short-name`.
4. Load the context, as listed in [AGENTS.md](../AGENTS.md) §1 for the session type.
5. Check `docs/gaps/` for open gaps of this spec marked `Blocking: yes`. Do not start a blocked
   task; ask the maintainer.
6. Check that the specs it depends on are done (see [roadmap.md](roadmap.md)).

## 2. The task loop

Repeat for each task of `tasks.md`, in order (tasks marked `[P]` may be done in any order among
themselves when they touch different files):

1. **Read the task.** It names the files, the names, the behaviour and a `Test:` line. Read the
   referenced contract and data-model entries. If anything is unclear, decide the safest option,
   continue and record a gap (step 8).
2. **Write the test first** in the file the task names (or the spec's test file for that area).
   Use `HpeTestCommon` personas (`tests/common.py`), never demo data, never admin as the actor.
3. **Run it and see it fail** for the expected reason:

   ```bash
   make test ADDON=hr_portal_eg_leave TEST_TAGS=/hr_portal_eg_leave:TestTimeOffController.test_new_request_creates_confirm_leave
   ```

4. **Implement** exactly what the task says. Verify any native name not already in
   `odoo19-reference.md` or `research.md` in `odoo-src/` before using it.
5. **Run the test again**, then the whole addon: `make test ADDON=<addon>`. Fix until green and
   the log is clean.
6. **Lint**: `make lint` (ruff, pylint-odoo, prettier, OCA checks). Fix everything it reports.
7. **Write the evidence, then tick the task** in `tasks.md`: replace the placeholder of the task's
   `Evidence:` line with the exact command, the real result and the date, then tick (`- [X]`). No
   evidence, no tick. A task marked `[MANUAL]` is never ticked by an agent.
8. **Record gaps and fix documents.** If the documents were wrong or silent, correct the spec
   file in the same change, or add a gap (`docs/gaps/L<n>.md`, format in `docs/gaps/README.md`).
   If you changed a number, name or message, search it everywhere before you commit:
   `grep -rnw "<number>" specs docs CHANGELOG.md <addon>`; fix every stale copy.
9. **Commit** one task per commit (message format in conventions §6). Push and open or update the
   pull request only when the maintainer asks.

Never mark a task done because the code "looks right"; done means its test ran and passed and the
result is written in the task's `Evidence:` line.

### 2.1 How a spec's `tasks.md` must be built

The maintainer cannot change the model or effort of the agents, so the documents carry the
structure. A spec is ready for implementation only when its `tasks.md` has:

- one task for **every** FR and SC of `spec.md`, and a "Requirement coverage" table (requirement ->
  tasks -> test names). A success criterion with no task is never built;
- a `Covers:` and an `Evidence:` line per task, `[MANUAL]` on every step that needs a person, and
  Definition of done lines marked MANUAL for them;
- a "Numbers register" (each number that appears in more than one file, with its grep) and a
  "Measured numbers" table for query counts, coverage and test counts;
- a "Design rules checklist" taken from `docs/design/design-guide.md` §7 and its sections, with how
  each rule is checked (test or MANUAL);
- a close-out task for the documents that are always forgotten: `CHANGELOG.md`, the sudo inventory
  in the plan and data model, gaps and their index, `research.md`, translations;
- a preflight command that lists the names the spec reuses from earlier specs;
- a test for every value shown on a page with HTML in it (escaping), and for every extension hook
  (tiles, cards, notices) a test that a hostile value is cleaned.

`specs/003-profile-contract/tasks.md` is the model.

## 3. Weaker and strong models

Tasks are written so that a weaker model can implement most of them. Some need more judgement.

| Kind of task | Who implements | Who reviews |
|---|---|---|
| Plain model fields, views, menus, templates, data, demo records, translations, non-security tests | Any model | Any model or the maintainer, using §4 general items |
| `[STRONG]`: groups, `ir.model.access.csv`, record rules, `sudo()`, locks and concurrency, report and download access, chatter filtering, grant/revoke, applying approved effects to native records | Strong model or the maintainer | Strong model or the maintainer, using §4 security items line by line |

Working pattern with a weaker model:

1. Give it `AGENTS.md`, the spec folder and one task at a time, not the whole `tasks.md`.
2. Let it write the test and the code; run `make test` yourself and read the log.
3. When a `[STRONG]` task comes, either switch to the strong model for that task or let the weaker
   model draft it and have the strong model review the diff with §4 before committing.
4. At the end of each user story, ask the strong model for a review of the whole story's diff
   (`/code-review` or equivalent) focusing on §4.2.
5. At the end of the work session the weaker model writes the report of
   [AGENTS.md](../AGENTS.md) §9. A report without evidence per task is sent back.
6. If the weaker model invents a field, method or XML id, stop it: the name must come from the
   spec or be verified in `odoo-src/`.
7. A final independent review may be needed after the reviewer: see §7.

## 4. Review checklist (every pull request)

### 4.1 General

- [ ] Each changed behaviour has a test that failed before and passes now; `make test` and
      `make lint` are green locally and in CI.
- [ ] Names, routes, messages and file paths match the spec exactly; deviations are documented in
      the spec in the same pull request.
- [ ] Only Odoo 19 Community modules in `depends`; no addon depends on a higher level; no
      `if module installed` checks.
- [ ] Native data stays in native models; no parallel engine (constitution III).
- [ ] `<list>` not `<tree>`, `models.Constraint` not `_sql_constraints`, `type='jsonrpc'` not
      `type='json'`, `group_ids` not `groups_id` (odoo19-reference §10).
- [ ] Frontend: Interaction API only, no `publicWidget`, no external libraries, logical
      `ms-*`/`me-*`/`text-start`/`text-end` classes, usable at 360 px, location read only on a
      button press.
- [ ] Every user-visible string is translatable; new strings are in the `.pot`.
- [ ] Tasks ticked in `tasks.md`; new gaps recorded; `CHANGELOG.md` `Unreleased` updated for
      visible changes.

### 4.2 Security (brief §6; mandatory for `[STRONG]` tasks)

- [ ] **S-01** Group implications unchanged: `group_hpe_employee` implies nothing; officer implies
      `base.group_user` and `hr.group_hr_user`; manager implies officer and `hr.group_hr_manager`.
- [ ] **S-02** No ACL or rule names `base.group_portal`; Sara (portal, not employee) gets nothing
      (test present).
- [ ] **S-03** No ACL for `group_hpe_employee` (or a justified read-only exception with an owner
      rule and generic-route tests); no write/create/unlink for it on native models.
- [ ] **S-04** The employee comes only from `_hpe_get_portal_employee()`; no `employee_id` read
      from the request.
- [ ] **S-05** Every id from URL or form is searched with its owner condition; missing and
      foreign both give the same 404 (test present).
- [ ] **S-06** All routes `auth='user'`; state changes are `POST` on `type='http'` with CSRF;
      only allow-listed parameters; no `**kw` into `create`/`write`.
- [ ] **S-07** Every `sudo()` is in a model method, after resolution and ownership, with a
      `# sudo:` comment, listed in the plan's sudo inventory; no sudo recordset reaches a
      template.
- [ ] **S-08** Numbers finite and in range; dates parsed server-side in the employee's timezone;
      uploads through `validate_upload` (size, sniffed MIME, allow-list), linked server-side.
- [ ] **S-09** Chatter shows only `comment` + `mail.mt_comment` + not internal, and only those
      messages' attachments.
- [ ] **S-10** Every PDF/download checks owner and state in the model or `_get_report_values`.
- [ ] **S-11** Wage only on the contract page and only with `hpe_show_wage`.
- [ ] **S-12** Fixed, translated error messages; no `str(e)` in responses or URLs.
- [ ] **S-13** Tests: other employee (404), non-employee portal user, anonymous redirect,
      `call_kw` denied, CSRF missing rejected, one cross-company case.
- [ ] Native guards bypassed by `sudo()` (security-model §4.3) are re-checked by the portal
      method.
- [ ] Concurrency-sensitive code (attendance, approvals) locks before reading state, and a test
      shows a repeated request does not duplicate or toggle.

### 4.3 Evidence checks (reviewer agent: do these first, then the checklists of 4.1 and 4.2)

Lessons of the spec 002 final review: a success criterion with no task was never built; a spec
was ticked as if the manual quickstart had run; a number changed in the code but not in the
documents; `CHANGELOG.md`, the sudo inventory and the `.pot` were forgotten; a design rule was
missed; data from a hook was not cleaned. The checks below are the answer. Report each one with
the command you ran.

- [ ] **R1 Ticks against evidence.** For every `[X]` in `tasks.md` (tasks and Definition of done):
      the `Evidence:` line has a command, a real result and a date, and the result is plausible
      (test count, "log clean"). Re-run `make test ADDON=<addon>` and `make lint` yourself, and the
      `Test:` command of every `[STRONG]` task. A tick without evidence, with a different result,
      or on a `[MANUAL]` task or line is a **false tick**: a major finding. Check `git log`: one
      commit per task, and the message names the task.
- [ ] **R2 Requirement coverage, from the spec.** Start from `spec.md`, not from `tasks.md`: for
      every FR, SC and acceptance scenario find the task and the test (`grep -n "def test_<name>"`)
      and read the test body: does it assert the requirement or only that the page loads? A
      requirement with no task or no test is a finding (spec 002 SC-006: no task, never built).
      Write the matrix in the report.
- [ ] **R3 Every number, everywhere.** List each number the diff or the new documents state
      (counts, limits, budgets, sizes, "currently N"). For each: `grep -rnw "<number>" specs docs
      CHANGELOG.md <addon>/`. Every stale copy is a finding (spec 002: 26 became 33, a copy stayed
      in `docs/gaps/L1.md`). Check the spec's "Numbers register" too.
- [ ] **R4 Close-out files.** `CHANGELOG.md` `[Unreleased]`; the plan's and data model's sudo
      inventory against `grep -rn "sudo(" <addon>/` (same places, same count); `docs/gaps/` entry,
      status and index row; `research.md` UNVERIFIED rows; `odoo19-reference.md` for shared facts;
      translations (`.pot` if the file exists, no string built with f-strings); manifest `data` and
      `demo` lists, `__init__.py` imports, `tests/__init__.py` imports; the `Status` line of `spec.md`.
- [ ] **R5 Design rules.** Open the spec's row in `docs/design/design-guide.md` §7 and the spec's
      "Design rules checklist"; compare each rule with the templates and SCSS (touch target 44 px,
      `<bdi>`, no hex colour, logical classes, icons `aria-hidden`, empty state without button).
      A rule that needs a screen is for the maintainer: list it, do not tick it.
- [ ] **R6 Hostile values.** Every value shown on a page or returned across a hook (tiles, cards,
      notices, template values, error messages) is escaped or cleaned, and a test puts HTML or a
      foreign URL in it. A hook that returns data without a cleaner is a finding.
- [ ] **R7 Mutation check of the security tests.** For every `[STRONG]` security test class, break
      the guard it claims to prove, one change at a time, run that test and see it fail, then
      restore the file: remove the owner condition, change `auth='user'`, return the wage when the
      setting is off, drop the group or flag check, `t-out` to `t-raw`, remove the CSRF or the
      `isinstance` guard. At least one mutation per S-rule the spec touches and per negative case in
      its Definition of done. A test that stays green is a finding ("test does not prove"). Do
      this in a throw-away `git worktree`, or when you are the only session in the checkout, edit
      and restore with `git checkout -- <file>`; never stash or reset; finish with `git status`
      showing only your report. List every mutation and result in the report.
- [ ] **R8 Measured numbers in the repo.** Query counts, coverage and test counts are written in the
      spec's "Measured numbers" (not only in a pull request). Re-measure them; a difference of more
      than 10 % or a missing number is a finding. Check that each guard (a query bound) fails when
      set too low.
- [ ] **R9 Report against diff.** Compare the implementer's report (AGENTS.md §9) with `git diff
      --stat main...`: a changed file the report does not mention, or a "no change" for a document
      that changed, is a finding.
- [ ] **R10 Run the CI environment.** CI is not your local Odoo: it uses the pinned Docker image
      (`docker/Dockerfile.ci`, an older Odoo build), installs every addon and runs `make test-ci`.
      Spec 002 passed locally and failed in CI because that older build still had two self-writable
      fields (`category_ids`, `employee_bank_account_ids`; now protected). Run `make test` (all
      addons, no `ADDON=`) and, when Docker Desktop is running, `make test-ci`; otherwise read the CI
      result of the pull request before you say "ready". A security sentinel that fails only in CI is
      a finding about the code, not about CI.

Reviewer report format: findings first, as a table (id, severity `blocker`/`major`/`minor`,
`file:line`, what is wrong, the command or evidence that shows it). Then: ticks audited (N ticked,
N with evidence, N re-run, N false); the requirement matrix; numbers searched; mutations
(mutation -> test failed yes/no); what was **not** checked and why. Do not fix anything in the
review session unless the maintainer asks.

## 5. Running a spec's manual quickstart

Each spec has `quickstart.md`, a manual test with the demo personas (brief §13). To run it:

```bash
make demo                      # fresh hrp_demo with all installed addons, demo data, Arabic
make run DB=hrp_demo           # http://localhost:8020
```

- Sign in as each persona in a separate browser profile or private window (passwords are `demo`
  in the demo database only).
- For geofence steps use Chrome DevTools location override (dev-environment §6); remember the
  browser allows geolocation only on `localhost` or HTTPS.
- Follow every step including the negative security checks (Sara, Youssef's ids in Mona's
  session, a logged-out window), and repeat the main path in Arabic.
- Record the result in the repository: in the Evidence line of the spec's `[MANUAL]` quickstart task
  in `tasks.md` ("Quickstart run on <date>: all steps passed" or the failing step), and copy it
  into the pull request description. Only the maintainer runs and ticks it; an agent never does.

## 6. Definitions of done

### 6.1 Task

See [AGENTS.md](../AGENTS.md) §7: test written first and passing, `make test ADDON=...` clean,
`make lint` clean, names as specified, task ticked, gaps recorded.

### 6.2 Spec

- [ ] Every task in `tasks.md` is ticked with real evidence (`[MANUAL]` tasks by the maintainer) and
      the spec's own "Definition of done" list is satisfied.
- [ ] Every FR and SC of the spec has a task and a named test (requirement coverage table).
- [ ] Measured numbers (queries, coverage, tests) are written in the spec's `tasks.md`.
- [ ] `CHANGELOG.md`, the sudo inventory, gaps and their index, `research.md` are updated.
- [ ] The review of §4.3 is done; for specs that meet §7 the final independent review too.
- [ ] `make test` (all addons) and `make lint` pass; CI is green on the pull request.
- [ ] Coverage of each touched addon is at least 90 % (`make coverage`); the number is in `tasks.md`.
- [ ] The security checklist of security-model §7 is satisfied.
- [ ] `quickstart.md` passes by hand in English and Arabic with the demo personas.
- [ ] Documents match the code (spec, plan, data model, contracts); `odoo19-reference.md` updated
      with new shared facts; gaps recorded.
- [ ] Pull request reviewed with §4 and merged into `main`.

### 6.3 Level

- [ ] All specs of the level are done (level 1: 001-006, level 2: 007-011, level 3: 012-017).
- [ ] Each addon installs alone (with only its dependencies) in a fresh database without errors
      or warnings, and uninstalls cleanly.
- [ ] `make demo` succeeds with a clean log, Arabic loaded.
- [ ] All security tests pass together: `make test TEST_TAGS=hpe_security`.
- [ ] Every page checked at 360 px width and on desktop, in English and Arabic (right to left).
- [ ] All strings translated in `ar.po` for every addon of the level.

### 6.4 Release (1.0, 1.1, 1.2)

- [ ] Level done (6.3).
- [ ] Manifest versions set (`19.0.1.0.0`, `19.0.1.1.0`, `19.0.1.2.0` for addons introduced or
      changed in the level; conventions §8).
- [ ] `CHANGELOG.md`: `Unreleased` moved to `[1.x.0] - <date>` with Added / Changed / Fixed /
      Security.
- [ ] README updated (status, features, screenshots); each addon's `README.rst` and
      `static/description/index.html` updated.
- [ ] Screenshots (phone and desktop, English and Arabic) and the Apps Store cover in
      `static/description/`.
- [ ] Tag `v1.x.0` on `main`; `make release-apps` regenerates the `19.0` branch; Apps Store
      **Scan** pressed (only after the publishing approval, gap G-GEN-007).
- [ ] Release notes mention known limits: GPS can be faked; HTTPS needed for geolocation on
      phones; open gaps that affect users.

## 7. Final independent review (when it is worth it)

A review by a reviewer agent can itself miss things (spec 002 needed a final review after the
review). A final independent review is a second pass over **both** the implementation and the
reviewer's work. It costs a strong model and a fresh session, so use it by this rule.

**Do it when any one of these is true:**

- 8 or more tasks are `[STRONG]`, or at least a quarter of the tasks (spec 003: 11 of 30);
- the spec adds `sudo()`, overrides a native route, shows money (the wage), adds an ACL or record
  rule, or serves a file or report;
- the implementation and the review were both done by the same family of weaker models without a
  human reading the diff line by line;
- the reviewer's fix commits touched security files (`security/`, controllers, `sudo()` code) or
  more than 150 lines;
- it is the first spec of a new kind (first controller override, first money value, first upload).

**Skip it when** the spec has fewer than 3 `[STRONG]` tasks, adds no security surface, and the
reviewer found only minor issues.

**How:**

1. Wait until the reviewer's findings are fixed, committed and `make test` and `make lint` are green.
2. Start a fresh session on the strongest model available (or do it yourself). Give it the branch
   (diff against `main`), `tasks.md`, the implementer's report, the reviewer's report and the fix
   commits (prompt: `docs/session-guide.md` §6).
3. It repeats §4.3 on a sample: **every** `[STRONG]` tick, **every** SC, **every** number that
   changed, at least three mutations of its own.
4. It audits the reviewer: was each finding fixed correctly (read the fix commit line by line for
   regressions)? Are the reviewer's "no finding" areas right (spot-check three controls the reviewer
   called fine)? Re-run at least three of the reviewer's mutations. Is anything in the reviewer's "not
   checked" list important? Did a fix change a number, name or message without updating every copy?
5. Report: findings table as in §4.3, plus a section "Reviewer audit" (what the reviewer got right,
   missed or got wrong) and a decision: **merge**, **merge after these fixes**, or **back to the
   implementer**. It does not fix anything unless the maintainer asks.
6. The maintainer then does the `[MANUAL]` tasks (quickstart, 360 px, Arabic).
