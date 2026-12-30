# General gaps (project level)

Format and rules: [README.md](README.md). Level gaps are in `L1.md`, `L2.md`, `L3.md`.

## G-GEN-001: Rights to publish
- Spec: all
- Context: The author's confirmation that the suite may be published under LGPL-3. Details are in
  the author's private notes, outside the repository. The suite is written from the Odoo 19 source
  and these documents only.
- Default chosen in the docs: the repository stays private and nothing is published until it is
  confirmed.
- Blocking: yes for any public release; no for development.
- Resolve when: before the GitHub repository is made public or anything is sent to the Apps Store.

## G-GEN-002: Odoo.sh access and a version 19 development branch
- Spec: roadmap, levels 4-5
- Context: Levels 1-3 run locally in WSL. Level 4 (Enterprise) and a pilot need an Odoo.sh
  project or an Enterprise-licensed environment, which is not available yet.
- Options: A) an Odoo.sh project with a version 19 branch; B) a trial Odoo.sh project; C) no
  Odoo.sh: stop after level 3.
- Default chosen in the docs: C for planning. Levels 1-3 never depend on Odoo.sh.
- Blocking: no.
- Resolve when: before level 4 or the pilot (roadmap M5).

## G-GEN-003: Pilot timing
- Spec: roadmap M5
- Context: Details are in the author's private notes. A pilot needs an Odoo 19 database; this
  suite does not run on earlier versions (it uses `hr.version`).
- Default chosen in the docs: development does not wait for a pilot.
- Blocking: no.
- Resolve when: a pilot is planned.

## G-GEN-004: Other custom modules in a pilot database
- Spec: roadmap M5; dev-environment
- Context: A real database may carry other custom modules that change `hr.employee`,
  `hr.attendance`, `hr.leave`, `hr.expense` or work locations. The `hpe_` prefix avoids field
  clashes, not behaviour clashes. A real database is never restored on the author's laptop
  (`docs/dev-environment.md`). Details are in the author's private notes.
- Options: A) list the other modules and their models; B) test on a sanitised copy in a staging
  environment; C) ignore for now.
- Default chosen in the docs: C. The suite touches native models only through `hpe_` fields,
  `_inherit` extensions with `super()`, and no overridden native methods except documented ones.
- Blocking: no.
- Resolve when: before the pilot (M5).

## G-GEN-005: Company selector for users with employees in several companies
- Spec: 002, 006
- Context: Odoo allows one employee per user per company. A user with employees in two companies
  (for example an internal user who also uses the portal) sees only the employee of the main
  company (`res.users.company_id`) in levels 1-3, because portal requests carry no
  `allowed_company_ids`.
- Options: A) none (main company only); B) a company switcher on the portal storing the choice in
  the session, validated against the user's `company_ids` and employees; C) one portal user per
  company.
- Default chosen in the docs: A. Persona `ahmed` (second company) has a single employee, so the
  multi-company tests do not need the selector.
- Blocking: no.
- Resolve when: a real user with employees in several companies appears; implement after level 3.

## G-GEN-006: Testing geolocation on a real phone (HTTPS tunnel tool)
- Spec: 004
- Context: Browser geolocation needs HTTPS or `localhost`. A phone cannot reach the laptop's
  `localhost`, so real-phone tests need an HTTPS tunnel or a locally trusted certificate. Nothing
  is installed. Installing any tool needs the author's approval and a decision whether it goes into
  WSL or Windows (the author's rule: never install on one side silently; the phone test needs the
  tunnel to reach WSL port 8020, so WSL is the natural side, but a Windows tool may be preferred).
- Options: A) a tunnel service client (for example `cloudflared` or `ngrok`) in WSL; B) the same
  on Windows; C) a reverse proxy with a certificate trusted by the phone; D) test only with Chrome
  DevTools location override (brief section 8).
- Default chosen in the docs: D. Real-phone testing is optional and not part of the definition of
  done of spec 004.
- Blocking: no.
- Resolve when: before the pilot, or when the author wants a phone demo. Ask the author before
  installing anything and state which side.

