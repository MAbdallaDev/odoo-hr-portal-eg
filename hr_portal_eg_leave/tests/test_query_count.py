"""Query budget of the time off page (SC-006): it does not grow with the requests."""

import logging
from contextlib import contextmanager
from unittest.mock import patch

from odoo.sql_db import Cursor
from odoo.tests import tagged
from odoo.tools import SQL

from .common import HpeLeaveHttpCommon
from .test_time_off_controller import HpeTimeOffPageMixin

_logger = logging.getLogger(__name__)


@tagged("post_install", "-at_install")
class TestQueryCount(HpeTimeOffPageMixin, HpeLeaveHttpCommon):
    def _make_leaves(self, types, numbers):
        """One request per working day, over these types and three states."""
        for number in numbers:
            week, day = divmod(number, 5)
            self._hpe_make_leave(
                self.employee_a,
                types[number % len(types)],
                self._hpe_day(day, weeks=week + 1),
                self._hpe_day(day, weeks=week + 1),
                state=("confirm", "validate", "refuse")[number % 3],
            )

    @contextmanager
    def _recorded_queries(self):
        """Yield the list that receives the text of every statement."""
        texts = []
        original = Cursor.execute

        def execute(cursor, query, params=None, log_exceptions=None):
            texts.append(query.code if isinstance(query, SQL) else query)
            return original(cursor, query, params, log_exceptions)

        with patch.object(Cursor, "execute", execute):
            yield texts

    def _page_queries(self, rows):
        """Count the queries of the page, with the caches of the records empty."""
        self._tree()  # warm up: templates and the caches a new request empties
        self.env.flush_all()
        self.env.invalidate_all()
        before = self.cr.sql_log_count
        tree = self._tree()
        count = self.cr.sql_log_count - before
        self.assertEqual(
            len(tree.xpath("//table[@id='hpe_time_off_table']/tbody/tr")), rows
        )
        return count

    def _assert_no_growth(self, types, few):
        """The page costs the same with `few` requests and with 20 of these types."""
        self._make_leaves(types, range(few))
        self._hpe_login("hpe_emp_a")
        before = self._page_queries(few)
        self._make_leaves(types, range(few, 20))
        after = self._page_queries(20)
        _logger.info(
            "HPE_TIME_OFF_QUERY_COUNT %s requests: %s, 20: %s", few, before, after
        )
        self.assertEqual(after, before)

    def test_list_query_count_does_not_grow(self):
        self._assert_no_growth((self.type_free, self.type_half), 1)

    def test_query_count_with_an_allocation(self):
        # Odoo reads the leaves of a type with an allocation for its balance. That is
        # one more query for all of them, so both counts start with one of each type.
        self._assert_no_growth((self.type_paid, self.type_free, self.type_half), 3)

    def test_page_values_two_queries_for_rows(self):
        """Search, read and count: the rows need no other query on hr.leave."""
        self._make_leaves((self.type_paid, self.type_free), range(20))
        employee = self.employee_a.with_user(self.user_a)

        def no_types(employee, used_up=False):
            # Odoo reads leaves for the balance of each type: they are not the rows.
            return employee.env["hr.leave.type"]

        self.env.flush_all()
        self.env.invalidate_all()
        with (
            patch.object(
                self.registry["hr.employee"], "_hpe_offered_leave_types", no_types
            ),
            self._recorded_queries() as queries,
        ):
            values = employee._hpe_time_off_page_values()
        self.assertEqual(len(values["rows"]), 20)
        on_leaves = [query for query in queries if 'FROM "hr_leave"' in query]
        self.assertTrue(on_leaves)
        self.assertLessEqual(len(on_leaves), 3, on_leaves)
