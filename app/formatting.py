"""Pure display helpers. No Streamlit or network access, so they are easy to test."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation

IST = timezone(timedelta(hours=5, minutes=30))
MONTHS = {
    "English": ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"],
    "Hindi": ["जनवरी", "फ़रवरी", "मार्च", "अप्रैल", "मई", "जून", "जुलाई", "अगस्त", "सितंबर", "अक्तूबर", "नवंबर", "दिसंबर"],
}


def inr(value) -> str:
    """Format with Indian digit grouping, e.g. ₹12,34,567.00."""
    try:
        amount = Decimal(str(value)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    except (InvalidOperation, ValueError):
        return "₹—"
    if not amount.is_finite():
        return "₹—"
    sign = "-" if amount < 0 else ""
    whole, paise = f"{abs(amount):.2f}".split(".")
    head, tail = whole[:-3], whole[-3:]
    groups = []
    while head:
        groups.insert(0, head[-2:])
        head = head[:-2]
    return f"{sign}₹{','.join(groups + [tail])}.{paise}"


def when(value, language: str) -> str:
    """Show API timestamps (UTC in both SQLite and PostgreSQL) in India time."""
    try:
        moment = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except ValueError:
        return str(value or "")
    if moment.tzinfo is None:
        moment = moment.replace(tzinfo=timezone.utc)
    moment = moment.astimezone(IST)
    month = MONTHS.get(language, MONTHS["English"])[moment.month - 1]
    hour = moment.hour % 12 or 12
    half = "am" if moment.hour < 12 else "pm"
    return f"{moment.day} {month} {moment.year}, {hour}:{moment.minute:02d} {half} IST"


def spreadsheet_safe(value) -> str:
    text = str(value if value is not None else "")
    return "'" + text if text.lstrip().startswith(("=", "+", "-", "@", "\t", "\r")) else text


def reviewed_csv(rows: list[dict]) -> str:
    """CSV of the lines currently on screen. Columns match the earlier export."""
    def quoted(value) -> str:
        return '"' + spreadsheet_safe(value).replace('"', '""') + '"'

    lines = ["description,amount_inr,category,confidence,review_required"]
    lines += [f"{quoted(r['description'])},{r['amount']},{quoted(r['category'])},{r['confidence']},{r['review_required']}"
              for r in rows]
    return "\n".join(lines)