## G-GEN-007: Apps Store publishing approval
- Spec: all; roadmap M2-M4
- Context: The goal is a free public suite on the Odoo Apps Store under LGPL-3. Publishing needs
  the GitHub repository public, a `19.0` branch, the ownership confirmation of G-GEN-001, a
  decision on the author name shown, and screenshots and a description. Posting
  public content needs the author's explicit approval each time.
- Options: A) publish each release (1.0, 1.1, 1.2); B) publish only 1.2; C) never publish.
- Default chosen in the docs: nothing is published; the release checklist step is gated on this gap.
- Blocking: yes for publication; no for development.
- Resolve when: the author approves in chat, after G-GEN-001.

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
- Resolve when: the company states its policy, before the pilot.

## G-GEN-009: Data retention period for location data
- Spec: 004
- Context: Coordinates, IP and browser of attendances are personal data. The setting
  `hpe_location_retention_days` (default 180, 0 = keep) triggers a daily clearing of older values
  (`docs/security-model.md`). The period the company wants, and the legal basis under Egyptian
  data protection law (Law 151 of 2020) are unknown.
- Options: A) keep forever (default 0); B) 90 days; C) 180 days; D) 365 days.
- Default chosen: C, by the maintainer on 2026-12-30 (spec 019, decision 39). The legal basis is still open.
- Blocking: no.
- Resolve when: the company and its legal advisor decide, before the pilot.

## G-GEN-010: Levels 4 and 5 specification
- Spec: roadmap
- Context: Level 4 (Enterprise: payslips, documents, sign, optional bridge to the Approvals app)
  and level 5 (install on phone, automatic check-in, forgotten check-out safeguard,
  notifications) are only an outline in `docs/roadmap.md`. They need Odoo.sh or an Enterprise
  environment (G-GEN-002), HTTPS, and for automatic check-in a privacy and legal design.
- Options: A) specify after release 1.2 and the answer to G-GEN-002; B) specify level 5 only;
  C) never.
- Default chosen in the docs: A. The brief gets an update first; levels 1-3 never depend on them.
- Blocking: no.
- Resolve when: release 1.2 is done and G-GEN-002 is answered.

## G-GEN-011: Odoo source commit cited in the brief
- Spec: all
- Context: All documents must cite the same Odoo 19.0 Community commit. An earlier draft of the
  brief cited the `odoo-real-estate-eg` repository commit by mistake.
- Options: A) correct every document to the Odoo clone commit; B) keep and explain.
- Default chosen in the docs: A. The brief, `docs/odoo19-reference.md` and every `research.md`
  now cite `64caf95d` (verified with `git -C odoo-src/odoo log -1`, branch `19.0`). Line numbers
  may move on a newer commit of branch `19.0`; names do not.
- Blocking: no.
- Status: resolved (2026-12-09)
- Decision: the single commit `64caf95d` is cited everywhere.
- Resolve when: resolved.

## G-GEN-012: Node.js and `rtlcss` in WSL
- Spec: 001, 006
- Context: Odoo builds the Arabic (RTL) CSS with `rtlcss`. Node.js is not installed in the WSL
  distribution (only the Windows `npm` is on the `PATH`, which must not be used from WSL).
  Installing Node.js in WSL needs the author's approval; Windows may also have Node for other
  projects, which is a WSL versus Windows decision.
- Options: A) install Node.js in WSL (for example through `nvm` or the distribution package) and
  run `make rtlcss`; B) skip: Arabic pages then lack RTL-specific CSS, tests still pass.
- Default chosen in the docs: B until the author approves A. Templates use logical classes so most
  of the layout is already RTL-safe.
- Blocking: no.
- Status: resolved (2026-12-16)
- Decision: A. Node.js 22.23.5 and `rtlcss` 4.4.0 were found installed in WSL, under
  `~/.local/node/bin`. The RTL look in Odoo itself is still to be checked in spec 006.

