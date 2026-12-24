"""Tests of the Arabic catalog, shared by every addon of the suite.

Use: ``class TestTranslations(HpeTranslationMixin, TransactionCase)`` with ``ADDON``.
"""

import re
from pathlib import Path

import polib

from odoo.tools import file_path
from odoo.tools.translate import TranslationModuleReader

HPE_ARABIC_LANG = "ar_001"

PLACEHOLDER = re.compile(r"%\(\w+\)[sd]|%[sd]|\{\w+\}")
TAG = re.compile(r"</?[a-zA-Z][^>]*>")
# A sentence or a word for the user inside a string of a script: "Please wait", "Done."
SCRIPT_TEXT = re.compile(r"""["'`]\s*[A-Z][a-z]+(?:[ ,.!?:][^"'`]*)?["'`]""")

# From docs/translation-glossary.md: English term -> the Arabic word it must hold.
GLOSSARY = {
    "Annual leave balance": "رصيد",
    "Approved": "تمت الموافقة",
    "Attendance": "الحضور والانصراف",
    "Authorization": "إذن",
    "Available balance": "الرصيد المتاح",
    "Cancel request": "إلغاء الطلب",
    "Cancelled": "ملغي",
    "Check in": "تسجيل الحضور",
    "Check out": "تسجيل الانصراف",
    "Company": "الشركة",
    "Contract": "العقد",
    "Contract type": "نوع العقد",
    "Department": "القسم",
    "Employee": "الموظف",
    "Employee Portal": "بوابة الموظف",
    "Employee Self-Service": "بوابة الموظف",
    "Full day": "يوم كامل",
    "Geofence": "النطاق الجغرافي",
    "Grant Access": "منح الدخول",
    "Half day": "نصف يوم",
    "Job title": "المسمى الوظيفي",
    "Latitude": "خط العرض",
    "Longitude": "خط الطول",
    "Manager": "المدير",
    "Maximum Upload Size": "الحد الأقصى لحجم الملف",
    "My Profile": "ملفي الشخصي",
    "Not needed": "غير مطلوب",
    "Pending": "قيد الموافقة",
    "Portal Access": "الدخول إلى البوابة",
    "Reason": "السبب",
    "Refused": "مرفوض",
    "Request authorization": "طلب إذن",
    "Request time off": "طلب إجازة",
    "Revoke Portal Access": "سحب الدخول",
    "Second Schedule": "جدول العمل الثاني",
    "Status": "الحالة",
    "Supporting document": "مستند داعم",
    "This week": "هذا الأسبوع",
    "Time Off": "الإجازات",
    "Time off type": "نوع الإجازة",
    "Work Location": "موقع العمل",
    "Work location": "موقع العمل",
    "Working schedule": "جدول العمل",
}


class HpeTranslationMixin:
    ADDON = None
    # Without it Odoo runs only the tests written in the class itself, here none.
    allow_inherited_tests_method = True

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        # polib, not the reader of Odoo: that one merges the template into ar.po and so
        # hides an entry that is missing there.
        folder = f"{cls.ADDON}/i18n"
        cls.template = polib.pofile(file_path(f"{folder}/{cls.ADDON}.pot"))
        cls.arabic = polib.pofile(file_path(f"{folder}/ar.po"))

    def _report(self, wrong, message):
        """Fail with the first 10 texts."""
        self.assertFalse(wrong, f"{len(wrong)} {message}: {wrong[:10]}")

    def test_files_exist(self):
        self.assertTrue(len(self.template))
        self.assertTrue(len(self.arabic))

    def test_no_empty_translation(self):
        self._report(
            [entry.msgid for entry in self.arabic if not entry.msgstr],
            "texts without Arabic",
        )
        self._report(
            [entry.msgid for entry in self.arabic if entry.fuzzy], "fuzzy texts"
        )

    def test_same_entries_as_template(self):
        self.assertEqual(
            sorted(entry.msgid for entry in self.arabic),
            sorted(entry.msgid for entry in self.template),
        )

    def test_template_is_current(self):
        """The template holds every text of the addon as it is now, and no other."""
        reader = TranslationModuleReader(self.env.cr, modules=[self.ADDON])
        current = {row[4] for row in reader}
        template = {entry.msgid for entry in self.template}
        self._report(sorted(current - template), "new texts: run make i18n")
        self._report(sorted(template - current), "old texts: run make i18n")

    def _assert_same_parts(self, pattern, message):
        self._report(
            [
                entry.msgid
                for entry in self.arabic
                if sorted(pattern.findall(entry.msgid))
                != sorted(pattern.findall(entry.msgstr))
            ],
            message,
        )

    def test_placeholders_match(self):
        self._assert_same_parts(PLACEHOLDER, "texts with other placeholders")

    def test_markup_matches(self):
        self._assert_same_parts(TAG, "texts with other HTML tags")

    def test_header_language(self):
        self.assertEqual(self.arabic.metadata["Language"], "ar")
        self.assertIn("nplurals=6", self.arabic.metadata["Plural-Forms"])

    def test_terms_follow_glossary(self):
        used = [entry for entry in self.arabic if entry.msgid in GLOSSARY]
        self.assertGreaterEqual(len(used), 8)
        self._report(
            [
                f"{entry.msgid}: {entry.msgstr}"
                for entry in used
                if GLOSSARY[entry.msgid] not in entry.msgstr
            ],
            "terms that differ from the glossary",
        )


class HpeArabicMixin:
    """For tests that open the portal in Arabic: the language is part of the URL."""

    def _hpe_script_texts(self, addon):
        """Return the texts for the user in the scripts of an addon: none is allowed.

        QWeb renders them in ``.o_hpe_msg`` elements, so they are translated with the
        page (research D6).
        """
        scripts = sorted(Path(file_path(f"{addon}/static/src")).rglob("*.js"))
        self.assertTrue(scripts)
        found = []
        for script in scripts:
            code = script.read_text()
            self.assertNotIn("_t(", code, script.name)
            found += SCRIPT_TEXT.findall(code)
        return found

    @classmethod
    def _hpe_arabic_setup(cls, addons, user):
        """Activate Arabic, load the texts of the templates, give it to the user."""
        cls.env["res.lang"]._activate_lang(HPE_ARABIC_LANG)
        cls.env["ir.module.module"].search(
            [("name", "in", addons)]
        )._update_translations([HPE_ARABIC_LANG])
        user.lang = HPE_ARABIC_LANG

    @classmethod
    def _hpe_arabic(cls, addon):
        """Return {English: Arabic} of the catalog of an addon."""
        catalog = polib.pofile(file_path(f"{addon}/i18n/ar.po"))
        return {entry.msgid: entry.msgstr for entry in catalog}
