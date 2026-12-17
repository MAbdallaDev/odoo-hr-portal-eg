# Quickstart: Project foundation

Run in WSL Ubuntu from the repository root. Nothing here installs system packages.

1. `make setup` - clones Odoo 19 (read only dependency) into `odoo-src/` and creates `venv` with `requirements-dev.txt`.
   Expected: ends with "Setup done." Check `~/.pgpass` has the password of role `odoo19_hr_portal`.
2. `make lint` - expected: every pre-commit hook "Passed".
3. `make test` - installs the three addons in `hrp_test` and runs tests. Expected: log checker prints "OK", exit 0.
4. `make test ADDON=hr_portal_eg TEST_TAGS=hpe_security` - expected: only security-tagged tests run (today that is 53 tests: every test class except the demo data tests carries `hpe_security`).
5. `make demo` - creates `hrp_demo` with demo data and Arabic. Expected: clean log.
6. `make run DB=hrp_demo` - open `http://localhost:8020` (plain `make run` uses the empty database `hrp_dev`).
7. Log in as `mona` / `demo`, open `/my/ess`: you see "Employee Self-Service", the breadcrumb Home > Employee Self-Service, your name with job, department and company, and the empty-state card "Nothing here yet."
8. Log in as `sara.customer` / `demo`, open `/my/ess`: you land on `/my` with the message "Your account does not have access to Employee Self-Service. Please contact HR."
9. Log in as `omar` / `demo` (no portal access): same message as step 8.
10. Open `/my?hpe_notice=<script>` : no message and no script is echoed.
11. Backend, as `admin`: Settings > Users & Companies > Groups, search "Portal": three groups exist; `Portal Officer` implies Internal User and Human Resources / Officer.
12. `DRY_RUN=1 scripts/release_apps.sh` - lists three addons.
13. Mail: invitation mails are not sent in development (G-GEN-017); nothing in this spec sends mail.
