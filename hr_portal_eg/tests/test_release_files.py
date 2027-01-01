import ast
import re
from pathlib import Path

from PIL import Image

from odoo.tests import TransactionCase, tagged

# The app: no code, it only installs the others
SUITE = "hr_portal_eg_suite"
ADDONS = ("hr_portal_eg", "hr_portal_eg_attendance", "hr_portal_eg_leave", SUITE)
# The addons whose store page shows the check-in in motion
WITH_GIF = ("hr_portal_eg_attendance", SUITE)
PAGE = "static/description/index.html"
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
                self.assertEqual(manifest["version"], "19.0.1.0.0")
                self.assertEqual(manifest["license"], "LGPL-3")
                self.assertEqual(manifest["author"], "Mostafa Abdallah")
                self.assertEqual(
                    manifest["website"],
                    "https://github.com/MAbdallaDev/odoo-hr-portal-eg",
                )
                self.assertIs(manifest["installable"], True)
                self.assertFalse(manifest.get("auto_install"))
                self.assertNotIn("external_dependencies", manifest)
                self.assertEqual(
                    manifest.get("images"), ["static/description/cover.png"]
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

    def test_changelog_has_1_0_0(self):
        """The changelog opens with an empty [Unreleased], then 1.0.0.

        1.0.0 gets its date with the last change before the tag; until then it says
        "not released yet".
        """
        changelog = self.root / "CHANGELOG.md"
        if not changelog.is_file():
            self.skipTest("CHANGELOG.md is not beside the addons")
        text = changelog.read_text(encoding="utf-8")
        titles = re.findall(r"(?m)^## (\[.*)$", text)
        self.assertGreater(len(titles), 1, "there is no released version")
        self.assertEqual(titles[0], "[Unreleased]")
        self.assertRegex(
            titles[1], r"^\[1\.0\.0\] - (\d{4}-\d{2}-\d{2}|not released yet)$"
        )
        unreleased = text.split("## [Unreleased]")[1].split("## [1.0.0]")[0]
        self.assertFalse(unreleased.strip(), "1.0.0 is not where the changes are")