## G-GEN-013: `hr_homeworking` per-weekday locations
- Spec: 004
- Context: `hr_homeworking` is auto-installed with `hr` in Odoo 19 and adds per-weekday work
  locations on the employee. The geofence of level 1 uses `work_location_id` plus
  `hpe_extra_work_location_ids` only.
- Options: A) ignore `hr_homeworking`; B) also allow today's weekday location.
- Default chosen in the docs: A.
- Blocking: no.
- Resolve when: a company uses per-weekday locations.

## G-GEN-014: Dashboard cards of level 1 (no documents counter)
- Spec: 006
- Context: The design mockup shows a "documents" counter, which needs the Enterprise Documents
  app (level 4).
- Options: A) three cards at level 1 and "Assets in custody" from level 2; B) a placeholder card.
- Default chosen in the docs: A. Since 2026-12-27 level 2 adds no card either (G-GEN-018).
- Blocking: no.
- Resolve when: level 4.

## G-GEN-015: Contact data on the My Department page
- Spec: 003
- Context: The page shows department name, manager name, colleagues' names and job titles. Work
  email and phone of colleagues might be wanted but are personal data.
- Options: A) names and job titles only; B) plus work email and work phone; C) a company setting.
- Default chosen in the docs: A.
- Blocking: no.
- Resolve when: the company asks.

## G-GEN-016: Forgotten check-out safeguard beyond native auto check-out
- Spec: 004; roadmap level 5
- Context: Odoo 19 has `res.company.auto_check_out` and a cron closing open attendances. The
  idea goes further (asks the employee after N hours, closes at the deadline, never crosses local
  midnight). Level 1 documents the native feature only.
- Options: A) native only; B) build such a safeguard in a later level.
- Default chosen in the docs: A.
- Blocking: no.
- Resolve when: level 5 is specified.

## G-GEN-017: Local mail catcher
- Spec: 001
- Context: No outgoing mail server is configured on `hrp_dev`/`hrp_demo`; mails stay in the queue
  (Settings > Technical > Emails). A catcher such as MailHog would render them, but installing
  it needs the author's approval and a WSL or Windows decision.
- Options: A) read the queue in Odoo; B) install a mail catcher in WSL; C) on Windows.
- Default chosen in the docs: A.
- Blocking: no.
- Resolve when: the author wants to see rendered emails.

## G-GEN-018: Place of the attendance card when level 2 adds a fourth card
- Spec: 010
- Context: In level 1 attendance is the third card, so it takes the full row on phones, as the
  maintainer asked on 2026-12-17. Level 2 adds "Assets in custody": with four cards every card is
  half a row and attendance loses its wide place.
- Options: A) four equal cards, two per row; B) attendance always takes the full row and the others
  share the rest; C) no card for assets, only the count on the "My Assets" tile.
- Status: resolved (2026-12-27)
- Decision: C, by the maintainer. "My Assets" shows the count as its badge, there is no card, and level 1 is
  not affected. The mockup page "Level 2 dashboard (plan)" follows it. In level 3 the card "Requests to correct" (spec
  015) is a fourth card on the days it appears.
- Blocking: no.

## G-GEN-019: The Apps Store rule on portal users and HR content
- Spec: all; roadmap M2-M4
- Context: Odoo's vendor guidelines (https://apps.odoo.com/apps/vendor-guidelines, read 2026-12-29) say that an app
  "should not alter the separation between portal and internal functionalities" and give HR content as an example of what a
  portal user cannot modify, as a part of not breaking the Enterprise Subscription Agreement. This suite lets portal users
  create attendances and time off. They also refuse a clone of an Enterprise module, which matters for the approval
  engine of level 3. Several apps of the same kind are listed for 19.0, so the rule is not always applied.
- Options: A) ask Odoo (apps support) before the first publication; B) publish and accept that the app may be removed;
  C) publish on GitHub only.
- Default chosen in the docs: A, and C until there is an answer.
- Blocking: yes for the Apps Store; no for development or GitHub.
- Resolve when: before release 1.0 is sent to the Apps Store.
