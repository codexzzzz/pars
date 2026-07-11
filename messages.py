"""
Helpers for formatting gift messages.
"""

from typing import Optional


def format_gift_message(gift: dict, new: bool = False) -> str:
    header = "🆕 <b>Новый улучшенный подарок!</b>\n\n" if new else ""

    name  = gift.get("name") or "—"
    col   = gift.get("color") or "—"
    model = gift.get("model") or "—"
    price = gift.get("price_ton")
    url   = gift.get("url") or ""
    coll  = gift.get("collection") or "Telegram Gifts"
    sym   = gift.get("symbol") or ""

    price_str = f"<b>💎 Цена:</b> {_fmt_ton(price)}\n" if price else ""
    sym_str   = f"<b>✨ Символ:</b> {sym}\n" if sym else ""

    link = f'\n<a href="{url}">🔗 Открыть на Fragment</a>' if url else ""

    return (
        f"{header}"
        f"<b>🎁 {name}</b>\n"
        f"<b>🎨 Фон:</b> {col}\n"
        f"<b>🖼 Модель:</b> {model}\n"
        f"{sym_str}"
        f"{price_str}"
        f"<b>📦 Коллекция:</b> {coll}"
        f"{link}"
    )


def _fmt_ton(amount) -> str:
    if amount is None:
        return "—"
    try:
        ton = int(amount) / 1_000_000_000
        return f"{ton:,.2f} TON"
    except Exception:
        return str(amount)


def format_settings_message(user: dict) -> str:
    tracking = "✅ Включено" if user.get("tracking") else "❌ Выключено"
    f = user.get("filters") or {}
    color = f.get("color") or "не задан"
    model = f.get("model") or "не задана"
    return (
        "⚙️ <b>Ваши настройки</b>\n\n"
        f"<b>🔔 Отслеживание:</b> {tracking}\n"
        f"<b>🎨 Фильтр цвета:</b> {color}\n"
        f"<b>🖼 Фильтр модели:</b> {model}\n"
    )
