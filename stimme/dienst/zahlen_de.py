"""Deutsche Sprechform für Zahlen, Uhrzeiten, Daten und Einheiten.

Wird auf den fertigen Satz angewandt, bevor Qwen ihn spricht, z. B.
"Es ist jetzt 20:32 Uhr." -> "Es ist jetzt zwanzig Uhr zweiunddreißig."
Keine externen Abhängigkeiten.
"""

from __future__ import annotations

import re

_ONES = (
    "null", "eins", "zwei", "drei", "vier", "fünf", "sechs", "sieben", "acht", "neun",
    "zehn", "elf", "zwölf", "dreizehn", "vierzehn", "fünfzehn", "sechzehn", "siebzehn",
    "achtzehn", "neunzehn",
)
_TENS = {
    2: "zwanzig", 3: "dreißig", 4: "vierzig", 5: "fünfzig",
    6: "sechzig", 7: "siebzig", 8: "achtzig", 9: "neunzig",
}
_ORDINAL_STEM = {1: "ers", 3: "drit", 7: "sieb", 8: "ach"}
_MONTHS = (
    "Januar", "Jänner", "Februar", "März", "April", "Mai", "Juni", "Juli",
    "August", "September", "Oktober", "November", "Dezember",
)
# Endung der Ordnungszahl nach dem vorangehenden Wort ("am siebten", "der siebte").
_DATIVE_WORDS = {"am", "vom", "zum", "dem", "den", "beim", "seit"}
_NOMINATIVE_WORDS = {"der", "die", "das"}
_MAX_SPELLED = 10**9


def _below_100(n: int, *, final: bool) -> str:
    if n < 20:
        return "ein" if n == 1 and not final else _ONES[n]
    tens, ones = divmod(n, 10)
    if not ones:
        return _TENS[tens]
    return ("ein" if ones == 1 else _ONES[ones]) + "und" + _TENS[tens]


def _below_1000(n: int, *, final: bool) -> str:
    hundreds, rest = divmod(n, 100)
    head = ""
    if hundreds:
        head = ("" if hundreds == 1 else _ONES[hundreds]) + "hundert"
    if not rest:
        return head
    return head + _below_100(rest, final=final)


def number_words(n: int) -> str:
    """Ganze Zahl >= 0 als deutsches Zahlwort ("2026" -> "zweitausendsechsundzwanzig")."""
    if n < 0:
        return "minus " + number_words(-n)
    if n == 0:
        return "null"
    if n >= _MAX_SPELLED:
        return " ".join(_ONES[int(d)] for d in str(n))
    millions, rest = divmod(n, 1_000_000)
    thousands, units = divmod(rest, 1000)
    parts = []
    if millions:
        parts.append("eine Million" if millions == 1 else _below_1000(millions, final=False) + " Millionen")
    words = ""
    if thousands:
        words = ("" if thousands == 1 else _below_1000(thousands, final=False)) + "tausend"
    if units:
        words += _below_1000(units, final=True)
    if words:
        parts.append(words)
    return " ".join(parts)


def ordinal_words(n: int, ending: str = "ter") -> str:
    """Ordnungszahl mit Endung "ter", "te" oder "ten" ("7" -> "siebter")."""
    if n in _ORDINAL_STEM:
        stem = _ORDINAL_STEM[n]
    elif n < 20:
        stem = number_words(n)
    else:
        stem = number_words(n) + "s"
    return stem + ending


def _ordinal_ending(before: str) -> str:
    words = before.split()
    previous = words[-1].lower().strip("„\"'(") if words else ""
    if previous in _DATIVE_WORDS:
        return "ten"
    if previous in _NOMINATIVE_WORDS:
        return "te"
    return "ter"


def _digits(text: str) -> str:
    return " ".join(_ONES[int(d)] for d in text)


_RANGE = re.compile(r"(?<=\d)\s*[–-]\s*(?=\d)")
_TIME = re.compile(r"(?<![\d:,.])([01]?\d|2[0-3]):([0-5]\d)(?![\d:])(?:\s*Uhr\b)?")
_DATE = re.compile(
    r"(?<![\d,.])(0?[1-9]|[12]\d|3[01])\.(0?[1-9]|1[0-2])\.(?:\s?(\d{4}|\d{2})\b)?"
)
_DAY_MONTH = re.compile(
    r"(?<![\d,.])(0?[1-9]|[12]\d|3[01])\.(?=\s+(?:" + "|".join(_MONTHS) + r")\b)"
)
_SIGN = re.compile(r"(^|[\s(\[„\"'/])[-−–](?=\d)")
_THOUSANDS = re.compile(r"(?<![\d,.])(\d{1,3}(?:\.\d{3})+)(?![\d,]|\.\d)")
_DECIMAL = re.compile(r"(?<![\d,.])(\d+)[,.](\d+)(?![\d,]|\.\d)")
_CELSIUS = re.compile(r"\s*°\s*C\b")
_DEGREE = re.compile(r"\s*°")
_PERCENT = re.compile(r"\s*%")
_INTEGER = re.compile(r"\d+")


def _time(match: re.Match[str]) -> str:
    hour, minute = int(match[1]), int(match[2])
    spoken = ("ein" if hour == 1 else number_words(hour)) + " Uhr"
    return spoken + (" " + number_words(minute) if minute else "")


def _date(match: re.Match[str]) -> str:
    ending = _ordinal_ending(match.string[: match.start()])
    spoken = ordinal_words(int(match[1]), ending) + " " + ordinal_words(int(match[2]), ending).capitalize()
    if match[3]:
        spoken += " " + number_words(int(match[3]))
    return spoken


def _day(match: re.Match[str]) -> str:
    return ordinal_words(int(match[1]), _ordinal_ending(match.string[: match.start()]))


def _decimal(match: re.Match[str]) -> str:
    return number_words(int(match[1])) + " Komma " + _digits(match[2])


def speak_numbers(text: str) -> str:
    """Schreibt Zahlen, Uhrzeiten, Daten und Einheiten für die Sprachausgabe aus."""
    if not any(c.isdigit() or c in "%°" for c in text):
        return text
    text = _RANGE.sub(" bis ", text)
    text = _TIME.sub(_time, text)
    text = _DATE.sub(_date, text)
    text = _DAY_MONTH.sub(_day, text)
    text = _SIGN.sub(r"\1minus ", text)
    text = _THOUSANDS.sub(lambda m: m[1].replace(".", ""), text)
    text = _DECIMAL.sub(_decimal, text)
    text = _CELSIUS.sub(" Grad", text)
    text = _DEGREE.sub(" Grad", text)
    text = _PERCENT.sub(" Prozent", text)
    text = _INTEGER.sub(lambda m: number_words(int(m[0])), text)
    return " ".join(text.split())
