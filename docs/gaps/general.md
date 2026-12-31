# General gaps (project level)

Format and rules: [README.md](README.md). The questions of release 1.0 are in [L1.md](L1.md) and
[L1-part2.md](L1-part2.md).

## G-GEN-002: An Enterprise environment for the later ideas
- Spec: roadmap, the later ideas
- Context: Payslips, documents and signing need Odoo Enterprise, for example on Odoo.sh. Releases 1.0
  to 1.2 need only Community.
- Default chosen in the docs: releases 1.0 to 1.2 never depend on it.
- Blocking: no.
- Resolve when: they are specified.

## G-GEN-004: Other custom modules in a real database
- Spec: dev-environment
- Context: A real database may carry other custom modules that change `hr.employee`,
  `hr.attendance`, `hr.leave`, `hr.expense` or work locations. The `hpe_` prefix avoids field
  clashes, not behaviour clashes.
- Options: A) list the other modules and their models; B) test on a sanitised copy in a staging
  environment; C) ignore for now.
- Default chosen in the docs: C. The suite touches native models only through `hpe_` fields,
  `_inherit` extensions with `super()`, and no overridden native methods except documented ones.
- Blocking: no.
- Resolve when: before the first installation on a real database.

## G-GEN-005: Company selector for users with employees in several companies
- Spec: 002, 006
- Context: Odoo allows one employee per user per company. A user with employees in two companies
  (for example an internal user who also uses the portal) sees only the employee of the main
  company (`res.users.company_id`) in releases 1.0 to 1.2, because portal requests carry no
  `allowed_company_ids`.
- Options: A) none (main company only); B) a company switcher on the portal storing the choice in
  the session, validated against the user's `company_ids` and employees; C) one portal user per
  company.
- Default chosen in the docs: A. Persona `ahmed` (second company) has a single employee, so the
  multi-company tests do not need the selector.
- Blocking: no.
- Resolve when: a real user with employees in several companies appears; implement after release 1.2.

## G-GEN-006: Testing geolocation on a real phone (HTTPS tunnel tool)
- Spec: 004
- Context: Browser geolocation needs HTTPS or `localhost`. A phone cannot reach the `localhost` of a
  computer, so a test on a real phone needs an HTTPS address.
- Options: A) a tunnel service client (for example `cloudflared` or `ngrok`); B) a staging server; C) a reverse proxy with a certificate trusted by the phone; D) test only with Chrome
  DevTools location override (brief section 8).
- Default chosen in the docs: D. Real-phone testing is optional and not part of the definition of
  done of spec 004.
- Blocking: no.
- Resolve when: a phone demo is wanted.

## G-GEN-008: Whether to show the wage at all
- Spec: 003
- Context: Brief section 6 rule 11: the wage is hidden by default; the company setting
  `hpe_show_wage` (default off) may show it on the contract page only. Some companies, or Egyptian
  labour practice, may prefer the portal never to show salary at all (shoulder surfing on a phone,
  shared devices, payroll confidentiality).
- Options: A) keep the optional setting (brief); B) remove the setting and never show wage;
  C) show only to the employee after a second confirmation (re-authentication, not planned).
- Default chosen in the docs: A, exactly as in the brief. Never on the dashboard.
- Blocking: no.
- Resolve when: a company asks for another policy.

## G-GEN-009: Data retention period for location data
- Spec: 004
- Context: Coordinates, IP and browser of attendances are personal data. The setting
  `hpe_location_retention_days` (default 180, 0 = keep) triggers a daily clearing of older values
  (`docs/security-model.md`). The legal basis under Egyptian data protection law (Law 151 of 2020) was
  not checked.
- Options: A) keep forever (0); B) 90 days; C) 180 days; D) 365 days.
- Default chosen: C, by the maintainer on 2026-12-30 (spec 019, decision 39).
- Blocking: no.
- Resolve when: a company and its legal advisor set another period.

## G-GEN-010: The later ideas are not specified
- Spec: roadmap
- Context: Enterprise features (payslips, documents, signing, a bridge to the Approvals app) and mobile
  features (install on the phone, automatic check-in, notifications) are only an outline in
  `docs/roadmap.md`. An automatic check-in also needs a privacy and legal design.
