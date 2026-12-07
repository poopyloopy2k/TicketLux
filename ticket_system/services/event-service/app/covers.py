import random
import textwrap
from xml.sax.saxutils import escape

PALETTES: dict[str, tuple[str, str, str]] = {
    "concert": ("#4c1d95", "#db2777", "КОНЦЕРТ"),
    "theatre": ("#7f1d1d", "#d97706", "ТЕАТР"),
    "standup": ("#0c4a6e", "#06b6d4", "СТЕНДАП"),
    "sport": ("#14532d", "#0d9488", "СПОРТ"),
    "exhibition": ("#312e81", "#c026d3", "ВЫСТАВКА"),
    "cinema": ("#111827", "#dc2626", "КИНО"),
    "workshop": ("#92400e", "#d97706", "МАСТЕР-КЛАСС"),
    "standup": ("#0c4a6e", "#06b6d4", "СТЕНДАП"),
}


def build_cover_svg(event_id: int, title: str, category: str, venue: str, city: str) -> str:
    """Генерирует обложку мероприятия в формате SVG (всегда доступна, без внешних ресурсов)."""
    color_a, color_b, label = PALETTES.get(category, ("#1e293b", "#6366f1", "СОБЫТИЕ"))
    rng = random.Random(event_id * 7919)

    shapes: list[str] = []
    for _ in range(9):
        cx = rng.randint(-40, 840)
        cy = rng.randint(-40, 490)
        radius = rng.randint(50, 190)
        opacity = rng.choice([0.06, 0.09, 0.12, 0.16])
        shapes.append(f'<circle cx="{cx}" cy="{cy}" r="{radius}" fill="#ffffff" fill-opacity="{opacity}"/>')

    lines = textwrap.wrap(title, width=22)[:3]
    title_nodes: list[str] = []
    start_y = 215 - (len(lines) - 1) * 28
    for index, line in enumerate(lines):
        y = start_y + index * 58
        title_nodes.append(
            f'<text x="48" y="{y}" font-family="Arial, Helvetica, sans-serif" font-size="46" '
            f'font-weight="700" fill="#ffffff">{escape(line)}</text>'
        )

    place = escape(f"{venue} · {city}")
    pill_width = 40 + len(label) * 15

    return (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 800 450" width="800" height="450">'
        '<defs>'
        '<linearGradient id="bg" x1="0" y1="0" x2="1" y2="1">'
        f'<stop offset="0" stop-color="{color_a}"/>'
        f'<stop offset="1" stop-color="{color_b}"/>'
        '</linearGradient>'
        '<linearGradient id="shade" x1="0" y1="0" x2="0" y2="1">'
        '<stop offset="0.45" stop-color="#000000" stop-opacity="0"/>'
        '<stop offset="1" stop-color="#000000" stop-opacity="0.55"/>'
        '</linearGradient>'
        '</defs>'
        '<rect width="800" height="450" fill="url(#bg)"/>'
        + "".join(shapes)
        + '<rect width="800" height="450" fill="url(#shade)"/>'
        f'<rect x="48" y="44" rx="16" ry="16" width="{pill_width}" height="34" fill="#ffffff" fill-opacity="0.22"/>'
        f'<text x="68" y="67" font-family="Arial, Helvetica, sans-serif" font-size="17" '
        f'font-weight="700" letter-spacing="2" fill="#ffffff">{escape(label)}</text>'
        + "".join(title_nodes)
        + f'<text x="48" y="404" font-family="Arial, Helvetica, sans-serif" font-size="22" '
        f'fill="#ffffff" fill-opacity="0.9">{place}</text>'
        '</svg>'
    )
