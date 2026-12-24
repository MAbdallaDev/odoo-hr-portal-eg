from datetime import date, datetime
from io import BytesIO

from werkzeug.datastructures import FileStorage

from odoo.tests import TransactionCase, tagged

from odoo.addons.hr_portal_eg.tools import validation

BAD_NUMBER = "Please enter a valid number."
BAD_DATE = "Please enter a valid date."
BAD_TYPE = "This file type is not allowed. Allowed types: PDF, JPEG, PNG, WEBP."

PDF = b"%PDF-1.4\n1 0 obj<<>>endobj\ntrailer<<>>\n%%EOF\n"
PNG = (
    b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01"
    b"\x08\x06\x00\x00\x00\x1f\x15\xc4\x89"
)
JPEG = b"\xff\xd8\xff\xe0\x00\x10JFIF\x00\x01\x01\x00\x00\x01\x00\x01\x00\x00"
WEBP = b"RIFF\x1a\x00\x00\x00WEBPVP8L\x0d\x00\x00\x00\x2f\x00\x00\x00"


@tagged("post_install", "-at_install", "hpe_security")
class TestValidation(TransactionCase):
    def _assert_message(self, message, function, *args, **kwargs):
        with self.assertRaises(validation.HpeUserError) as caught:
            function(*args, **kwargs)
        self.assertEqual(str(caught.exception), message)

    def _upload(self, content, filename="file.pdf"):
        return FileStorage(stream=BytesIO(content), filename=filename)

    def test_parse_float_ok_comma_dot(self):
        self.assertEqual(validation.parse_float(" 2.5 "), 2.5)
        self.assertEqual(validation.parse_float("2,5", 0, 10), 2.5)
        self.assertEqual(validation.parse_float("-3", -5, 0), -3.0)
        self.assertEqual(validation.parse_int("7", 0, 7), 7)

    def test_parse_float_rejects_nan_inf_empty(self):
        for value in (
            "nan",
            "inf",
            "-Infinity",
            "1e400",
            "9" * 400,
            "",
            "  ",
            "abc",
            "1_000",
            "1,000.5",
            None,
            b"1",
        ):
            with self.subTest(value=value):
                self._assert_message(BAD_NUMBER, validation.parse_float, value, 0, 10)

    def test_parse_float_range_message(self):
        message = "Please enter a number between 0 and 10."

        self._assert_message(message, validation.parse_float, "11", 0, 10)
        self._assert_message(message, validation.parse_float, "-0.5", 0, 10)
        self._assert_message(message, validation.parse_int, "11", 0, 10)
        # With one bound there is no range to show.
        self._assert_message(BAD_NUMBER, validation.parse_float, "-1", 0)
        self._assert_message(BAD_NUMBER, validation.parse_int, "11", maximum=10)

    def test_parse_int_rejects_float_text(self):
        for value in ("1.5", "1,0", "1e3", "", None, "9" * 5000):
            with self.subTest(value=str(value)[:20]):
                self._assert_message(BAD_NUMBER, validation.parse_int, value, 0, 5)

    def test_parse_date_rejects_feb_30(self):
        self.assertEqual(validation.parse_date("2026-02-28"), date(2026, 2, 28))
        for value in ("2026-02-30", "20260228", "2026-2-8", "28/02/2026", "", None):
            with self.subTest(value=value):
                self._assert_message(BAD_DATE, validation.parse_date, value)

    def test_parse_datetime_local_tz(self):
        parse = validation.parse_datetime_local

        self.assertEqual(
            parse("2026-01-15T10:30", "Africa/Cairo"), datetime(2026, 1, 15, 8, 30)
        )
        self.assertEqual(
            parse("2026-01-15T01:00", "Asia/Riyadh"), datetime(2026, 1, 14, 22, 0)
        )
        for value in (
            "2026-01-15",
            "2026-01-15 10:30",
            "2026-01-15T25:00",
            "0001-01-01T00:00",
            "",
            None,
        ):
            with self.subTest(value=value):
                self._assert_message(BAD_DATE, parse, value, "Asia/Riyadh")

    def test_clean_text_limits(self):
        clean = validation.clean_text

        self.assertEqual(clean("  a\r\nb\rc\x00\x07\td  ", 20), "a\nb\nc\td")
        self.assertEqual(clean("مرحبا", 5), "مرحبا")
        self.assertEqual(clean(None, 5), "")
        self._assert_message(
            "The text is too long. The maximum is 3 characters.", clean, "abcd", 3
        )
        self._assert_message("This field is required.", clean, " \n ", 3, required=True)

    def test_upload_empty(self):
        for upload in (None, self._upload(b""), self._upload(PDF, filename="")):
            with self.subTest(upload=upload):
                self._assert_message(
                    "The file is empty.", validation.validate_upload, upload
                )

    def test_upload_too_large(self):
        limit = 1024 * 1024
        content = PDF + b" " * (limit - len(PDF))

        self.assertEqual(
            validation.validate_upload(self._upload(content), limit)[2], content
        )
        self._assert_message(
            "The file is too large. The maximum size is 1 MB.",
            validation.validate_upload,
            self._upload(content + b" "),
            limit,
        )

    def test_upload_html_named_pdf_rejected(self):
        upload = self._upload(b"<!DOCTYPE html><html><body>x</body></html>", "a.pdf")

        self._assert_message(BAD_TYPE, validation.validate_upload, upload)

    def test_upload_svg_rejected(self):
        svg = b'<svg xmlns="http://www.w3.org/2000/svg"><script>x()</script></svg>'

        self._assert_message(
            BAD_TYPE, validation.validate_upload, self._upload(svg, "a.png")
        )

    def test_upload_pdf_png_jpeg_webp_ok(self):
        for content, mimetype, name in (
            (PDF, "application/pdf", "a.txt.pdf"),
            (PNG, "image/png", "a.txt.png"),
            (JPEG, "image/jpeg", "a.txt.jpg"),
            (WEBP, "image/webp", "a.txt.webp"),
        ):
            with self.subTest(mimetype=mimetype):
                # The name and the browser's content type are not trusted.
                result = validation.validate_upload(self._upload(content, "a.txt"))
                self.assertEqual(result, (name, mimetype, content))
        # A caller may narrow the allowed types.
        self._assert_message(
            BAD_TYPE,
            validation.validate_upload,
            self._upload(PNG),
            allowed_mimetypes=("application/pdf",),
        )

    def test_upload_filename_basename(self):
        for sent, kept in (
            ("../../etc/a.pdf", "a.pdf"),
            ("C:\\Users\\x\\b.pdf", "b.pdf"),
            ("c\x00\r\n.pdf", "c.pdf"),
            ("../", "file.pdf"),
            (" . ", "file.pdf"),
            ("n" * 150 + ".pdf", "n" * 96 + ".pdf"),
            ("n" * 150, "n" * 96 + ".pdf"),
        ):
            with self.subTest(sent=sent):
                upload = self._upload(PDF, sent)
                self.assertEqual(validation.validate_upload(upload)[0], kept)

    def test_upload_filename_ends_with_its_type(self):
        """HR opens the file with the program of its extension, so it must be true."""
        for content, sent, kept in (
            (PDF, "run.exe", "run.exe.pdf"),
            (PDF, "page.pdf.html", "page.pdf.html.pdf"),
            (PDF, "run.exe.", "run.exe.pdf"),
            (PDF, "photo.png", "photo.png.pdf"),
            (PDF, "report v1.2", "report v1.2.pdf"),
            (PDF, ".pdf", "pdf.pdf"),
            (PDF, "Scan.PDF", "Scan.PDF"),
            (PDF, "شهادة مرضية.pdf", "شهادة مرضية.pdf"),
            (JPEG, "a.JPG", "a.JPG"),
            (JPEG, "a.jpeg", "a.jpeg"),
            (PNG, "a.png", "a.png"),
            (WEBP, "a.webp", "a.webp"),
        ):
            with self.subTest(sent=sent):
                upload = self._upload(content, sent)
                self.assertEqual(validation.validate_upload(upload)[0], kept)

    def test_upload_filename_has_no_hidden_characters(self):
        """A right-to-left mark can show "annfdp.exe" as "annexe.pdf"."""
        hidden = "\u202e\u200f\u061c\u2066\u200b\ufeff\u2028\u2029\x85\ud800"
        for character in hidden:
            with self.subTest(character=ascii(character)):
                upload = self._upload(PDF, f"a{character}b.pdf")
                self.assertEqual(validation.validate_upload(upload)[0], "ab.pdf")
