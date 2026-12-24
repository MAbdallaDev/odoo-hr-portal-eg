# Instructions for AI coding agents

This repository is `odoo-hr-portal-eg`: an employee self-service portal for **Odoo 19
Community**, built as eight addons over three levels (see `README.md`). The documents are
complete; the code is written from them, one small task at a time. These instructions apply to
any agent (Claude Code, Copilot, Codex, Gemini, a local model). They do not replace the
constitution; they tell you how to follow it.

## 1. What to read (before the first edit of a session)

Reading everything costs a large part of a session, so read by session type
(`docs/session-guide.md` §2).

**Work session** (implementing tasks):

1. `docs/session-guide.md`: size, model, learning mode, answers.
2. `docs/project-brief.md`: binding decisions. Never contradict it.
3. `specs/NNN-name/plan.md` and, in `tasks.md`, the introduction, the current phase and the
   "Dependencies" section.
4. Per task: only the parts it refers to in `spec.md`, `data-model.md`, `contracts/*.md` and
   `research.md`.
5. For a `[STRONG]` task, also: rules S-01..S-13 in `.specify/memory/constitution.md` and the parts
   of `docs/security-model.md` about the models it touches.

**Main and review sessions, or any change to a spec:** also the full constitution,
`docs/architecture.md`, `docs/security-model.md` and the whole spec folder.

**Review sessions** also read `docs/implementation-guide.md` §4 and §7 in full: they are the procedure.

**Paths.** Specs write `addons/<addon>/...`. In this checkout the addons sit at the repository root
(`hr_portal_eg/`, `hr_portal_eg_attendance/`, ...): read `addons/hr_portal_eg/x` as `hr_portal_eg/x` and check with
`ls` before you create a file (gap G-L1-020).

Search, do not read in full: `docs/odoo19-reference.md` (verified Odoo facts),
`docs/architecture.md` (extension points, request flows), `docs/conventions.md` (naming, style,
tests, commits) and `docs/implementation-guide.md` (task loop, review checklist). If a task is
unclear after this, read more; never guess to save tokens.

## 2. Pick and execute one task

1. Take the **first unticked task** in `tasks.md` whose dependencies are done (tasks marked `[P]`
   may run in parallel only if they touch different files).
2. If the task is marked **`[STRONG]`**, follow section 6. Sonnet 5.5 may implement it, but must
   name it in the report for the strong-model review before merge. A weaker model stops and reports.
   If the task is marked **`[MANUAL]`**, skip it: a person does it (section 7). Never tick it.
3. Read the files the task names, plus the contract (`contracts/*.md`) and data model entries it
   refers to.
4. **Write the test first** (the `Test:` line names the class and method). Run it and see it fail
   for the right reason.
5. Implement exactly what the task says, with the names it gives. Do not add features, fields,
   routes or options the task does not ask for.
6. Run the task's command, for example
   `make test ADDON=hr_portal_eg_attendance TEST_TAGS=/hr_portal_eg_attendance:TestCheckIn`,
   then `make test ADDON=<addon>` for the whole addon, then `make lint`.
7. Fill the task's `Evidence:` line in `tasks.md` with the command you ran, its real result and the
   date, then tick the task (`- [X]`). No evidence, no tick. If you changed a number, a name or a
   message that the documents also write, `grep` for it in `specs/`, `docs/`, `CHANGELOG.md` and the
   addon and fix every copy in the same change. If something was unclear or wrong in the documents,
   fix the document in the same change or record a gap (section 8).
8. One task, one commit (see `docs/conventions.md`). Never commit, push or merge unless the human
   maintainer asked you to.

## 3. Forbidden (never, in any addon of levels 1-3)

