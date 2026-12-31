"""Read the compiled stylesheet of the portal and calculate contrast (WCAG 2.1)."""

import re

# The two ways into dark mode (specs/019-dark-mode/plan.md, Design).
THEME_ROOT = "html:has(.o_hpe_theme)"
DARK_AUTO = f'{THEME_ROOT}:not([data-hpe-theme="light"])'
DARK_CHOSEN = f'{THEME_ROOT}[data-hpe-theme="dark"]'

NAMED = {"white": (255, 255, 255, 1.0), "black": (0, 0, 0, 1.0)}


def _split(selector):
    """Split a selector list on the commas that are not inside brackets."""
    parts, depth, current = [], 0, ""
    for char in selector:
        depth += {"(": 1, "[": 1, ")": -1, "]": -1}.get(char, 0)
        if char == "," and not depth:
            parts.append(current)
            current = ""
        else:
            current += char
    parts.append(current)
    return [" ".join(part.split()) for part in parts]


def _declarations(body):
    """Return {property: value}; a ";" inside quotes or brackets ends nothing."""
    result = {}
    for match in re.finditer(r"""(?:"[^"]*"|'[^']*'|\([^()]*\)|[^;"'()])+""", body):
        name, colon, value = match.group().partition(":")
        if colon:
            result[name.strip()] = " ".join(value.split())
    return result


def parse_css(css, media=""):
    """Return [(media query, selector, {property: value})] in the order of the file."""
    css = re.sub(r"/\*.*?\*/", "", css, flags=re.S)
    rules, start = [], 0
    while (brace := css.find("{", start)) >= 0:
        selector = css[start:brace].split(";")[-1].strip()
        depth, end = 1, brace + 1
        while depth and end < len(css):
            depth += {"{": 1, "}": -1}.get(css[end], 0)
            end += 1
        body = css[brace + 1 : end - 1]
        if selector.startswith(("@media", "@supports")):
            rules += parse_css(body, selector)
        elif not selector.startswith("@"):
            rules += [(media, part, _declarations(body)) for part in _split(selector)]
        start = end
    return rules


class Stylesheet:
    """The values of the compiled stylesheet in one mode, "light" or "dark"."""

    def __init__(self, rules):
        self.rules = rules

    def dark_block(self, prefix):
        """Return {rest of the selector: declarations} of one way into dark."""
        block = {}
        for _media, selector, declarations in self.rules:
            if selector == prefix or selector.startswith(prefix + " "):
                block.setdefault(selector[len(prefix) :], {}).update(declarations)
        return block

    def variables(self, mode):
        values = {}
        roots = (":root", THEME_ROOT)
        for media, selector, declarations in self.rules:
            of_body = selector.startswith("body:has(") and selector.endswith(")")
            if not media and (selector in roots or of_body):
                values.update(
                    (k, v) for k, v in declarations.items() if k.startswith("--")
                )
        if mode == "dark":
            block = self.dark_block(DARK_CHOSEN)
            for suffix in ("", " body"):
                values.update(block.get(suffix, {}))
        return values

    def component(self, mode, selector, prop):
        """Return the value of a property of a component, such as ".btn-primary"."""
        value = None
        for media, found, declarations in self.rules:
            if not media and found == selector and prop in declarations:
                value = declarations[prop]
        if mode == "dark":
            block = self.dark_block(DARK_CHOSEN)
            value = block.get(f" {selector}", {}).get(prop, value)
        if value is None:
            raise KeyError(f"{selector} has no {prop}")
        return value

    def colour(self, mode, value, seen=()):
        """Return (red, green, blue, alpha) of a CSS value in a mode."""
        value = value.replace("!important", "").strip()
        variables = self.variables(mode)

        def replace(match):
            name, fallback = match.group(1), match.group(2)
            if name in seen:
                raise ValueError(f"{name} refers to itself")
            return variables.get(name, fallback or "")

        for _level in range(5):
            value = re.sub(r"var\((--[\w-]+)(?:,\s*([^()]*))?\)", replace, value)
        if value.lower() in NAMED:
            return NAMED[value.lower()]
        if match := re.fullmatch(r"#([0-9a-fA-F]{3}|[0-9a-fA-F]{6})", value):
            digits = match.group(1)
            if len(digits) == 3:
                digits = "".join(digit * 2 for digit in digits)
            return (*(int(digits[i : i + 2], 16) for i in (0, 2, 4)), 1.0)
        if match := re.fullmatch(r"(?i)rgba?\(([^()]*)\)", value):
            numbers = [float(number) for number in match.group(1).split(",")]
            return (*numbers[:3], numbers[3] if len(numbers) > 3 else 1.0)
        raise ValueError(f"not a colour: {value!r}")

    def contrast(self, mode, foreground, background):
        """Return the contrast ratio; see-through colours are laid on what is below."""
        below = self.colour(mode, "var(--body-bg)")
        back = _over(self.colour(mode, background), below)
        front = _over(self.colour(mode, foreground), back)
        light, dark = sorted((_luminance(front), _luminance(back)), reverse=True)
        return (light + 0.05) / (dark + 0.05)


def _over(front, back):
    alpha = front[3]
    pairs = zip(front[:3], back[:3], strict=True)
    return (*(f * alpha + b * (1 - alpha) for f, b in pairs), 1.0)


def _luminance(colour):
    channels = [
        value / 12.92 if value <= 0.04045 else ((value + 0.055) / 1.055) ** 2.4
        for value in (channel / 255 for channel in colour[:3])
    ]
    return 0.2126 * channels[0] + 0.7152 * channels[1] + 0.0722 * channels[2]
