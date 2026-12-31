from unittest.mock import patch

from lxml import html

from odoo import Command
from odoo.tests import new_test_user, tagged

from .common_access import HpeAccessCommon, HpeAccessHttpCommon

# Regression guard only (G-L1-089 owns the real budget). With 3 cards and 5 tiles:
# about 13 queries on a warm request, 75-78 on the first request of a worker (cache
# fill, paid once). The test below measures the warm request.
HPE_SHELL_MAX_QUERIES = 20


def _has_class(tag, class_name, prefix="//"):
    return (
        f"{prefix}{tag}[contains(concat(' ', normalize-space(@class), ' '), "
        f"' {class_name} ')]"
    )


@tagged("post_install", "-at_install")
class TestDashboardItems(HpeAccessCommon):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls._hpe_setup_base()
        cls._hpe_access_setup()

    def _controller(self):
        from ..controllers.portal import HrPortal

        return HrPortal()

    def _items(self, cards, tiles, employee=None):
        employee = employee or self.employee_a
        model = type(self.env["hr.employee"])
        with (
            patch.object(model, "_hpe_dashboard_cards", return_value=cards),
            patch.object(model, "_hpe_service_tiles", return_value=tiles),
        ):
            return self._controller()._hpe_dashboard_items(employee)

    def test_sorted_by_sequence_then_key(self):
        cards = [
            {
                "key": "b",
                "sequence": 20,
                "title": "B",
                "value": "2",
                "url": "/my/ess/b",
            },
            {
                "key": "z",
                "sequence": 10,
                "title": "Z",
                "value": "1",
                "url": "/my/ess/z",
            },
            {
                "key": "a",
                "sequence": 10,
                "title": "A",
                "value": "1",
                "url": "/my/ess/a",
            },
        ]
        tiles = [
            {
                "key": "b",
                "sequence": 20,
                "title": "B",
                "url": "/my/ess/b",
                "icon": "fa-user",
            },
            {
                "key": "z",
                "sequence": 10,
                "title": "Z",
                "url": "/my/ess/z",
                "icon": "fa-clock-o",
            },
            {
                "key": "a",
                "sequence": 10,
                "title": "A",
                "url": "/my/ess/a",
                "icon": "fa-calendar",
            },
        ]

        result_cards, result_tiles = self._items(cards, tiles)

        self.assertEqual([card["key"] for card in result_cards], ["a", "z", "b"])
        self.assertEqual([tile["key"] for tile in result_tiles], ["a", "z", "b"])

    def test_bad_sequence_does_not_break_sorting(self):
        cards = [
            {
                "key": "b",
                "sequence": "high",
                "title": "B",
                "value": "1",
                "url": "/my/ess/b",
            },
            {"key": "a", "sequence": 5, "title": "A", "value": "1", "url": "/my/ess/a"},
        ]

        result_cards, _tiles = self._items(cards, [])

        self.assertEqual([card["key"] for card in result_cards], ["a", "b"])

    def test_external_url_dropped(self):
        bad_urls = [
            "https://evil.test",
            "//evil.test",
            "/web",
            "javascript:x",
            "/my/essfoo",
            "/my/ess/../web",
            "/my/ess/..",
            "/my/ess/..?x=1",
            "/my/ess/..#x",
            "/my/ess/.. ",
            "/my/ess/%2e%2e/web",
            "/my/ess/%2E%2E",
            "/my/ess/.%2e",
            "/my/ess\\..",
            "/my/ess/x\\..\\web",
            "/my/ess/a\tb",
            "/my/ess/x\n",
            None,
        ]
        tiles = [
            {
                "key": f"bad-{index}",
                "title": "Bad",
                "url": url,
                "icon": "fa-user",
            }
            for index, url in enumerate(bad_urls)
        ]
        tiles.append(
            {
                "key": "good",
                "title": "Good",
                "url": "/my/ess/profile",
                "icon": "fa-user",
            }
        )

        _cards, result = self._items([], tiles)

        self.assertEqual([tile["key"] for tile in result], ["good"])
        self.assertEqual(result[0]["url"], "/my/ess/profile")

    def test_bad_icon_defaults(self):
        tiles = [
            {
                "key": "bad",
                "title": "Bad Icon",
                "url": "/my/ess/bad",
                "icon": 'fa-x" onclick=alert(1)',
            },
            {
                "key": "missing",
                "title": "Missing Icon",
                "url": "/my/ess/missing",
            },
            {
                "key": "good",
                "title": "Good Icon",
                "url": "/my/ess/good",
                "icon": "fa-clock-o",
            },
        ]

        _cards, result = self._items([], tiles)

        by_key = {tile["key"]: tile for tile in result}
        self.assertEqual(by_key["bad"]["icon"], "fa-circle")
        self.assertEqual(by_key["missing"]["icon"], "fa-circle")
        self.assertEqual(by_key["good"]["icon"], "fa-clock-o")

    def test_missing_keys_use_defaults(self):
        tile = {"url": "/my/ess/one"}

        _cards, result = self._items([], [tile])

        self.assertEqual(len(result), 1)
        cleaned = result[0]
        self.assertEqual(cleaned["url"], "/my/ess/one")
        self.assertEqual(cleaned["icon"], "fa-circle")
        self.assertEqual(cleaned["title"], "")
        self.assertEqual(cleaned["sequence"], 100)
        self.assertIsNone(cleaned.get("badge"))
        self.assertEqual(tile, {"url": "/my/ess/one"})

    def test_empty_lists_return_empty_tuple_items(self):
        result = self._items([], [])

        self.assertEqual(result, ([], []))

    def test_returns_tuple_of_two_lists(self):
        card = {"key": "c", "title": "C", "value": "1", "url": "/my/ess/c"}
        tile = {"key": "t", "title": "T", "url": "/my/ess/t"}

        result = self._items([card], [tile])

        self.assertIsInstance(result, tuple)
        self.assertEqual(len(result), 2)
        self.assertIsInstance(result[0], list)
        self.assertIsInstance(result[1], list)
        self.assertEqual(result[0][0]["key"], "c")
        self.assertEqual(result[1][0]["key"], "t")


