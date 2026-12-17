#!/bin/sh
# Tests of scripts/check_odoo_log.sh. Run: bash scripts/tests/test_check_odoo_log.sh
set -u

here=$(dirname "$0")
check="$here/../check_odoo_log.sh"
failed=0

# expect <name> <exit code> <text the output must hold> <checker arguments...>
expect() {
    name="$1"
    code="$2"
    text="$3"
    shift 3
    output=$(sh "$check" "$@" 2>&1)
    got=$?
    if [ "$got" -ne "$code" ] || ! printf '%s\n' "$output" | grep -qF -- "$text"; then
        echo "FAIL $name: exit $got, output:"
        printf '%s\n' "$output"
        failed=1
    else
        echo "ok   $name"
    fi
}

expect "clean log passes" 0 "OK - clean log, tests ran: hr_portal_eg" \
    "$here/log_clean.txt" hr_portal_eg
expect "warning log fails with the line" 1 "sample warning line" \
    "$here/log_warning.txt" hr_portal_eg
expect "addon without tests fails" 1 "no hr_portal_eg test ran" \
    "$here/log_no_tests.txt" hr_portal_eg
expect "--no-tests accepts it" 0 "OK - clean log" \
    "$here/log_no_tests.txt" --no-tests
expect "--no-tests still fails on a warning" 1 "sample warning line" \
    "$here/log_warning.txt" --no-tests
expect "--no-tests allows the 0 tests warning" 0 "OK - clean log" \
    "$here/log_zero_tests.txt" --no-tests
expect "0 tests warning fails when tests are expected" 1 "of 0 tests" \
    "$here/log_zero_tests.txt" hr_portal_eg
expect "missing log file" 2 "log file not found" "$here/absent.txt" --no-tests
expect "missing addon list" 2 "usage:" "$here/log_clean.txt"

exit "$failed"