| Forbidden | Do instead |
|---|---|
| Any `ir.model.access` row or `ir.rule` on `base.group_portal` | Give access (if any) to `hr_portal_eg.group_hpe_employee` only, read-only, with an owner record rule |
| `auth='public'` or `auth='none'` on any route | `auth='user'` always |
| `sudo()` before the employee is resolved and ownership is checked | Resolve with `hr.employee._hpe_get_portal_employee()`, search the record with its owner condition, then call a narrow model method that uses `sudo()` with a one-line comment |
| Passing a sudo recordset to a template | Reduce to plain dicts and values first |
| Employee id taken from URL, form or JSON | Employee comes only from the session |
| Different responses for "not found" and "not yours" | Same HTTP 404 for both |
| `hr.contract` (does not exist in Odoo 19) | `hr.version` (`employee.version_id`) |
| `hr.expense.sheet` (does not exist in Odoo 19) | `hr.expense` alone, `action_submit()`, `approval_state` |
| `<tree>` views, `view_mode="tree"` | `<list>`, `view_mode="list"` |
| `_sql_constraints` | `models.Constraint`, `models.Index`, `models.UniqueIndex` |
| `@route(type='json')` | `type='jsonrpc'` for reads only; state changes are `type='http'`, `methods=['POST']` with CSRF |
| `publicWidget`, OWL apps, jQuery widgets, external JS/CSS libraries | `Interaction` from `@web/public/interaction`, registry `public.interactions` |
| `**kw` (or any unfiltered dict) into `create` / `write` | Read allow-listed parameters, validate with `odoo.addons.hr_portal_eg.tools.validation` |
| `str(e)`, tracebacks or database errors in a response, URL or flash message | Fixed, translated messages; log details server-side with `_logger` |
| Any Enterprise module (`approvals`, `hr_payroll`, `documents`, `sign`, `helpdesk`, `web_studio`, ...) in `depends`, imports or XML ids | Community only; level 4/5 integration is out of scope |
| Invented field, method, XML id or route names | Use the names in `docs/odoo19-reference.md` or the spec; verify anything else in `odoo-src/` |
| `groups_id` on `res.users`, `users` or `category_id` on `res.groups` | `group_ids`, `user_ids`, `privilege_id` (Odoo 19) |
| Showing the wage anywhere except the contract page with `hpe_show_wage` on | Never on dashboard, cards, tiles, logs |
| Hard-coded `left`/`right` in templates or SCSS | Logical classes `ms-*`, `me-*`, `text-start`, `text-end` |
| Reading the browser location outside a button press | Only on check-in/check-out click |

## 4. How to verify an Odoo fact

The Odoo 19.0 Community source is cloned by `make setup` into `odoo-src/odoo/` (apps in
`odoo-src/odoo/addons/`, framework in `odoo-src/odoo/odoo/`). Before using any native name that is
not in `docs/odoo19-reference.md` or in the spec's `research.md`:

```bash
# field or selection value
grep -n "in_mode" odoo-src/odoo/addons/hr_attendance/models/hr_attendance.py
# method signature
grep -n "def _get_durations" odoo-src/odoo/addons/hr_holidays/models/hr_leave.py
# XML id (record, template or menu)
grep -rn 'id="portal_layout"' odoo-src/odoo/addons/portal/views/
# group implications
grep -n "implied_ids" odoo-src/odoo/addons/hr/security/hr_security.xml
```

Record each new fact with `path:line` in the spec's `research.md` (and in
`docs/odoo19-reference.md` if other specs will need it). If you cannot find it, do not use it:
write `UNVERIFIED` and open a gap.

## 5. Commands

Run from the repository root inside WSL (planned targets; spec 001 creates the `Makefile`).

| Command | What it does |
|---|---|
| `make setup` | Clone Odoo 19 into `odoo-src/`, create `venv/`, install requirements and dev tools, create `odoo.conf`, install `rtlcss`, install the git hook |
| `make run` | Odoo on database `hrp_dev`, port 8020 (`ARGS="..."` adds options) |
| `make demo` | Fresh `hrp_demo` with all addons, demo personas and Arabic loaded; fails on any warning in the log |
| `make demo-test` | The demo data tests on a fresh `hrp_test` with demo data (`make demo-ci` does the same in Docker) |
| `make test` | Fresh `hrp_test`, install the addons, run their tests, check the log. `ADDON=<addon>` narrows the install and default tags; `TEST_TAGS=<spec>` overrides the tags (`[-][tag][/module][:class][.method]`) |
| `make coverage` | `make test` under coverage.py: reports all addons and fails below 90 % in total. `ADDON=<addon>` reports and checks that addon only |
| `make i18n` | Rewrite the `.pot` and `ar.po` of the addons, or of `ADDON=<addon>` (`docs/conventions.md` §9) |
| `make reinstall-check` | Install the three addons, uninstall them, install them again in a throw-away database; fails on a log that is not clean or on data left behind |
| `make lint` | Every pre-commit hook on all files |
| `make shell` | Odoo shell on `hrp_dev` |

## 6. `[STRONG]` tasks

A task is marked `[STRONG]` when it touches security groups, `ir.model.access.csv`, record rules,
`sudo()`, concurrency (locks), report or download access, or chatter filtering. For such a task:

- a strong model or a human implements it, or reviews the weaker model's diff line by line;
- the review uses the security part of the checklist in `docs/implementation-guide.md`;
- its tests include the negative cases of rule S-13 (other employee, non-employee portal user,
  anonymous, `/web/dataset/call_kw`);
- each security test was seen to **fail** once with the guard it proves removed or broken (then
  restored); the task's Evidence line says which guard and that it failed. A security test that
  was never red proves nothing;
- every new `sudo()` is added to the spec's sudo inventory in the same change.

## 7. Definition of done (task)

- The test named in the task exists, failed before the change and passes after it.
- `make test ADDON=<addon>` passes on a fresh database with a clean log (no `WARNING`, `ERROR`,
  `CRITICAL`).
- `make lint` passes.
- Names, paths, routes and messages match the spec exactly.
- No forbidden item of section 3 was introduced.
- The task's `Evidence:` line holds the real command and result; the task is ticked in `tasks.md`;
  gaps and document corrections are included.
- Every number you wrote or changed was searched in all documents (step 7 of section 2).

**Never tick what you did not run.** A step that needs a person (the quickstart, a browser at 360 px,
Arabic, a phone, an approval) is `[MANUAL]` in `tasks.md`. An agent leaves it unticked, writes no
evidence for it and reports "not run (MANUAL)". The same holds for any "Definition of done" line
that depends on such a step. The maintainer ticks them.

A spec is done when every task is ticked, its quickstart passes by hand with the demo personas
(`[MANUAL]`, by the maintainer) and its own "Definition of done" checklist at the end of `tasks.md`
is satisfied, with evidence. Measured numbers (query counts, coverage, test counts) are written in
the repository (the spec's `tasks.md`), not only in a pull request description.

## 8. Logging a gap

When a document is silent, ambiguous or contradicts the Odoo source:

1. Choose the safest reasonable default (more restrictive, less data) and continue if it does not
   block.
2. Add an entry to `docs/gaps/L1.md`, `L2.md`, `L3.md` (by level) or `docs/gaps/general.md`:

   ```markdown
   ## G-L1-012: <short title>
   - Spec: 004
   - Context: what is unclear and where you found it
   - Options: A ..., B ...
   - Default chosen in the docs: ...
   - Blocking: yes/no
   - Resolve when: ...
   ```

3. Add a row to the index in `docs/gaps/README.md` and mention the gap id in your report.

Never leave `TODO`, `FIXME` or a silent guess in code or documents.

## 9. Report template (every work session, at the end)

Copy this, fill every line, write `none` where nothing applies. Do not shorten it, do not add
praise. The reviewer compares it with `git diff` and with the `Evidence:` lines.

```markdown
## Report: spec NNN, tasks Txxx-Tyyy
Branch / last commit: <branch> <short hash>. `git status`: clean / not clean (list).
Result in one line: <what works, what does not>.

### Tasks
| Task | Ticked | Evidence (command -> result, as written in tasks.md) | Commit |
|---|---|---|---|

### Not run, MANUAL or skipped (never reported as done)
- <task or check>: <why>

### Requirements touched
- <FR-/SC-> -> <test class.method>; the "Requirement coverage" table was updated: yes / no change

### Numbers
- <number>: <old> -> <new>; grep run: <command>; files fixed: <list>. Measured numbers written to: <file and row>.

### Documents changed in this work
- spec.md / plan.md / data-model.md / contracts / quickstart.md / research.md / CHANGELOG.md / gaps / odoo19-reference.md / .pot: <changed or "checked, no change">

### Security
- `[STRONG]` tasks I implemented (the reviewer must read these line by line): <list>
- New or changed `sudo()`: <file:function> -> sudo inventory updated: yes / no
- Security tests seen red before green (guard removed, test failed, guard restored): <test -> guard>

### Design rules (docs/design/design-guide.md)
- Checked: <D-xx list>. Left for the maintainer (MANUAL): <D-xx list>

### Deviations and gaps
- Differences from the spec: <list or none>. Gaps opened or changed: <G-ids or none>

### Uncertain
- <anything you are not sure about, in one line each>
```

## 10. Review sessions

A reviewer agent follows `docs/implementation-guide.md` §4 (checklist) and §4.3 (evidence checks),
and reports findings first, without fixing. When the spec has many `[STRONG]` tasks, a final
independent review of the reviewer's work follows (`docs/implementation-guide.md` §7).