@tagged("post_install", "-at_install", "hpe_security")
class TestPortalShellSecurity(HpeAccessHttpCommon):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls._hpe_setup_base()
        cls._hpe_access_setup()

    NO_ACCESS = (
        "Your account does not have access to Employee Self-Service. Please contact HR."
    )

    def _get(self, url):
        return self.url_open(url, allow_redirects=False)

    def _internal_employee(self, login, flag):
        user = new_test_user(
            self.env,
            login=login,
            groups="base.group_user,hr_portal_eg.group_hpe_employee",
            company_id=self.company_a.id,
            company_ids=[Command.set(self.company_a.ids)],
        )
        employee = self._hpe_make_employee(
            f"Internal {login}",
            f"{login}@example.com",
            user_id=user.id,
            hpe_portal_enabled=flag,
        )
        return user, employee

    def test_anonymous_redirected_to_login(self):
        self.assertRedirectsToLogin("/my/ess")

    def test_customer_redirected_with_notice(self):
        self._hpe_login("hpe_customer")

        response = self._get("/my/ess")

        self.assertEqual(response.status_code, 303)
        self.assertEqual(response.headers["Location"], "/my?hpe_notice=no_access")
        followed = self._get("/my?hpe_notice=no_access")
        self.assertEqual(followed.status_code, 200)
        self.assertIn(self.NO_ACCESS, followed.text)
        page = html.fromstring(followed.text)
        self.assertFalse(page.xpath("//*[@id='portal_hpe_category']"))

    def test_internal_without_flag_redirected(self):
        user, _employee = self._internal_employee("hpe_int_noflag", False)
        self.authenticate(user.login, user.login + "x" * (8 - len(user.login)))

        response = self._get("/my/ess")

        self.assertEqual(response.status_code, 303)
        self.assertEqual(response.headers["Location"], "/my?hpe_notice=no_access")

    def test_internal_with_flag_ok(self):
        user, employee = self._internal_employee("hpe_int_ok", True)
        self.authenticate(user.login, user.login + "x" * (8 - len(user.login)))

        response = self._get("/my/ess")

        self.assertEqual(response.status_code, 200)
        self.assertIn(employee.name, response.text)

    def test_mid_session_revoke(self):
        self._hpe_login("hpe_emp_a")
        self.assertEqual(self._get("/my/ess").status_code, 200)

        self.employee_a.with_user(self.user_officer).action_hpe_revoke_portal_access()

        response = self._get("/my/ess")
        self.assertEqual(response.status_code, 303)
        self.assertEqual(response.headers["Location"], "/my?hpe_notice=no_access")
        home = self._get("/my")
        self.assertEqual(home.status_code, 200)
        self.assertNotIn('id="portal_hpe_category"', home.text)

        self.employee_a.with_user(self.user_officer)._hpe_grant_portal_access(
            send_invitation=False
        )
        self.assertEqual(self._get("/my/ess").status_code, 200)

    def test_archive_blocks_next_request(self):
        self._hpe_login("hpe_emp_a")
        self.assertEqual(self._get("/my/ess").status_code, 200)

        self.employee_a.action_archive()

        response = self._get("/my/ess")
        self.assertEqual(response.status_code, 303)
        self.assertEqual(response.headers["Location"], "/my?hpe_notice=no_access")

    def test_group_removed_blocks(self):
        self._hpe_login("hpe_emp_a")
        self.assertEqual(self._get("/my/ess").status_code, 200)
        group = self.env.ref("hr_portal_eg.group_hpe_employee")
        self.user_a.sudo().write({"group_ids": [Command.unlink(group.id)]})

        response = self._get("/my/ess")

        self.assertEqual(response.status_code, 303)
        self.assertEqual(response.headers["Location"], "/my?hpe_notice=no_access")

    def test_flag_cleared_blocks(self):
        self._hpe_login("hpe_emp_a")
        self.assertEqual(self._get("/my/ess").status_code, 200)
        self.employee_a.sudo().write({"hpe_portal_enabled": False})

        response = self._get("/my/ess")

        self.assertEqual(response.status_code, 303)
        self.assertEqual(response.headers["Location"], "/my?hpe_notice=no_access")

    def test_dashboard_isolation(self):
        self._hpe_login("hpe_emp_a")
        response_a = self._get("/my/ess")
        self.assertEqual(response_a.status_code, 200)
        self.assertIn(self.employee_a.name, response_a.text)
        self.assertNotIn(self.employee_b.name, response_a.text)
        self.assertNotIn(self.employee_c.name, response_a.text)

        self._hpe_login("hpe_emp_c")
        response_c = self._get("/my/ess")
        self.assertEqual(response_c.status_code, 200)
        self.assertIn(self.employee_c.name, response_c.text)
        self.assertNotIn(self.employee_a.name, response_c.text)
        self.assertNotIn(self.employee_b.name, response_c.text)

    def test_cache_header_no_store(self):
        self._hpe_login("hpe_emp_a")

        response = self._get("/my/ess")

        self.assertIn("no-store", response.headers.get("Cache-Control", ""))

    def test_shell_query_budget_with_three_cards_and_five_tiles(self):
        self._hpe_login("hpe_emp_a")
        cards = [
            {
                "key": f"card-{index}",
                "title": f"Card {index}",
                "value": str(index),
                "url": f"/my/ess/card-{index}",
            }
            for index in range(3)
        ]
        tiles = [
            {
                "key": f"tile-{index}",
                "title": f"Tile {index}",
                "url": f"/my/ess/tile-{index}",
                "icon": "fa-user",
            }
            for index in range(5)
        ]

        model = type(self.env["hr.employee"])
        with (
            patch.object(model, "_hpe_dashboard_cards", return_value=cards),
            patch.object(model, "_hpe_service_tiles", return_value=tiles),
        ):
            warmup = self._get("/my/ess")
        self.assertEqual(warmup.status_code, 200)

        with (
            patch.object(model, "_hpe_dashboard_cards", return_value=cards),
            patch.object(model, "_hpe_service_tiles", return_value=tiles),
            self.assertQueryCount(HPE_SHELL_MAX_QUERIES),
        ):
            response = self._get("/my/ess")

        self.assertEqual(response.status_code, 200)

    def test_post_not_allowed(self):
        self._hpe_login("hpe_emp_a")

        response = self._hpe_post("/my/ess", {})

        self.assertNotEqual(response.status_code, 200)


