import math

CATEGORY_LABELS: dict[str, str] = {
    "concert": "Концерты",
    "theatre": "Театр",
    "standup": "Стендап",
    "sport": "Спорт",
    "exhibition": "Выставки",
    "cinema": "Кино и фестивали",
    "workshop": "Мастер-классы",
}

ZONE_LABELS: dict[str, str] = {
    "fan_zone": "Фан-зона / танцпол",
    "vip": "VIP-ложа",
    "parter": "Партер",
    "amphitheater": "Амфитеатр",
    "mezzanine": "Бельэтаж",
    "balcony": "Балкон",
    "north": "Северная трибуна",
    "south": "Южная трибуна",
    "premium": "Премиум-ряды",
    "stalls": "Основной зал",
    "rear": "Верхние ряды",
    "tables": "Столы",
    "lecture": "Лекторий",
    "free": "Свободная рассадка",
}

ZONE_COLORS: dict[str, str] = {
    "fan_zone": "#f97316",
    "vip": "#f59e0b",
    "parter": "#8b5cf6",
    "amphitheater": "#14b8a6",
    "mezzanine": "#8b5cf6",
    "balcony": "#14b8a6",
    "north": "#2563eb",
    "south": "#0d9488",
    "premium": "#f59e0b",
    "stalls": "#8b5cf6",
    "rear": "#14b8a6",
    "tables": "#d97706",
    "lecture": "#8b5cf6",
    "free": "#14b8a6",
}

ZONE_MULTIPLIERS: dict[str, float] = {
    "fan_zone": 1.15,
    "vip": 2.2,
    "parter": 1.4,
    "amphitheater": 1.0,
    "mezzanine": 1.35,
    "balcony": 1.0,
    "north": 1.25,
    "south": 1.0,
    "premium": 1.5,
    "stalls": 1.2,
    "rear": 1.0,
    "tables": 1.3,
    "lecture": 1.1,
    "free": 1.0,
}


def zone_for_row(row: int, total_rows: int, category: str = "concert") -> str:
    """Возвращает физическую зону места с учётом формата мероприятия."""
    concert_front = max(2, math.ceil(total_rows * 0.18))
    middle = max(concert_front + 1, math.ceil(total_rows * 0.6))
    if category in {"concert", "standup"}:
        if row <= concert_front:
            return "fan_zone"
        return "parter" if row <= middle else "amphitheater"
    if category == "theatre":
        if row <= math.ceil(total_rows * 0.45):
            return "parter"
        return "mezzanine" if row <= math.ceil(total_rows * 0.72) else "balcony"
    if category == "sport":
        if row <= 2:
            return "vip"
        return "north" if row <= math.ceil(total_rows * 0.6) else "south"
    if category == "cinema":
        if row <= 2:
            return "premium"
        return "stalls" if row <= math.ceil(total_rows * 0.65) else "rear"
    if category in {"exhibition", "workshop"}:
        if row <= 2:
            return "tables"
        return "lecture" if row <= math.ceil(total_rows * 0.65) else "free"
    if row <= 2:
        return "vip"
    return "parter" if row <= middle else "amphitheater"


LAYOUT_BY_CATEGORY: dict[str, str] = {
    "concert": "concert", "standup": "concert", "theatre": "theatre",
    "sport": "stadium", "cinema": "cinema",
    "exhibition": "free_seating", "workshop": "free_seating",
}

def layout_for_category(category: str) -> str:
    return LAYOUT_BY_CATEGORY.get(category, "concert")
