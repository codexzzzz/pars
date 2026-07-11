"""
Inline keyboard builders.
"""

from telegram import InlineKeyboardButton, InlineKeyboardMarkup

# ──────────────────────────────────────────────────────────────────────────────
# Main menu
# ──────────────────────────────────────────────────────────────────────────────

def main_menu_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [
            InlineKeyboardButton("🆕 Свежие подарки",   callback_data="recent"),
            InlineKeyboardButton("⚙️ Настройки",        callback_data="settings"),
        ],
        [
            InlineKeyboardButton("🔔 Вкл. слежение",   callback_data="track"),
            InlineKeyboardButton("🔕 Выкл. слежение",  callback_data="untrack"),
        ],
        [
            InlineKeyboardButton("🎨 Фильтр по цвету",  callback_data="filter_color"),
            InlineKeyboardButton("🖼 Фильтр по модели", callback_data="filter_model"),
        ],
        [
            InlineKeyboardButton("🗑 Сбросить фильтры", callback_data="filter_reset"),
        ],
    ])


# ──────────────────────────────────────────────────────────────────────────────
# Color picker
# ──────────────────────────────────────────────────────────────────────────────

COLORS = [
    ("🔴 Красный",    "Красный"),
    ("🟠 Оранжевый",  "Оранжевый"),
    ("🟡 Жёлтый",    "Жёлтый"),
    ("🟢 Зелёный",   "Зелёный"),
    ("🔵 Синий",     "Синий"),
    ("🟣 Фиолетовый","Фиолетовый"),
    ("⚫ Чёрный",    "Чёрный"),
    ("⚪ Белый",     "Белый"),
    ("🩷 Розовый",   "Розовый"),
    ("🩵 Голубой",   "Голубой"),
    ("🟤 Коричневый","Коричневый"),
    ("🌸 Персиковый","Персиковый"),
    ("🌊 Морской",   "Морской"),
    ("🍋 Лимонный",  "Лимонный"),
    ("🍇 Сиреневый", "Сиреневый"),
]


def colors_keyboard() -> InlineKeyboardMarkup:
    rows = []
    row  = []
    for label, value in COLORS:
        row.append(InlineKeyboardButton(label, callback_data=f"color:{value}"))
        if len(row) == 2:
            rows.append(row)
            row = []
    if row:
        rows.append(row)
    rows.append([InlineKeyboardButton("❌ Очистить фильтр", callback_data="color:clear")])
    rows.append([InlineKeyboardButton("« Назад",           callback_data="menu")])
    return InlineKeyboardMarkup(rows)


# ──────────────────────────────────────────────────────────────────────────────
# Model picker
# ──────────────────────────────────────────────────────────────────────────────

MODELS = [
    "Плюшевый медведь",  "Золотая рыбка",    "Торт",
    "Шампанское",        "Санта Клаус",       "Ёлка",
    "Сердце",            "Корона",            "Алмаз",
    "Ракета",            "Звезда",            "Цветок",
    "Котик",             "Собачка",           "Единорог",
    "Робот",             "Пришелец",          "Череп",
    "Огонь",             "Снежинка",
]


def models_keyboard() -> InlineKeyboardMarkup:
    rows = []
    row  = []
    for m in MODELS:
        row.append(InlineKeyboardButton(m, callback_data=f"model:{m}"))
        if len(row) == 2:
            rows.append(row)
            row = []
    if row:
        rows.append(row)
    rows.append([InlineKeyboardButton("✏️ Ввести вручную", callback_data="model:custom")])
    rows.append([InlineKeyboardButton("❌ Очистить фильтр", callback_data="model:clear")])
    rows.append([InlineKeyboardButton("« Назад",           callback_data="menu")])
    return InlineKeyboardMarkup(rows)


# ──────────────────────────────────────────────────────────────────────────────
# Misc
# ──────────────────────────────────────────────────────────────────────────────

def back_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([[
        InlineKeyboardButton("« Назад в меню", callback_data="menu")
    ]])