@tagged("post_install", "-at_install")
class TestPortalShell(HpeAccessHttpCommon):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls._hpe_setup_base()
        cls._hpe_access_setup()

    def _get(self, url):
        return self.url_open(url, allow_redirects=False)

    def _render(self, cards=None, tiles=None):
        model = type(self.env["hr.employee"])
        with (
            patch.object(model, "_hpe_dashboard_cards", return_value=cards or []),
            patch.object(model, "_hpe_service_tiles", return_value=tiles or []),
        ):
            response = self._get("/my/ess")
        self.assertEqual(response.status_code, 200)
        return html.fromstring(response.text), response

    def _tiles(self, page):
        return page.xpath(_has_class("a", "o_hpe_tile"))

    def test_welcome_values(self):
        department = self.env["hr.department"].create({"name": "HPE Welcome Dept"})
        self.employee_a.write(
            {"job_title": "HPE Welcome Job", "department_id": department.id}
        )
        self._hpe_login("hpe_emp_a")

        page, _response = self._render()

        welcome = page.xpath(_has_class("div", "o_hpe_welcome"))
        self.assertEqual(len(welcome), 1)
        text = " ".join(welcome[0].text_content().split())
        self.assertIn("Employee Self-Service", text)
        self.assertIn("Welcome", text)
        self.assertIn(self.employee_a.name, text)
        self.assertIn("HPE Welcome Job", text)
        self.assertIn("HPE Welcome Dept", text)
        self.assertIn(self.company_a.name, text)

    def test_company_in_its_own_line(self):
        """An English company name between Arabic words would look reversed."""
        department = self.env["hr.department"].create({"name": "HPE Welcome Dept"})
        cases = (
            ("HPE Welcome Job", department, "HPE Welcome Job · HPE Welcome Dept"),
            (False, department, "HPE Welcome Dept"),
            ("HPE Welcome Job", self.env["hr.department"], "HPE Welcome Job"),
            (False, self.env["hr.department"], None),
        )
        self._hpe_login("hpe_emp_a")
        for job, own_department, expected in cases:
            with self.subTest(expected=expected):
                self.employee_a.write(
                    {"job_title": job, "department_id": own_department.id}
                )

                page, _response = self._render()

                lines = page.xpath(_has_class("p", "o_hpe_welcome_job"))
                self.assertEqual(
                    [" ".join(line.text_content().split()) for line in lines],
                    [expected] if expected else [],
                )
                [company] = page.xpath(_has_class("p", "o_hpe_welcome_company"))
                self.assertEqual(company.text_content().strip(), self.company_a.name)
                self.assertEqual(len(company.xpath("./bdi")), 1)

    def test_tiles_order_and_links(self):
        self._hpe_login("hpe_emp_a")
        tiles = [
            {
                "key": "second",
                "sequence": 20,
                "title": "Second Tile",
                "url": "/my/ess/second",
                "icon": "fa-user",
            },
            {
                "key": "first",
                "sequence": 10,
                "title": "First Tile",
                "url": "/my/ess/first",
                "icon": "fa-clock-o",
            },
        ]

        page, _response = self._render(tiles=tiles)

        links = self._tiles(page)
        self.assertEqual(
            [link.get("href") for link in links],
            ["/my/ess/first", "/my/ess/second"],
        )
        self.assertEqual(
            [" ".join(link.text_content().split()) for link in links],
            ["First Tile", "Second Tile"],
        )

    def test_badge_only_when_truthy(self):
        self._hpe_login("hpe_emp_a")
        tiles = [
            {
                "key": "with",
                "title": "With Badge",
                "url": "/my/ess/with",
                "icon": "fa-user",
                "badge": 3,
            },
            {
                "key": "empty",
                "title": "Empty Badge",
                "url": "/my/ess/empty",
                "icon": "fa-user",
                "badge": "",
            },
            {
                "key": "missing",
                "title": "No Badge",
                "url": "/my/ess/missing",
                "icon": "fa-user",
            },
        ]

        page, _response = self._render(tiles=tiles)

        links = {link.get("href"): link for link in self._tiles(page)}
        badges = links["/my/ess/with"].xpath(_has_class("span", "badge", ".//"))
        self.assertEqual([badge.text_content().strip() for badge in badges], ["3"])
        self.assertFalse(
            links["/my/ess/empty"].xpath(_has_class("span", "badge", ".//"))
        )
        self.assertFalse(
            links["/my/ess/missing"].xpath(_has_class("span", "badge", ".//"))
        )

    def test_cards_two_per_row_and_tone_class(self):
        self._hpe_login("hpe_emp_a")
        cards = [
            {
                "key": "a",
                "sequence": 10,
                "title": "Leave Balance",
                "value": "19 days",
                "subtitle": "Available",
                "tone": "success",
                "url": "/my/ess/leave",
            },
            {
                "key": "b",
                "sequence": 20,
                "title": "Pending Requests",
                "value": "2",
                "tone": "warning",
                "url": "/my/ess/requests",
            },
        ]

        page, _response = self._render(cards=cards)

        containers = page.xpath(_has_class("div", "o_hpe_cards"))
        self.assertEqual(len(containers), 1)
        classes = set(containers[0].get("class", "").split())
        self.assertTrue({"o_hpe_cards", "row", "g-2"} <= classes)
        wrappers = containers[0].xpath("./div")
        self.assertEqual(len(wrappers), 2)
        for wrapper in wrappers:
            self.assertIn("col-6", wrapper.get("class", "").split())
        card_links = containers[0].xpath(_has_class("a", "o_hpe_card", ".//"))
        self.assertEqual(len(card_links), 2)
        first_classes = set(card_links[0].get("class", "").split())
        self.assertTrue({"o_hpe_card", "o_hpe_card_success"} <= first_classes)
        second_classes = set(card_links[1].get("class", "").split())
        self.assertTrue({"o_hpe_card", "o_hpe_card_warning"} <= second_classes)
        first_text = " ".join(card_links[0].text_content().split())
        for expected in ("Leave Balance", "19 days", "Available"):
            self.assertIn(expected, first_text)
        second_text = " ".join(card_links[1].text_content().split())
        for expected in ("Pending Requests", "2"):
            self.assertIn(expected, second_text)

    def test_no_card_container_without_cards(self):
        self._hpe_login("hpe_emp_a")

        page, _response = self._render()

        self.assertFalse(page.xpath(_has_class("div", "o_hpe_cards")))

    def test_empty_state_texts(self):
        self._hpe_login("hpe_emp_a")

        page, _response = self._render()

        empty = page.xpath(_has_class("div", "o_hpe_empty"))
        self.assertEqual(len(empty), 1)
        text = " ".join(empty[0].text_content().split())
        self.assertIn("Nothing to show yet", text)
        self.assertIn("No services are available for you yet. Please contact HR.", text)
        self.assertTrue(empty[0].xpath(".//i[contains(@class, 'fa-info-circle')]"))

    def test_title_html_escaped(self):
        title = '<script>alert("x")</script>'
        self._hpe_login("hpe_emp_a")

        page, response = self._render(
            tiles=[
                {
                    "key": "escaped",
                    "title": title,
                    "url": "/my/ess/escaped",
                    "icon": "fa-user",
                }
            ]
        )

        self.assertNotIn(title, response.text)
        self.assertIn("&lt;script&gt;alert", response.text)
        self.assertEqual(
            " ".join(self._tiles(page)[0].text_content().split()),
            title,
        )

    def test_company_b_header(self):
        self._hpe_login("hpe_emp_c")

        page, _response = self._render()

        welcome = page.xpath(_has_class("div", "o_hpe_welcome"))
        text = " ".join(welcome[0].text_content().split())
        self.assertIn(self.employee_c.name, text)
        self.assertIn(self.company_b.name, text)
        self.assertNotIn(self.employee_a.name, text)
        self.assertNotIn(self.company_a.name, text)

    def test_assets_compile(self):
        self._hpe_login("hpe_emp_a")

        response = self._get("/my/ess")
        self.assertEqual(response.status_code, 200)
        bundle = self.env["ir.qweb"]._get_asset_bundle("web.assets_frontend")
        css = bundle.css()
        self.assertTrue(css)


