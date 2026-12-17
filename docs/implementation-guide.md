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
7. **Tick the task** in `tasks.md` (`- [X]`).
8. **Record gaps and fix documents.** If the documents were wrong or silent, correct the spec
   file in the same change, or add a gap (`docs/gaps/L<n>.md`, format in `docs/gaps/README.md`).
9. **Commit** one task per commit (message format in conventions §6). Push and open or update the
   pull request only when the maintainer asks.

Never mark a task done because the code "looks right"; done means its test ran and passed.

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
5. If the weaker model invents a field, method or XML id, stop it: the name must come from the
   spec or be verified in `odoo-src/`.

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
- Record the result at the bottom of the quickstart in the pull request description
  ("Quickstart run on <date>: all steps passed" or the failing step).

## 6. Definitions of done

### 6.1 Task

See [AGENTS.md](../AGENTS.md) §7: test written first and passing, `make test ADDON=...` clean,
`make lint` clean, names as specified, task ticked, gaps recorded.

### 6.2 Spec

- [ ] Every task in `tasks.md` is ticked and the spec's own "Definition of done" list is
      satisfied.
- [ ] `make test` (all addons) and `make lint` pass; CI is green on the pull request.
- [ ] Coverage of each touched addon is at least 90 % (`make coverage`).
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
