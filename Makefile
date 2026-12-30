# Developer shortcuts. GNU make on Linux or WSL2; run from the repo root.
# bash + pipefail so `odoo ... | tee log` still fails when Odoo fails.
SHELL := /bin/bash
.SHELLFLAGS := -o pipefail -ec

# Odoo turns its CSS right-to-left (Arabic) with the external rtlcss program, found
# on PATH. `make rtlcss` (part of `make setup`) installs it in .tools/ if it is
# missing; this puts it on PATH for every target.
RTLCSS_BIN := $(CURDIR)/.tools/node_modules/.bin
export PATH := $(RTLCSS_BIN):$(PATH)

PYTHON   := venv/bin/python
ODOO_BIN := $(PYTHON) odoo-src/odoo/odoo-bin
ODOO     := $(ODOO_BIN) -c odoo.conf

ADDONS := hr_portal_eg hr_portal_eg_attendance hr_portal_eg_leave hr_portal_eg_suite
# ADDON=<name> narrows test and coverage to one addon (Odoo installs its dependencies)
ADDON    ?=
SELECTED := $(if $(ADDON),$(ADDON),$(ADDONS))
empty :=
space := $(empty) $(empty)
comma := ,
MODULES     := $(subst $(space),$(comma),$(strip $(SELECTED)))
ALL_MODULES := $(subst $(space),$(comma),$(ADDONS))
TEST_TAGS   ?= $(subst $(space),$(comma),$(strip $(addprefix /,$(SELECTED))))
# The log checker demands a test from every selected addon that has test files
TESTED     = $(strip $(foreach a,$(SELECTED),$(if $(wildcard $(a)/tests/test_*.py),$(a))))
ALL_TESTED = $(strip $(foreach a,$(ADDONS),$(if $(wildcard $(a)/tests/test_*.py),$(a))))
CHECK_ARGS = $(if $(TESTED),$(TESTED),--no-tests)
# The report and its 90 % limit count the selected addons only (gap G-L1-122)
COVERED    = $(subst $(space),$(comma),$(strip $(addsuffix /*,$(SELECTED))))

DB       ?= hrp_dev
TEST_DB  ?= hrp_test
TEST_LOG := odoo-test.log
DEMO_DB  ?= hrp_demo
DEMO_LOG := odoo-demo.log
# make i18n: a throw-away database, and a copy of each ar.po as it was before the export
I18N_DB  ?= hrp_i18n
I18N_LOG := odoo-i18n.log
I18N_OLD := .tools/i18n
ARGS     ?=
CI_COMPOSE  := docker compose -f docker/docker-compose.ci.yml
CI_LOG      := odoo-ci.log
CI_DEMO_LOG := odoo-ci-demo.log
# Connection from odoo.conf, so dropdb logs in as Odoo does (password: ~/.pgpass)
conf    = $(shell sed -n 's/^$(1) *= *//p' odoo.conf 2>/dev/null)
DROPDB  = dropdb -w -h $(call conf,db_host) -p $(call conf,db_port) -U $(call conf,db_user) --if-exists --force

.PHONY: help setup rtlcss run test test-ci demo demo-ci demo-test coverage i18n reinstall-check shell lint release-apps

help: ## List targets
	@grep -E '^[a-z0-9-]+:.*## ' $(MAKEFILE_LIST) | awk -F':.*## ' '{printf "  make %-16s %s\n", $$1, $$2}'

rtlcss: ## Install rtlcss in .tools/ if missing (Odoo needs it for Arabic CSS)
	@rtlcss --version > /dev/null 2>&1 || { \
		npm=$$(command -v npm); \
		case "$$npm" in \
			""|/mnt/*) \
				echo "WARNING: no Linux npm found (a Windows npm under /mnt does not work here)."; \
				echo "         Install Node.js inside Linux/WSL, then run make rtlcss."; \
				echo "         Without rtlcss, Arabic pages are shown left to right." ;; \
			*) npm install --prefix .tools rtlcss ;; \
		esac; }

setup: rtlcss ## Clone Odoo 19, create venv, install requirements, odoo.conf and git hook
	[ -d odoo-src/odoo ] || git clone --depth 1 --branch 19.0 https://github.com/odoo/odoo.git odoo-src/odoo
	[ -d venv ] || python3 -m venv venv
	venv/bin/pip install -r odoo-src/odoo/requirements.txt -r requirements-dev.txt
	[ -f odoo.conf ] || { cp odoo.conf.example odoo.conf; chmod 600 odoo.conf; echo "odoo.conf created: set admin_passwd in it"; }
	venv/bin/pre-commit install
	@echo "Setup done."

run: ## Start Odoo on database $(DB), port 8020 (extra options: ARGS="...")
	@rtlcss --version > /dev/null 2>&1 || echo "WARNING: rtlcss not found (make rtlcss): Arabic pages will be left to right."
	$(ODOO) -d $(DB) --dev=xml $(ARGS)

test: ## Fresh $(TEST_DB), install the addons, run their tests, check the log
	$(DROPDB) $(TEST_DB)
	@echo "Installing $(MODULES) in a fresh $(TEST_DB) and running its tests (full log: $(TEST_LOG)) ..."
	@status=0; $(ODOO) -d $(TEST_DB) -i $(MODULES) --test-tags $(TEST_TAGS) --stop-after-init $(ARGS) > $(TEST_LOG) 2>&1 || status=$$?; \
	grep -E 'odoo\.tests\.result|post-tests in' $(TEST_LOG) | tail -n 2 || true; \
	scripts/check_odoo_log.sh $(TEST_LOG) $(CHECK_ARGS) && exit $$status

# Not --load-language: it skips the names that Odoo translates (departments, jobs, contract types).
demo: ## Fresh $(DEMO_DB) with demo data and Arabic loaded, then check the log
	$(DROPDB) $(DEMO_DB)
	@echo "Installing $(ALL_MODULES) with demo data in a fresh $(DEMO_DB) (full log: $(DEMO_LOG)) ..."
	@status=0; $(ODOO) -d $(DEMO_DB) -i $(ALL_MODULES) --with-demo --stop-after-init $(ARGS) > $(DEMO_LOG) 2>&1 || status=$$?; \
	if [ $$status -eq 0 ]; then \
		echo "Loading Arabic ..."; \
		$(ODOO_BIN) i18n loadlang -c odoo.conf -d $(DEMO_DB) -l ar >> $(DEMO_LOG) 2>&1 || status=$$?; \
	fi; \
	scripts/check_odoo_log.sh $(DEMO_LOG) --no-tests && exit $$status

coverage: ## Same as make test, measured by coverage.py (.coveragerc), with a report (ADDON=<addon>: that addon only)
	$(DROPDB) $(TEST_DB)
	@echo "Running the tests under coverage (full log: $(TEST_LOG)) ..."
	@status=0; venv/bin/coverage run odoo-src/odoo/odoo-bin -c odoo.conf -d $(TEST_DB) -i $(MODULES) --test-tags $(TEST_TAGS) --stop-after-init $(ARGS) > $(TEST_LOG) 2>&1 || status=$$?; \
	grep -E 'odoo\.tests\.result' $(TEST_LOG) | tail -n 1 || true; \
	scripts/check_odoo_log.sh $(TEST_LOG) $(CHECK_ARGS) && venv/bin/coverage report --include='$(COVERED)' && exit $$status

test-ci: ## Same test run as GitHub CI: Postgres + official Odoo 19 image in Docker
	@echo "Running the tests in Docker (full log: $(CI_LOG)) ..."
	@status=0; $(CI_COMPOSE) run --build --rm odoo > $(CI_LOG) 2>&1 || status=$$?; \
	$(CI_COMPOSE) down -v --remove-orphans > /dev/null 2>&1 || true; \
	grep -E 'odoo\.tests\.result|post-tests in' $(CI_LOG) | tail -n 2 || true; \
	scripts/check_odoo_log.sh $(CI_LOG) $(CHECK_ARGS) && exit $$status

# The demo data tests of the three addons: they are skipped where demo data is not loaded
DEMO_TEST := /hr_portal_eg:TestDemoData,/hr_portal_eg:TestArabicDemo,/hr_portal_eg:TestProfileDemo,/hr_portal_eg_attendance:TestAttendanceDemo,/hr_portal_eg_attendance:TestPersonaDashboards,/hr_portal_eg_attendance:TestArabicPersonaPages,/hr_portal_eg_leave:TestTimeOffDemo

demo-ci: ## Same as make demo, in the CI Docker image, plus the demo data tests
	@echo "Installing with demo data in Docker (full log: $(CI_DEMO_LOG)) ..."
	@status=0; $(CI_COMPOSE) run --build --rm odoo odoo --database=$(DEMO_DB) \
		--init=$(ALL_MODULES) --with-demo --test-tags=$(DEMO_TEST) --stop-after-init --http-interface=127.0.0.1 \
		> $(CI_DEMO_LOG) 2>&1 || status=$$?; \
	$(CI_COMPOSE) down -v --remove-orphans > /dev/null 2>&1 || true; \
	scripts/check_odoo_log.sh $(CI_DEMO_LOG) $(ALL_TESTED) && exit $$status

# On $(TEST_DB), not $(DEMO_DB): that one keeps the Arabic language for the quickstart.
demo-test: ## Same as make demo-ci without Docker: demo data and its tests on a fresh $(TEST_DB)
	$(DROPDB) $(TEST_DB)
	@echo "Installing with demo data in a fresh $(TEST_DB) and testing it (full log: $(TEST_LOG)) ..."
	@status=0; $(ODOO) -d $(TEST_DB) -i $(ALL_MODULES) --with-demo --test-tags $(DEMO_TEST) --stop-after-init $(ARGS) > $(TEST_LOG) 2>&1 || status=$$?; \
	grep -E 'odoo\.tests\.result' $(TEST_LOG) | tail -n 1 || true; \
	scripts/check_odoo_log.sh $(TEST_LOG) $(ALL_TESTED) && exit $$status

# No demo data: its names must not enter the catalogs. "i18n" is an odoo-bin subcommand
# too, and the module names stand before -l, which takes every word after it.
i18n: SELECTED := $(filter-out hr_portal_eg_suite,$(SELECTED))
i18n: ## Export the .pot and ar.po of ADDON (default: the three with texts)
	$(DROPDB) $(I18N_DB)
	@mkdir -p $(I18N_OLD); for addon in $(SELECTED); do \
		if [ -f $$addon/i18n/ar.po ]; then cp $$addon/i18n/ar.po $(I18N_OLD)/$$addon.po; fi; \
	done
	@echo "Installing $(ALL_MODULES) in a fresh $(I18N_DB) (full log: $(I18N_LOG)) ..."
	@status=0; { $(ODOO) -d $(I18N_DB) -i $(ALL_MODULES) --stop-after-init $(ARGS) && \
		$(ODOO_BIN) i18n loadlang -c odoo.conf -d $(I18N_DB) -l ar && \
		$(ODOO_BIN) i18n export -c odoo.conf -d $(I18N_DB) $(SELECTED) -l pot ar; \
	} > $(I18N_LOG) 2>&1 || status=$$?; \
	scripts/check_odoo_log.sh $(I18N_LOG) --no-tests && exit $$status
	@for addon in $(SELECTED); do \
		for file in $$addon.pot ar.po; do \
			[ -s $$addon/i18n/$$file ] || { echo "make i18n: $$addon/i18n/$$file is missing"; exit 1; }; \
		done; \
		$(PYTHON) scripts/finish_po.py $$addon/i18n/ar.po $(I18N_OLD)/$$addon.po; \
	done
	@$(DROPDB) $(I18N_DB)

reinstall-check: ## Install, uninstall and install again in a throw-away database: clean logs, nothing left
	ADDONS="$(ADDONS)" scripts/check_reinstall.sh

# "shell" is an odoo-bin subcommand: it must come before -c, so $(ODOO) is not used here.
shell: ## Odoo Python shell on database $(DB)
	$(ODOO_BIN) shell -c odoo.conf -d $(DB) $(ARGS)

lint: ## Run every pre-commit check on all files
	venv/bin/pre-commit run --all-files

release-apps: ## Rebuild and push the 19.0 branch the Odoo Apps store reads (DRY_RUN=1 to only build)
	scripts/release_apps.sh