@tagged("post_install", "-at_install")
class TestPortalNav(HpeAccessHttpCommon):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls._hpe_setup_base()
        cls._hpe_access_setup()

    def _get(self, url):
        return self.url_open(url, allow_redirects=False)

    def _tiles(self):
        return [
            {
                "key": "a",
                "sequence": 20,
                "title": "Alpha",
                "url": "/my/ess/alpha",
                "icon": "fa-user",
            },
            {
                "key": "b",
                "sequence": 10,
                "title": "Beta",
                "url": "/my/ess/beta",
                "icon": "fa-clock-o",
            },
            {
                "key": "c",
                "sequence": 10,
                "title": "Gamma",
                "url": "/my/ess/gamma",
                "icon": "fa-calendar",
            },
        ]

    def _stub_view(self):
        return self.env["ir.ui.view"].create(
            {
                "name": "HPE Portal Nav Stub",
                "key": "hr_portal_eg.portal_hpe_test_stub",
                "type": "qweb",
                "arch": (
                    '<t t-call="hr_portal_eg.portal_hpe_layout">'
                    '<div id="hpe_stub">Stub page</div>'
                    "</t>"
                ),
            }
        )

    def _render_stub(self, tiles):
        from ..controllers.portal import HrPortal

        self._stub_view()
        original_render = HrPortal._hpe_render

        def _render_with_stub(controller, template, values, page_key):
            return original_render(
                controller, "hr_portal_eg.portal_hpe_test_stub", values, "b"
            )

        model = type(self.env["hr.employee"])
        with (
            patch.object(HrPortal, "_hpe_render", _render_with_stub),
            patch.object(model, "_hpe_service_tiles", return_value=tiles),
        ):
            return self._get("/my/ess")

    def _nav_links(self, page):
        return page.xpath(_has_class("a", "o_hpe_nav_link"))

    def test_nav_matches_grid_and_marks_active(self):
        self._hpe_login("hpe_emp_a")
        model = type(self.env["hr.employee"])
        with patch.object(model, "_hpe_service_tiles", return_value=self._tiles()):
            grid_response = self._get("/my/ess")
        self.assertEqual(grid_response.status_code, 200)
        grid_page = html.fromstring(grid_response.text)
        grid_links = grid_page.xpath(_has_class("a", "o_hpe_tile"))
        grid_hrefs = [link.get("href") for link in grid_links]

        stub_response = self._render_stub(self._tiles())

        self.assertEqual(stub_response.status_code, 200)
        stub_page = html.fromstring(stub_response.text)
        self.assertTrue(stub_page.xpath("//*[@id='hpe_stub']"))
        nav_links = self._nav_links(stub_page)
        self.assertEqual([link.get("href") for link in nav_links], grid_hrefs)
        self.assertEqual(
            grid_hrefs,
            ["/my/ess/beta", "/my/ess/gamma", "/my/ess/alpha"],
        )
        active = [
            link.get("href")
            for link in nav_links
            if "active" in link.get("class", "").split()
        ]
        self.assertEqual(active, ["/my/ess/beta"])

    def test_dashboard_shows_no_nav(self):
        self._hpe_login("hpe_emp_a")
        model = type(self.env["hr.employee"])
        with patch.object(model, "_hpe_service_tiles", return_value=self._tiles()):
            response = self._get("/my/ess")
        self.assertEqual(response.status_code, 200)
        page = html.fromstring(response.text)
        self.assertFalse(page.xpath(_has_class("*", "o_hpe_nav")))

    def test_nav_hidden_when_no_tiles(self):
        self._hpe_login("hpe_emp_a")

        response = self._render_stub([])

        self.assertEqual(response.status_code, 200)
        page = html.fromstring(response.text)
        self.assertTrue(page.xpath("//*[@id='hpe_stub']"))
        self.assertFalse(page.xpath(_has_class("*", "o_hpe_nav")))

    def test_render_nav_tiles_are_cleaned(self):
        self._hpe_login("hpe_emp_a")
        tiles = [
            {
                "key": "external",
                "title": "External",
                "url": "https://evil.test",
                "icon": "fa-user",
            },
            {
                "key": "bad-icon",
                "sequence": 10,
                "title": "Bad Icon",
                "url": "/my/ess/bad-icon",
                "icon": 'fa-x" onclick=alert(1)',
            },
            {
                "key": "good",
                "sequence": 20,
                "title": "Good",
                "url": "/my/ess/good",
                "icon": "fa-user",
            },
        ]

        response = self._render_stub(tiles)

        self.assertEqual(response.status_code, 200)
        page = html.fromstring(response.text)
        nav_links = self._nav_links(page)
        self.assertEqual(
            [link.get("href") for link in nav_links],
            ["/my/ess/bad-icon", "/my/ess/good"],
        )
        bad_icon = nav_links[0].xpath(".//i")
        self.assertIn("fa-circle", bad_icon[0].get("class", "").split())
        good_icon = nav_links[1].xpath(".//i")
        self.assertIn("fa-user", good_icon[0].get("class", "").split())

    def test_header_photo_on_our_pages(self):
        self._hpe_login("hpe_emp_a")

        response = self._get("/my/ess")

        self.assertEqual(response.status_code, 200)
        page = html.fromstring(response.text)
        avatars = page.xpath(_has_class("img", "rounded-circle", "//header//"))
        self.assertEqual(len(avatars), 1)

    def test_header_unchanged_elsewhere(self):
        self._hpe_login("hpe_customer")

        response = self._get("/my")

        self.assertEqual(response.status_code, 200)
        page = html.fromstring(response.text)
        self.assertFalse(page.xpath(_has_class("img", "rounded-circle", "//header//")))


