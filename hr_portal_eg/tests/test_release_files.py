import ast
import re
from pathlib import Path

from PIL import Image

from odoo.tests import TransactionCase, tagged
from odoo.tools.mail import html_sanitize

# The app: no code, it only installs the others
SUITE = "hr_portal_eg_suite"
ADDONS = ("hr_portal_eg", "hr_portal_eg_attendance", "hr_portal_eg_leave", SUITE)
# The addons whose store page shows the check-in in motion
WITH_GIF = ("hr_portal_eg_attendance", SUITE)
PAGE = "static/description/index.html"
VERSION = "19.0.1.0.2"
# The Enterprise modules that AGENTS.md §3 names
ENTERPRISE = {"approvals", "hr_payroll", "documents", "sign", "helpdesk", "web_studio"}
# FR-020: word for word in the README and on the store page
HONEST = (
    "Browser location can be faked (developer tools, fake GPS apps): the geofence is"
    " a deterrent with an audit trail, not proof of presence.",
    "Check-in needs HTTPS or localhost; browsers refuse location on plain HTTP.",
    "The location is read only when the employee presses the button.",
)


@tagged("post_install", "-at_install")
class TestReleaseFiles(TransactionCase):
    """The files each addon needs on the Odoo Apps store (FR-019 to FR-021)."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.root = Path(__file__).resolve().parents[2]
        # The store branch may hold one addon only: a missing folder is skipped
        cls.folders = [
            cls.root / addon for addon in ADDONS if (cls.root / addon).is_dir()
        ]
        assert cls.folders, "no addon folder found: these tests would prove nothing"

    def _manifest(self, folder):
        source = (folder / "__manifest__.py").read_text(encoding="utf-8")
        return ast.literal_eval(source)

    def _text(self, path):
        """The text of a file on one line, as a reader sees it."""
        return " ".join(path.read_text(encoding="utf-8").split())

    def test_manifest(self):
        for folder in self.folders:
            with self.subTest(addon=folder.name):
                manifest = self._manifest(folder)
                self.assertEqual(manifest["version"], VERSION)
                self.assertEqual(manifest["license"], "LGPL-3")
                self.assertEqual(manifest["author"], "Mostafa Abdallah")
                self.assertEqual(
                    manifest["website"],
                    "https://github.com/MAbdallaDev/odoo-hr-portal-eg",
                )
                self.assertIs(manifest["installable"], True)
                self.assertFalse(manifest.get("auto_install"))
                self.assertNotIn("external_dependencies", manifest)
                cover = "cover.gif" if folder.name == SUITE else "cover.png"
                self.assertEqual(
                    manifest.get("images"), [f"static/description/{cover}"]
                )
                for image in manifest["images"]:
                    self.assertTrue((folder / image).is_file(), image)

    def test_one_app(self):
        """The Apps menu shows one app, and it installs every other addon."""
        if not (self.root / SUITE).is_dir():
            self.skipTest("the app is not beside the core addon")
        apps = [f.name for f in self.folders if self._manifest(f).get("application")]
        self.assertEqual(apps, [SUITE])
        others = {folder.name for folder in self.folders} - {SUITE}
        self.assertEqual(set(self._manifest(self.root / SUITE)["depends"]), others)

    def test_no_enterprise_dependency(self):
        for folder in self.folders:
            with self.subTest(addon=folder.name):
                manifest = self._manifest(folder)
                self.assertFalse(ENTERPRISE & set(manifest["depends"]))

    def test_demo_files_only_under_demo(self):
        for folder in self.folders:
            with self.subTest(addon=folder.name):
                manifest = self._manifest(folder)
                self.assertEqual(bool(manifest.get("demo")), folder.name != SUITE)
                data = manifest.get("data", [])
                self.assertFalse([name for name in data if "demo" in name])

    def test_readme_and_index(self):
        for folder in self.folders:
            with self.subTest(addon=folder.name):
                readme = (folder / "README.rst").read_text(encoding="utf-8")
                for title in ("Install", "Credits", "License"):
                    self.assertRegex(readme, rf"(?m)^{title}\n=+$")
                index = folder / PAGE
                self.assertTrue(index.is_file(), "index.html is missing")
                self.assertLess(index.stat().st_size, 15 * 1024)
                page = index.read_text(encoding="utf-8").lower()
                self.assertNotIn("<script", page)
                self.assertNotIn("<link", page)
                self.assertNotRegex(page, r"""src\s*=\s*["']?\s*(https?:)?//""")
                self.assertNotRegex(page, r"@import|url\(")
                # The page names no charset: another letter could be shown wrongly
                self.assertTrue(page.isascii(), "write &ndash; and the like")

    def test_page_survives_the_store(self):
        """The store removes some CSS of the page, such as `background` and `flex`.

        White words on a removed colour were invisible there in 1.0.0.
        """

        def properties(page):
            styles = " ".join(re.findall(r'style="([^"]*)"', page))
            return set(re.findall(r"([a-z-]+)\s*:", styles))

        for folder in self.folders:
            with self.subTest(addon=folder.name):
                page = (folder / PAGE).read_text(encoding="utf-8")
                cleaned = str(html_sanitize(page, sanitize_style=True))
                self.assertTrue(properties(page))
                self.assertEqual(properties(page) - properties(cleaned), set())
                self.assertNotRegex(page, r"[\" ;]color:\s*(#fff|white)")

    def test_links_are_readable_as_text(self):
        """The store turns a link to another site into text: it must say the address."""
        for folder in self.folders:
            page = (folder / PAGE).read_text(encoding="utf-8")
            links = re.findall(
                r'<a\b[^>]*?\bhref="(https?://[^"]+)"[^>]*>(.*?)</a>', page
            )
            self.assertTrue(links, f"{folder.name} shows no address")
            self.assertEqual(len(links), page.count("<a "), "a link was not read")
            for address, text in links:
                with self.subTest(addon=folder.name, address=address):
                    short = re.sub(r"^https?://(www\.)?", "", address).rstrip("/")
                    self.assertEqual(text, short)

    def test_icon_and_cover(self):
        for folder in self.folders:
            with self.subTest(addon=folder.name):
                for name, size in (
                    ("icon.png", (128, 128)),
                    ("cover.png", (1200, 630)),
                ):
                    path = folder / "static/description" / name
                    self.assertTrue(path.is_file(), f"{name} is missing")
                    with Image.open(path) as image:
                        self.assertEqual((image.format, image.size), ("PNG", size))

    def test_moving_cover(self):
        """The cover of the app moves; the store shows it at the size of the others."""
        path = self.root / SUITE / "static/description/cover.gif"
        if not (self.root / SUITE).is_dir():
            self.skipTest("the app is not beside the core addon")
        self.assertLess(path.stat().st_size, 4 * 1024 * 1024)
        with Image.open(path) as image:
            self.assertEqual((image.format, image.size), ("GIF", (1200, 630)))
            self.assertGreater(image.n_frames, 1)
            self.assertEqual(image.info.get("loop"), 0, "it must not stop")

    def _pictures(self, folder):
        """The files that the README and the store page of an addon show."""
        readme = (folder / "README.rst").read_text(encoding="utf-8")
        page = (folder / PAGE).read_text(encoding="utf-8")
        shown = re.findall(r"\.\. (?:image|figure):: (\S+)", readme)
        sources = re.findall(r"""<img\b[^>]*?\bsrc\s*=\s*["']([^"']*)""", page)
        return (
            [folder / name for name in shown],
            [(folder / PAGE).parent / name for name in sources],
        )

    def test_at_least_two_screenshots(self):
        for folder in self.folders:
            with self.subTest(addon=folder.name):
                files = set((folder / PAGE).parent.glob("screenshot_*.png"))
                self.assertGreaterEqual(len(files), 2)
                readme, page = self._pictures(folder)
                self.assertGreaterEqual(len(files & set(readme)), 2, "README.rst")
                # Every picture travels with the addon: none may be there unseen
                self.assertEqual(files - set(page), set(), "not on the store page")

    def test_screenshot_width(self):
        for folder in self.folders:
            for path in (folder / PAGE).parent.glob("*.png"):
                with self.subTest(addon=folder.name, file=path.name):
                    with Image.open(path) as image:
                        self.assertEqual(image.format, "PNG")
                        self.assertLessEqual(image.width, 1200)

    def test_checkin_gif(self):
        for folder in self.folders:
            if folder.name not in WITH_GIF:
                continue
            with self.subTest(addon=folder.name):
                path = (folder / PAGE).parent / "checkin.gif"
                self.assertTrue(path.is_file(), "checkin.gif is missing")
                self.assertLess(path.stat().st_size, 3 * 1024 * 1024)
                with Image.open(path) as image:
                    self.assertEqual(image.format, "GIF")
                    length = 0
                    for frame in range(image.n_frames):
                        image.seek(frame)
                        length += image.info["duration"]
                self.assertTrue(10_000 <= length <= 15_000, f"{length} ms")
                readme, page = self._pictures(folder)
                self.assertIn(path, readme)
                self.assertIn(path, page)

    def test_page_images_exist(self):
        """Every picture of a page is a file that the store accepts."""
        for folder in self.folders:
            readme, page = self._pictures(folder)
            self.assertTrue(readme and page, f"{folder.name} shows no picture")
            for path in readme + page:
                with self.subTest(addon=folder.name, file=path.name):
                    self.assertTrue(path.is_file(), "the file is missing")
                    self.assertIn(path.suffix, (".png", ".gif", ".jpeg"))
        readme = self.root / "README.md"
        if not readme.is_file():
            return
        # The store branch has a README.md of its own, without pictures
        for name in re.findall(r'\bsrc="([^"]+)"', readme.read_text(encoding="utf-8")):
            with self.subTest(file="README.md", picture=name):
                self.assertTrue((self.root / name).is_file())

    def test_attendance_docs_are_honest(self):
        page = PAGE
        names = [f"hr_portal_eg_attendance/{n}" for n in ("README.rst", page)]
        names = [
            name
            for name in (*names, f"{SUITE}/{page}")
            if (self.root / name.split("/")[0]).is_dir()
        ]
        if not names:
            self.skipTest("the attendance addon is not beside the core addon")
        for name in names:
            self.assertTrue((self.root / name).is_file(), f"{name} is missing")
            for sentence in HONEST:
                with self.subTest(file=name, sentence=sentence):
                    self.assertIn(sentence, self._text(self.root / name))

    def test_changelog_has_the_version(self):
        """The changelog opens with an empty [Unreleased], then our version.

        The version gets its date with the last change before the tag; until then it
        says "not released yet".
        """
        changelog = self.root / "CHANGELOG.md"
        if not changelog.is_file():
            self.skipTest("CHANGELOG.md is not beside the addons")
        text = changelog.read_text(encoding="utf-8")
        titles = re.findall(r"(?m)^## (\[.*)$", text)
        self.assertGreater(len(titles), 1, "there is no released version")
        self.assertEqual(titles[0], "[Unreleased]")
        number = VERSION.removeprefix("19.0.")
        self.assertRegex(
            titles[1],
            rf"^\[{re.escape(number)}\] - (\d{{4}}-\d{{2}}-\d{{2}}|not released yet)$",
        )
        unreleased = text.split("## [Unreleased]")[1].split(f"## [{number}]")[0]
        self.assertFalse(unreleased.strip(), f"{number} is not where the changes are")
