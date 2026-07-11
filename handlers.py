"""
Telegram bot command and callback handlers.
"""

import logging
from telegram import Update
from telegram.ext import ContextTypes

from bot.keyboards import (
    main_menu_keyboard, colors_keyboard, models_keyboard, back_keyboard
)
from bot.messages import format_gift_message, format_settings_message
from parser.fragment import fetch_recent_gifts

logger = logging.getLogger(__name__)

WELCOME = (
    "👋 <b>Привет! Я бот-парсер улучшенных подарков Telegram.</b>\n\n"
    "Я ищу самые свежие NFT-подарки на Fragment и Getgems,\n"
    "умею фильтровать по цвету фона и модели,\n"
    "и мгновенно уведомлю тебя о новых улучшенных подарках.\n\n"
    "Выбери действие ниже 👇"
)

HELP_TEXT = (
    "📖 <b>Команды</b>\n\n"
    "/start — главное меню\n"
    "/recent — свежие улучшенные подарки\n"
    "/track — включить уведомления о новых подарках\n"
    "/untrack — выключить уведомления\n"
    "/filter — настроить фильтры (цвет, модель)\n"
    "/settings — текущие настройки\n"
    "/help — эта справка\n\n"
    "💡 <b>Фильтры</b> применяются при поиске <i>и</i> при уведомлениях.\n"
    "Если фильтры не заданы — показываются все подарки."
)


# ──────────────────────────────────────────────────────────────────────────────
# Commands
# ──────────────────────────────────────────────────────────────────────────────