@tagged("post_install", "-at_install", "hpe_security")
class TestMyHomeEntry(HpeAccessHttpCommon):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls._hpe_setup_base()
        cls._hpe_access_setup()

    NO_ACCESS = (
        "Your account does not have access to Employee Self-Service. Please contact HR."
    )

    def _get(self, url):
        return self.url_open(url, allow_redirects=False)

    def _card(self, page):
        return page.xpath("//*[@id='portal_hpe_category']")

    def test_card_for_employee(self):
        self._hpe_login("hpe_emp_a")

        response = self._get("/my")

        self.assertEqual(response.status_code, 200)
        page = html.fromstring(response.text)
        cards = self._card(page)
        self.assertEqual(len(cards), 1)
        anchor = cards[0].xpath(".//a[@href='/my/ess']")
        self.assertEqual(len(anchor), 1)
        self.assertEqual(anchor[0].get("title"), "Employee Self-Service")
        self.assertIn("Employee Self-Service", anchor[0].text_content())

    def test_no_card_for_customer(self):
        self._hpe_login("hpe_customer")

        page = html.fromstring(self._get("/my").text)

        self.assertFalse(self._card(page))

    def test_no_card_for_internal_without_flag(self):
        user = new_test_user(
            self.env,
            login="hpe_home_int_noflag",
            groups="base.group_user,hr_portal_eg.group_hpe_employee",
            company_id=self.company_a.id,
            company_ids=[Command.set(self.company_a.ids)],
        )
        self._hpe_make_employee(
            "Home Internal No Flag",
            "home.internal.noflag@example.com",
            user_id=user.id,
            hpe_portal_enabled=False,
        )
        self.authenticate(user.login, user.login + "x" * (8 - len(user.login)))

        page = html.fromstring(self._get("/my").text)

        self.assertFalse(self._card(page))

    def test_no_card_after_revoke_same_session(self):
        self._hpe_login("hpe_emp_a")
        first = self._get("/my")
        self.assertEqual(first.status_code, 200)
        self.assertIn('id="portal_hpe_category"', first.text)

        result = self.make_jsonrpc_request("/my/counters", {"counters": []})
        self.assertIsInstance(result, dict)

        self.employee_a.with_user(self.user_officer).action_hpe_revoke_portal_access()

        second = self._get("/my")
        self.assertEqual(second.status_code, 200)
        self.assertNotIn('id="portal_hpe_category"', second.text)

    def test_counters_route_unchanged(self):
        self._hpe_login("hpe_emp_a")

        result = self.make_jsonrpc_request("/my/counters", {"counters": []})

        self.assertIsInstance(result, dict)
        self.assertNotIn("hpe_has_access", result)
        self.assertNotIn("hpe_count", result)

    def test_no_access_notice_hidden_when_access_is_back(self):
        self._hpe_login("hpe_emp_a")

        response = self._get("/my?hpe_notice=no_access")

        self.assertEqual(response.status_code, 200)
        self.assertIn('id="portal_hpe_category"', response.text)
        self.assertNotIn(self.NO_ACCESS, response.text)

    def test_notice_still_shown(self):
        self._hpe_login("hpe_customer")

        response = self._get("/my?hpe_notice=no_access")

        self.assertEqual(response.status_code, 200)
        self.assertIn(self.NO_ACCESS, response.text)

    def _account_cards(self):
        """Return the addresses of the two native cards that are on /my."""
        response = self._get("/my")
        self.assertEqual(response.status_code, 200)
        links = html.fromstring(response.text).xpath(
            _has_class("div", "o_portal_index_card") + "//a/@href"
        )
        return [url for url in links if url in ("/my/addresses", "/my/security")]

    ACCOUNT_CARDS = ["/my/addresses", "/my/security"]

    def test_account_cards_hidden_with_access(self):
        self._hpe_login("hpe_emp_a")

        self.assertEqual(self._account_cards(), [])
        # Only the cards are gone.
        page = html.fromstring(self._get("/my").text)
        self.assertEqual(len(self._card(page)), 1)
        self.assertTrue(page.xpath("//*[@id='portal_common_category']"))

    def test_account_cards_for_customer(self):
        self._hpe_login("hpe_customer")

        self.assertEqual(self._account_cards(), [])

    def test_account_cards_without_access(self):
        self.employee_a.hpe_portal_enabled = False
        self._hpe_login("hpe_emp_a")

        self.assertEqual(self._account_cards(), [])

    def test_account_cards_for_internal_user(self):
        user = self._hpe_new_user(
            "hpe_home_int", "base.group_user,hr_portal_eg.group_hpe_employee"
        )
        self._hpe_new_employee("HPE Home Internal", user)
        self._hpe_login("hpe_home_int")

        self.assertEqual(self._account_cards(), self.ACCOUNT_CARDS)
        # With access too: the two links are not in the menu of an internal user.
        self.assertTrue(self._card(html.fromstring(self._get("/my").text)))

    def test_account_cards_gone_after_revoke(self):
        self._hpe_login("hpe_emp_a")
        self.assertEqual(self._account_cards(), [])

        self.employee_a.with_user(self.user_officer)._hpe_revoke_portal_access()

        self.assertEqual(self._account_cards(), [])
