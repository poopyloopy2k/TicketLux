"""Имитация платёжного шлюза: проверка карты по алгоритму Луна и срока действия."""
from datetime import datetime, timezone

DECLINED_TEST_CARD = "4000000000000002"


def normalize_card(number: str) -> str:
    return "".join(ch for ch in number if ch.isdigit())


def luhn_valid(number: str) -> bool:
    digits = [int(ch) for ch in number]
    if len(digits) < 12:
        return False
    checksum = 0
    for index, digit in enumerate(reversed(digits)):
        if index % 2 == 1:
            digit *= 2
            if digit > 9:
                digit -= 9
        checksum += digit
    return checksum % 10 == 0


def expiry_valid(expiry: str) -> bool:
    try:
        month_text, year_text = expiry.split("/")
        month = int(month_text)
        year = 2000 + int(year_text)
    except ValueError:
        return False
    if not 1 <= month <= 12:
        return False
    now = datetime.now(timezone.utc)
    return (year, month) >= (now.year, now.month)


def charge(card_number: str, expiry: str) -> tuple[bool, str]:
    """Возвращает (успех, сообщение)."""
    number = normalize_card(card_number)
    if not luhn_valid(number):
        return False, "Некорректный номер карты"
    if not expiry_valid(expiry):
        return False, "Срок действия карты истёк или указан неверно"
    if number == DECLINED_TEST_CARD:
        return False, "Платёж отклонён банком-эмитентом"
    return True, "Платёж выполнен"