async def start_handler(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    db = ctx.bot_data["db"]
    db.ensure_user(update.effective_chat.id)
    await update.message.reply_text(WELCOME, parse_mode="HTML",
                                    reply_markup=main_menu_keyboard())


async def help_handler(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(HELP_TEXT, parse_mode="HTML",
                                    reply_markup=back_keyboard())


async def recent_handler(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    db   = ctx.bot_data["db"]
    user = db.ensure_user(update.effective_chat.id)
    filters = user.get("filters") or {}
    await _send_recent(update, ctx, filters, via_command=True)


async def track_handler(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    db = ctx.bot_data["db"]
    db.set_tracking(update.effective_chat.id, True)
    await update.message.reply_text(
        "🔔 <b>Отслеживание включено!</b>\n"
        "Я буду уведомлять тебя о новых улучшенных подарках.",
        parse_mode="HTML", reply_markup=back_keyboard()
    )


async def untrack_handler(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    db = ctx.bot_data["db"]
    db.set_tracking(update.effective_chat.id, False)
    await update.message.reply_text(
        "🔕 <b>Отслеживание выключено.</b>",
        parse_mode="HTML", reply_markup=back_keyboard()
    )


async def filter_handler(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "🔧 <b>Настройка фильтров</b>\n\nВыбери, что хочешь отфильтровать:",
        parse_mode="HTML",
        reply_markup=_filter_choice_keyboard()
    )


async def settings_handler(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    db   = ctx.bot_data["db"]
    user = db.ensure_user(update.effective_chat.id)
    await update.message.reply_text(
        format_settings_message(user), parse_mode="HTML",
        reply_markup=main_menu_keyboard()
    )


async def text_handler(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    """Handle free-text input for custom model name."""
    if ctx.user_data.get("awaiting_model"):
        ctx.user_data["awaiting_model"] = False
        model = update.message.text.strip()
        db = ctx.bot_data["db"]
        db.set_filter(update.effective_chat.id, "model", model)
        await update.message.reply_text(
            f"✅ Фильтр по модели установлен: <b>{model}</b>",
            parse_mode="HTML", reply_markup=main_menu_keyboard()
        )
    else:
        await update.message.reply_text(
            "Воспользуйся командами ниже или /help.",
            reply_markup=main_menu_keyboard()
        )


# ──────────────────────────────────────────────────────────────────────────────
# Callbacks
# ──────────────────────────────────────────────────────────────────────────────

async def callback_handler(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    data = query.data
    db   = ctx.bot_data["db"]
    chat = query.message.chat_id

    # ── Navigation ──────────────────────────────────────────
    if data == "menu":
        await query.edit_message_text(
            WELCOME, parse_mode="HTML", reply_markup=main_menu_keyboard()
        )

    elif data == "settings":
        user = db.ensure_user(chat)
        await query.edit_message_text(
            format_settings_message(user), parse_mode="HTML",
            reply_markup=main_menu_keyboard()
        )

    # ── Recent gifts ────────────────────────────────────────
    elif data == "recent":
        user    = db.ensure_user(chat)
        filters = user.get("filters") or {}
        await query.edit_message_text(
            "⏳ Загружаю свежие подарки…", parse_mode="HTML"
        )
        await _send_recent(update, ctx, filters, via_command=False,
                           message=query.message)

    # ── Tracking ────────────────────────────────────────────
    elif data == "track":
        db.set_tracking(chat, True)
        await query.edit_message_text(
            "🔔 <b>Отслеживание включено!</b>\n"
            "Я буду уведомлять тебя о новых улучшенных подарках.",
            parse_mode="HTML", reply_markup=back_keyboard()
        )

    elif data == "untrack":
        db.set_tracking(chat, False)
        await query.edit_message_text(
            "🔕 <b>Отслеживание выключено.</b>",
            parse_mode="HTML", reply_markup=back_keyboard()
        )

    # ── Filter navigation ───────────────────────────────────
    elif data == "filter_color":
        await query.edit_message_text(
            "🎨 <b>Выбери цвет фона подарка:</b>",
            parse_mode="HTML", reply_markup=colors_keyboard()
        )

    elif data == "filter_model":
        await query.edit_message_text(
            "🖼 <b>Выбери модель NFT-подарка:</b>",
            parse_mode="HTML", reply_markup=models_keyboard()
        )

    elif data == "filter_reset":
        db.set_filter(chat, "color", None)
        db.set_filter(chat, "model", None)
        await query.edit_message_text(
            "🗑 <b>Фильтры сброшены.</b>",
            parse_mode="HTML", reply_markup=main_menu_keyboard()
        )

    # ── Color selection ─────────────────────────────────────
    elif data.startswith("color:"):
        value = data[6:]
        if value == "clear":
            db.set_filter(chat, "color", None)
            await query.edit_message_text(
                "✅ Фильтр по цвету <b>очищен</b>.",
                parse_mode="HTML", reply_markup=main_menu_keyboard()
            )
        else:
            db.set_filter(chat, "color", value)
            await query.edit_message_text(
                f"✅ Фильтр по цвету: <b>{value}</b>",
                parse_mode="HTML", reply_markup=main_menu_keyboard()
            )

    # ── Model selection ─────────────────────────────────────
    elif data.startswith("model:"):
        value = data[6:]
        if value == "clear":
            db.set_filter(chat, "model", None)
            await query.edit_message_text(
                "✅ Фильтр по модели <b>очищен</b>.",
                parse_mode="HTML", reply_markup=main_menu_keyboard()
            )
        elif value == "custom":
            ctx.user_data["awaiting_model"] = True
            await query.edit_message_text(
                "✏️ Введи название модели вручную (например: <i>Плюшевый медведь</i>):",
                parse_mode="HTML"
            )
        else:
            db.set_filter(chat, "model", value)
            await query.edit_message_text(
                f"✅ Фильтр по модели: <b>{value}</b>",
                parse_mode="HTML", reply_markup=main_menu_keyboard()
            )


# ──────────────────────────────────────────────────────────────────────────────
# Helpers
# ──────────────────────────────────────────────────────────────────────────────

def _filter_choice_keyboard():
    from telegram import InlineKeyboardButton, InlineKeyboardMarkup
    return InlineKeyboardMarkup([
        [
            InlineKeyboardButton("🎨 Цвет фона",    callback_data="filter_color"),
            InlineKeyboardButton("🖼 Модель NFT",    callback_data="filter_model"),
        ],
        [InlineKeyboardButton("🗑 Сбросить всё",    callback_data="filter_reset")],
        [InlineKeyboardButton("« Назад",            callback_data="menu")],
    ])


async def _send_recent(update, ctx, filters, *, via_command: bool, message=None):
    color = filters.get("color")
    model = filters.get("model")

    try:
        gifts = await fetch_recent_gifts(limit=10, color_filter=color,
                                         model_filter=model)
    except Exception as exc:
        logger.error("fetch_recent_gifts error: %s", exc)
        gifts = []

    if not gifts:
        text = (
            "😔 Подарки не найдены.\n"
            "Попробуй сбросить фильтры командой /filter → Сбросить всё."
        )
        if via_command:
            await update.message.reply_text(text, reply_markup=back_keyboard())
        else:
            await message.edit_text(text, reply_markup=back_keyboard())
        return

    header = "🎁 <b>Последние улучшенные подарки</b>"
    if color or model:
        parts = []
        if color: parts.append(f"цвет: {color}")
        if model: parts.append(f"модель: {model}")
        header += f"\n<i>Фильтры: {', '.join(parts)}</i>"

    if via_command:
        await update.message.reply_text(header, parse_mode="HTML")
    else:
        await message.edit_text(header, parse_mode="HTML")

    bot = ctx.bot
    chat_id = (update.message or message).chat_id
    for gift in gifts:
        text = format_gift_message(gift)
        try:
            if gift.get("image"):
                await bot.send_photo(chat_id=chat_id, photo=gift["image"],
                                     caption=text, parse_mode="HTML")
            else:
                await bot.send_message(chat_id=chat_id, text=text,
                                       parse_mode="HTML",
                                       disable_web_page_preview=False)
        except Exception as exc:
            logger.warning("send gift card error: %s", exc)
            await bot.send_message(chat_id=chat_id, text=text,
                                   parse_mode="HTML")

    await bot.send_message(chat_id=chat_id,
                           text=f"✅ Показано <b>{len(gifts)}</b> подарков.",
                           parse_mode="HTML",
                           reply_markup=main_menu_keyboard())