- Default chosen in the docs: they are specified after release 1.2.
- Blocking: no.
- Resolve when: release 1.2 is done.

## G-GEN-011: Odoo source commit of the documents
- Spec: all
- Context: All documents must cite the same Odoo 19.0 Community commit.
- Blocking: no.
- Status: resolved (2026-12-09)
- Decision: the commit `64caf95d` of branch `19.0` is cited everywhere. Line numbers may move on a
  newer commit; names do not.

## G-GEN-012: Node.js and `rtlcss`
- Spec: 001, 006
- Context: Odoo builds the Arabic (right-to-left) CSS with `rtlcss`, which needs Node.js.
- Blocking: no.
- Status: resolved (2026-12-16)
- Decision: `make setup` installs `rtlcss` in `.tools/` when it is missing. Templates use logical
  classes, so most of the layout is right-to-left without it.

## G-GEN-013: `hr_homeworking` per-weekday locations
- Spec: 004
- Context: `hr_homeworking` is auto-installed with `hr` in Odoo 19 and adds per-weekday work
  locations on the employee. The geofence of release 1.0 uses `work_location_id` plus
  `hpe_extra_work_location_ids` only.
- Options: A) ignore `hr_homeworking`; B) also allow today's weekday location.
- Default chosen in the docs: A.
- Blocking: no.
- Resolve when: a company uses per-weekday locations.

## G-GEN-014: Dashboard cards of release 1.0 (no documents counter)
- Spec: 006
- Context: The design mockup shows a "documents" counter, which needs the Enterprise Documents
  app (later).
- Options: A) three cards at release 1.0 and "Assets in custody" from release 1.1; B) a placeholder card.
- Default chosen in the docs: A. Since 2026-12-27 release 1.1 adds no card either (G-GEN-018).
- Blocking: no.
- Resolve when: Enterprise documents are specified.

## G-GEN-015: Contact data on the My Department page
- Spec: 003
- Context: The page shows department name, manager name, colleagues' names and job titles. Work
  email and phone of colleagues might be wanted but are personal data.
- Options: A) names and job titles only; B) plus work email and work phone; C) a company setting.
- Default chosen in the docs: A.
- Blocking: no.
- Resolve when: a company asks.

## G-GEN-016: Forgotten check-out safeguard beyond native auto check-out
- Spec: 004; roadmap
- Context: Odoo 19 has `res.company.auto_check_out` and a cron closing open attendances. The
  idea goes further (asks the employee after N hours, closes at the deadline, never crosses local
  midnight). Release 1.0 documents the native feature only.
- Options: A) native only; B) build such a safeguard later.
- Default chosen in the docs: A.
- Blocking: no.
- Update (2026-12-27): release 1.0 handles a forgotten check-out itself. It does not block the next day, and HR gets a
  filter and a warning (spec 018).
- Resolve when: reminders are specified.

## G-GEN-017: Local mail catcher
- Spec: 001
- Context: No outgoing mail server is configured on `hrp_dev`/`hrp_demo`; mails stay in the queue
  (Settings > Technical > Emails). A catcher such as MailHog would render them.
- Options: A) read the queue in Odoo; B) install a mail catcher.
- Default chosen in the docs: A.
- Blocking: no.
- Resolve when: rendered emails must be checked.

## G-GEN-018: Place of the attendance card when release 1.1 adds a fourth card
- Spec: 010
- Context: In release 1.0 attendance is the third card, so it takes the full row on phones, as the
  maintainer asked on 2026-12-17. Release 1.1 adds "Assets in custody": with four cards every card is
  half a row and attendance loses its wide place.
- Options: A) four equal cards, two per row; B) attendance always takes the full row and the others
  share the rest; C) no card for assets, only the count on the "My Assets" tile.
- Status: resolved (2026-12-27)
- Decision: C, by the maintainer. "My Assets" shows the count as its badge, there is no card, and release 1.0 is
  not affected. The mockup page "Release 1.1 dashboard (plan)" follows it. In release 1.2 the card "Requests to correct" (spec
  015) is a fourth card on the days it appears.
- Blocking: no.
