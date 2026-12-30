#!/usr/bin/env python3
"""Draw the images of the addons: icon, cover and the logo of the demo companies.

Usage, from the repository root after `make setup`:
    venv/bin/python scripts/make_addon_images.py

The icon of the core addon was made by hand and is never written here; the covers show
the icon of their addon. Run it again after a changed title and commit the images.
"""

import shutil
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

PURPLE = (113, 75, 103)  # the background of the core icon
WHITE = (255, 255, 255)
SOFT = (226, 214, 222)
DEMO_LOGO = "hr_portal_eg/static/img/hpe_demo_logo.png"
SCALE = 8  # draw large, then shrink: smooth edges
FONTS = Path("odoo-src/odoo/addons/web/static/fonts/lato")

COVERS = {
    "hr_portal_eg_suite": (
        ["Employee Self-Service", "(ESS) HR Portal – Egypt"],
        "Attendance, time off, contract and profile",
    ),
    "hr_portal_eg": (
        ["ESS HR Portal – Egypt:", "Core"],
        "Profile, contract and dashboard for employees",
    ),
    "hr_portal_eg_attendance": (
        ["ESS HR Portal – Egypt:", "Attendance"],
        "Check-in and check-out near the work location",
    ),
    "hr_portal_eg_leave": (
        ["ESS HR Portal – Egypt:", "Time Off"],
        "Balances and time off requests from the phone",
    ),
}


def scaled(*numbers):
    return [number * SCALE for number in numbers]


def draw_pin(draw):
    draw.ellipse(scaled(34, 22, 94, 82), fill=WHITE)
    draw.polygon(scaled(38, 67, 90, 67, 64, 106), fill=WHITE)
    draw.ellipse(scaled(52, 40, 76, 64), fill=PURPLE)


def draw_calendar(draw):
    draw.rounded_rectangle(scaled(28, 32, 100, 100), radius=8 * SCALE, fill=WHITE)
    for left in (44, 76):
        draw.rounded_rectangle(
            scaled(left, 22, left + 8, 42), radius=4 * SCALE, fill=WHITE
        )
    draw.rectangle(scaled(36, 50, 92, 54), fill=PURPLE)
    for top in (62, 78):
        for left in (40, 58, 76):
            draw.rectangle(scaled(left, top, left + 12, top + 10), fill=PURPLE)


def make_icon(path, draw_symbol):
    image = Image.new("RGB", (128 * SCALE, 128 * SCALE), PURPLE)
    draw_symbol(ImageDraw.Draw(image))
    image.resize((128, 128), Image.LANCZOS).save(path, optimize=True)


def curve_points(start, *curves, steps=60):
    """Return points on cubic curves, as in an SVG path with absolute numbers."""
    points = [start]
    for first, second, end in curves:
        start = points[-1]
        for step in range(1, steps + 1):
            t = step / steps
            weights = ((1 - t) ** 3, 3 * t * (1 - t) ** 2, 3 * t**2 * (1 - t), t**3)
            corners = (start, first, second, end)
            points.append(
                tuple(
                    sum(w * c[axis] for w, c in zip(weights, corners, strict=True))
                    for axis in (0, 1)
                )
            )
    return points


def make_demo_logo(path):
    """Two waves on a round square: `logo` in docs/design/portal-level-1.html."""
    zoom = 16 * SCALE  # the drawing is 32 wide, the picture 512
    side = 32 * zoom
    image = Image.new("RGBA", (side, side), (*PURPLE, 0))
    draw = ImageDraw.Draw(image)
    draw.rounded_rectangle((0, 0, side - 1, side - 1), radius=7 * zoom, fill=PURPLE)
    pen = 1.3 * zoom  # half of the line width
    for y in (12, 20):
        wave = curve_points(
            (7, y),
            ((10, y - 3), (13, y - 3), (16, y)),
            ((19, y + 3), (22, y + 3), (25, y)),
        )
        for left, top in wave:  # a round pen gives round ends
            left, top = left * zoom, top * zoom
            draw.ellipse((left - pen, top - pen, left + pen, top + pen), fill=WHITE)
    Path(path).parent.mkdir(exist_ok=True)
    image.resize((512, 512), Image.LANCZOS).save(path, optimize=True)


def make_cover(path, icon, titles, subtitle):
    image = Image.new("RGB", (1200, 630), PURPLE)
    draw = ImageDraw.Draw(image)
    with Image.open(icon) as symbol:
        image.paste(symbol.convert("RGB").resize((256, 256), Image.LANCZOS), (60, 187))
    title_font = ImageFont.truetype(FONTS / "Lato-Bol-webfont.ttf", 66)
    for line, title in enumerate(titles):
        draw.text((350, 205 + 82 * line), title, font=title_font, fill=WHITE)
    subtitle_font = ImageFont.truetype(FONTS / "Lato-Reg-webfont.ttf", 34)
    draw.text((352, 390), subtitle, font=subtitle_font, fill=SOFT)
    draw.text((352, 440), "Odoo 19 Community", font=subtitle_font, fill=SOFT)
    image.save(path, optimize=True)


def main():
    make_demo_logo(DEMO_LOGO)
    folder = "{}/static/description/{}"
    # The app has the icon of its core.
    shutil.copyfile(
        folder.format("hr_portal_eg", "icon.png"),
        folder.format("hr_portal_eg_suite", "icon.png"),
    )
    make_icon(folder.format("hr_portal_eg_attendance", "icon.png"), draw_pin)
    make_icon(folder.format("hr_portal_eg_leave", "icon.png"), draw_calendar)
    for addon, (titles, subtitle) in COVERS.items():
        icon = folder.format(addon, "icon.png")
        make_cover(folder.format(addon, "cover.png"), icon, titles, subtitle)


if __name__ == "__main__":
    main()
