"""A small set of glossy 3D-style icons, drawn as SVG (no images or emoji needed)."""
import itertools
from urllib.parse import quote

_ids = itertools.count(1)

# name: (light colour, dark colour) of the tile
THEMES = {
    "home": ("#b4a3ff", "#5b3fe0"), "research": ("#c4a5ff", "#6d28d9"), "library": ("#6ee7b7", "#059669"),
    "about": ("#67e8f9", "#0e7490"), "settings": ("#cbd5e1", "#475569"), "sparkle": ("#f9a8d4", "#db2777"),
    "compare": ("#fdba74", "#ea580c"), "export": ("#7dd3fc", "#2563eb"), "bolt": ("#fde68a", "#d97706"),
    "shield": ("#5eead4", "#0d9488"), "doc": ("#a5b4fc", "#4338ca"), "user": ("#93c5fd", "#4f46e5"),
}


def _glyph(name: str, c: str, hole: str) -> str:
    stroke = f'<g fill="none" stroke="{c}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
    if name == "home":
        return stroke + '<path d="M3 11 12 3l9 8"/><path d="M5 10v10h5v-6h4v6h5V10"/></g>'
    if name == "research":
        return stroke + '<circle cx="10.5" cy="10.5" r="6.5"/><path d="m15.5 15.5 5.5 5.5"/></g>'
    if name == "library":
        return stroke + ('<rect x="3.5" y="4" width="4.5" height="16" rx="1"/><rect x="10" y="4" width="4.5" height="16" rx="1"/>'
                         '<path d="m16.2 5.6 4.2 1.1-3.6 13.3-4.2-1.1z"/></g>')
    if name == "compare":
        return stroke + ('<path d="M12 4v15M7 20h10M5 7h14"/><path d="M5 7 2.5 13.5a2.6 2.6 0 0 0 5 0z"/>'
                         '<path d="m19 7-2.5 6.5a2.6 2.6 0 0 0 5 0z"/></g>')
    if name == "export":
        return stroke + '<path d="M12 4v11"/><path d="m7 11 5 5 5-5"/><path d="M5 20h14"/></g>'
    if name == "about":
        return stroke + f'<circle cx="12" cy="12" r="9"/><path d="M12 11v5.5"/></g><circle cx="12" cy="7.6" r="1.2" fill="{c}"/>'
    if name == "settings":
        teeth = "".join(f'<rect x="10.5" y="2" width="3" height="5" rx="1" transform="rotate({a} 12 12)"/>' for a in range(0, 360, 45))
        return f'<g fill="{c}">{teeth}<circle cx="12" cy="12" r="7"/></g><circle cx="12" cy="12" r="3" fill="{hole}"/>'
    if name == "sparkle":
        return (f'<path fill="{c}" d="M12 2.5 14.3 9.7 21.5 12 14.3 14.3 12 21.5 9.7 14.3 2.5 12 9.7 9.7z"/>'
                f'<path fill="{c}" d="M19 2.5l.8 2.2 2.2.8-2.2.8-.8 2.2-.8-2.2-2.2-.8 2.2-.8z"/>')
    if name == "bolt":
        return f'<path d="M13 2.5 5 13.5h6.5l-1 8L19 10h-6.5z" fill="{c}" stroke="{c}" stroke-width="1.4" stroke-linejoin="round"/>'
    if name == "shield":
        return stroke + '<path d="M12 3 5 6v6c0 4.5 3 7.5 7 9 4-1.5 7-4.5 7-9V6z"/><path d="m9 12 2.2 2.2L15.5 10"/></g>'
    if name == "user":
        return stroke + '<circle cx="12" cy="8" r="4"/><path d="M4.5 21a7.5 7.5 0 0 1 15 0"/></g>'
    if name == "doc":
        return stroke + '<path d="M7 3h7l4 4v14H7z"/><path d="M14 3v4h4"/><path d="M10 13h5M10 17h5"/></g>'
    raise KeyError(name)


def icon(name: str, size: int = 40) -> str:
    """Return an inline SVG string: a glossy rounded tile with a white symbol."""
    n = next(_ids)
    light, dark = THEMES[name]
    height = round(size * 46 / 44)
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 44 46" width="{size}" height="{height}" aria-hidden="true" focusable="false">'
        f'<defs><linearGradient id="b{n}" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{light}"/><stop offset="1" stop-color="{dark}"/></linearGradient>'
        f'<linearGradient id="h{n}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#fff" stop-opacity=".65"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>'
        f'<linearGradient id="s{n}" x1="0" y1="0" x2="0" y2="1"><stop offset=".55" stop-color="#000" stop-opacity="0"/><stop offset="1" stop-color="#000" stop-opacity=".3"/></linearGradient>'
        f'<filter id="d{n}" x="-30%" y="-30%" width="160%" height="170%"><feDropShadow dx="0" dy="3" stdDeviation="2.4" flood-color="{dark}" flood-opacity=".65"/></filter></defs>'
        f'<rect x="3" y="2" width="38" height="38" rx="11" fill="url(#b{n})" filter="url(#d{n})"/>'
        f'<rect x="3" y="2" width="38" height="38" rx="11" fill="url(#s{n})"/>'
        f'<path d="M3 13A11 11 0 0 1 14 2H30A11 11 0 0 1 41 13V19Q22 27 3 19Z" fill="url(#h{n})"/>'
        f'<rect x="3.6" y="2.6" width="36.8" height="36.8" rx="10.4" fill="none" stroke="#fff" stroke-opacity=".35"/>'
        f'<g transform="translate(10 11.4)" opacity=".3">{_glyph(name, "#000", "#000")}</g>'
        f'<g transform="translate(10 10)">{_glyph(name, "#fff", dark)}</g></svg>'
    )


def data_uri(name: str, size: int = 32) -> str:
    """The same icon as a data address, for use in CSS backgrounds."""
    return "data:image/svg+xml;utf8," + quote(icon(name, size))
