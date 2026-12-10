import re

_ALLOWED_TAGS = {"svg", "circle", "path", "text"}
_CANON_ATTRS = {
    "viewbox": "viewBox",
    "xmlns": "xmlns",
    "cx": "cx",
    "cy": "cy",
    "r": "r",
    "fill": "fill",
    "d": "d",
    "x": "x",
    "y": "y",
    "text-anchor": "text-anchor",
    "font-size": "font-size",
    "font-weight": "font-weight",
    "font-family": "font-family",
}
_TAG_RE = re.compile(r"<\s*(/?)([a-zA-Z0-9]+)([^>]*)>")
_ATTR_RE = re.compile(r'([A-Za-z_:][-A-Za-z0-9_:]*)\s*=\s*"([^"]*)"')
_UNSAFE_VALUE = re.compile(r"javascript:|<|>|expression\s*\(", re.I)


def sanitize_logo(raw: str) -> str:
    if not raw or "<" not in raw:
        return ""
    pieces = []
    cursor = 0
    for match in _TAG_RE.finditer(raw):
        text = raw[cursor:match.start()]
        if "<" in text or ">" in text:
            return ""
        pieces.append(_escape_text(text))
        closing, name, attrs = match.group(1), match.group(2).lower(), match.group(3)
        if name not in _ALLOWED_TAGS:
            return ""
        if closing:
            if attrs.strip():
                return ""
            pieces.append("</%s>" % name)
        else:
            rendered = _render_attrs(attrs)
            if rendered is None:
                return ""
            pieces.append("<%s%s>" % (name, rendered))
        cursor = match.end()
    tail = raw[cursor:]
    if "<" in tail or ">" in tail:
        return ""
    pieces.append(_escape_text(tail))
    cleaned = "".join(pieces)
    if "<svg" not in cleaned or "</svg>" not in cleaned:
        return ""
    return cleaned


def _escape_text(text: str) -> str:
    return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def _render_attrs(raw: str) -> str:
    self_closing = raw.rstrip().endswith("/")
    body = raw.rstrip()
    if self_closing:
        body = body[:-1]
    rendered = []
    consumed = 0
    for match in _ATTR_RE.finditer(body):
        if body[consumed:match.start()].strip():
            return None
        name = match.group(1).lower()
        value = match.group(2)
        if name.startswith("on") or name not in _CANON_ATTRS:
            return None
        if _UNSAFE_VALUE.search(value):
            return None
        rendered.append('%s="%s"' % (_CANON_ATTRS[name], value))
        consumed = match.end()
    if body[consumed:].strip():
        return None
    if not rendered:
        return ""
    return " " + " ".join(rendered)
