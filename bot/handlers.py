import logging
from datetime import datetime

from aiogram import Router, F, Bot
from aiogram.types import (
    Message,
    BusinessConnection,
    BusinessMessagesDeleted,
    InlineKeyboardMarkup,
    InlineKeyboardButton,
    WebAppInfo,
)
from aiogram.filters import Command

from config import OWNER_ID, WEBAPP_URL
from database import (
    save_connection,
    save_message,
    get_message,
    mark_deleted,
)
from bot.media import extract_and_download_media

logger = logging.getLogger(__name__)
router = Router()


def webapp_keyboard():
    if not WEBAPP_URL:
        return None
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(
            text="📂 Открыть архив",
            web_app=WebAppInfo(url=WEBAPP_URL)
        )]
    ])


# ==================== Business Connection ====================

@router.business_connection()
async def on_business_connection(event: BusinessConnection, bot: Bot):
    await save_connection(
        connection_id=event.id,
        user_id=event.user.id,
        user_name=event.user.full_name,
        is_enabled=event.is_enabled,
    )

    status = "подключён ✅" if event.is_enabled else "отключён ❌"
    text = (
        f"🔗 <b>Business-подключение {status}</b>\n\n"
        f"Пользователь: <b>{event.user.full_name}</b>\n"
        f"ID: <code>{event.user.id}</code>\n"
        f"Connection ID: <code>{event.id}</code>"
    )
    try:
        await bot.send_message(OWNER_ID, text, parse_mode="HTML", reply_markup=webapp_keyboard())
    except Exception as e:
        logger.error(f"Cannot notify owner: {e}")


# ==================== New Business Message ====================

@router.business_message()
async def on_business_message(message: Message, bot: Bot):
    content_type, file_id, local_path, is_view_once = await extract_and_download_media(bot, message)

    from_user = message.from_user
    name = from_user.full_name if from_user else "Unknown"
    user_id = from_user.id if from_user else None
    text = message.text or None
    caption = message.caption or None

    await save_message(
        chat_id=message.chat.id,
        message_id=message.message_id,
        business_connection_id=message.business_connection_id,
        from_user_id=user_id,
        from_user_name=name,
        content_type=content_type,
        text=text,
        caption=caption,
        file_id=file_id,
        local_path=local_path,
        is_view_once=is_view_once,
    )

    if is_view_once:
        try:
            await bot.send_message(
                OWNER_ID,
                f"👁 <b>Получено исчезающее медиа</b>\n"
                f"От: <b>{name}</b>\n"
                f"Тип: {content_type}\n"
                f"{'✅ Файл сохранён' if local_path else '⚠️ Не удалось скачать (ограничение Telegram)'}",
                parse_mode="HTML"
            )
        except Exception:
            pass


# ==================== Edited Business Message ====================

@router.edited_business_message()
async def on_edited_business_message(message: Message, bot: Bot):
    old = await get_message(message.chat.id, message.message_id)
    original_text = None
    if old:
        original_text = old.get("text") or old.get("caption")

    content_type, file_id, local_path, is_view_once = await extract_and_download_media(bot, message)

    from_user = message.from_user
    name = from_user.full_name if from_user else (old.get("from_user_name") if old else "Unknown")
    user_id = from_user.id if from_user else (old.get("from_user_id") if old else None)
    new_text = message.text or message.caption or None

    await save_message(
        chat_id=message.chat.id,
        message_id=message.message_id,
        business_connection_id=message.business_connection_id,
        from_user_id=user_id,
        from_user_name=name,
        content_type=content_type,
        text=message.text,
        caption=message.caption,
        file_id=file_id,
        local_path=local_path,
        is_view_once=is_view_once,
        is_edited=True,
        original_text=original_text,
        edit_date=datetime.now().isoformat(),
    )

    old_display = original_text or "[медиа]"
    new_display = new_text or "[медиа]"

    text = (
        f"✏️ <b>Сообщение отредактировано</b>\n\n"
        f"От: <b>{name}</b>\n"
        f"Чат: <code>{message.chat.id}</code>\n\n"
        f"<b>Было:</b>\n{old_display[:500]}\n\n"
        f"<b>Стало:</b>\n{new_display[:500]}"
    )
    try:
        await bot.send_message(OWNER_ID, text, parse_mode="HTML", reply_markup=webapp_keyboard())
    except Exception as e:
        logger.error(f"Cannot notify about edit: {e}")


# ==================== Deleted Business Messages ====================

@router.deleted_business_messages()
async def on_deleted_business_messages(event: BusinessMessagesDeleted, bot: Bot):
    chat_id = event.chat.id

    for msg_id in event.message_ids:
        row = await get_message(chat_id, msg_id)
        await mark_deleted(chat_id, msg_id)

        if not row:
            try:
                await bot.send_message(
                    OWNER_ID,
                    f"🗑 Удалено сообщение #{msg_id}\n"
                    f"(не было в архиве)\n"
                    f"Чат: <code>{chat_id}</code>",
                    parse_mode="HTML"
                )
            except Exception:
                pass
            continue

        name = row.get("from_user_name") or "Unknown"
        content_type = row.get("content_type") or "text"
        text = row.get("text") or ""
        caption = row.get("caption") or ""
        file_id = row.get("file_id")
        date = row.get("date") or ""
        is_view_once = row.get("is_view_once")

        header = (
            f"🗑 <b>Удалено сообщение</b>\n"
            f"От: <b>{name}</b>\n"
            f"Чат: <code>{chat_id}</code>\n"
            f"Время: {date}\n"
        )
        if is_view_once:
            header += "👁 <i>Было исчезающим медиа</i>\n"
        header += "\n"

        try:
            if content_type == "text" or (text and not file_id):
                await bot.send_message(OWNER_ID, header + (text or caption or ""), parse_mode="HTML")
            elif content_type == "photo" and file_id:
                await bot.send_photo(OWNER_ID, file_id, caption=header + (caption or ""), parse_mode="HTML")
            elif content_type == "video" and file_id:
                await bot.send_video(OWNER_ID, file_id, caption=header + (caption or ""), parse_mode="HTML")
            elif content_type == "document" and file_id:
                await bot.send_document(OWNER_ID, file_id, caption=header + (caption or ""), parse_mode="HTML")
            elif content_type == "voice" and file_id:
                await bot.send_voice(OWNER_ID, file_id, caption=header, parse_mode="HTML")
            elif content_type == "video_note" and file_id:
                await bot.send_message(OWNER_ID, header + "📹 Кружок (video note)", parse_mode="HTML")
                await bot.send_video_note(OWNER_ID, file_id)
            elif content_type == "audio" and file_id:
                await bot.send_audio(OWNER_ID, file_id, caption=header, parse_mode="HTML")
            elif content_type == "sticker" and file_id:
                await bot.send_message(OWNER_ID, header + "Стикер:", parse_mode="HTML")
                await bot.send_sticker(OWNER_ID, file_id)
            elif content_type == "animation" and file_id:
                await bot.send_animation(OWNER_ID, file_id, caption=header + (caption or ""), parse_mode="HTML")
            else:
                await bot.send_message(OWNER_ID, header + (text or caption or f"[{content_type}]"), parse_mode="HTML")
        except Exception as e:
            try:
                await bot.send_message(
                    OWNER_ID,
                    f"{header}Не удалось переслать медиа: {e}\n"
                    f"Текст: {text or caption or '—'}",
                    parse_mode="HTML"
                )
            except Exception:
                pass


# ==================== Commands ====================

@router.message(Command("start"))
async def cmd_start(message: Message):
    if message.from_user.id != OWNER_ID:
        await message.answer("Этот бот предназначен для владельца бизнес-аккаунта.")
        return

    text = (
        "🤖 <b>Business Logger Bot</b>\n\n"
        "Бот готов к работе.\n\n"
        "<b>Как подключить:</b>\n"
        "1. Открой @BotFather → выбери бота → Bot Settings → Business\n"
        "2. Включи Business Mode\n"
        "3. В Telegram: Настройки → Telegram Business → Чат-боты → добавь этого бота\n\n"
        "После подключения все сообщения, правки и удаления будут сохраняться.\n"
        "Исчезающие медиа скачиваются сразу при получении (если Telegram позволяет)."
    )
    await message.answer(text, parse_mode="HTML", reply_markup=webapp_keyboard())


@router.message(Command("app"))
async def cmd_app(message: Message):
    if message.from_user.id != OWNER_ID:
        return
    if not WEBAPP_URL:
        await message.answer("WEBAPP_URL не задан. Укажи его в переменных окружения после деплоя.")
        return
    await message.answer("📂 Открыть архив сообщений:", reply_markup=webapp_keyboard())


@router.message(Command("stats"))
async def cmd_stats(message: Message):
    if message.from_user.id != OWNER_ID:
        return
    from database import get_stats
    s = await get_stats()
    text = (
        f"📊 <b>Статистика</b>\n\n"
        f"Всего сообщений: <b>{s['total']}</b>\n"
        f"Удалённых: <b>{s['deleted']}</b>\n"
        f"Отредактированных: <b>{s['edited']}</b>\n"
        f"С медиа: <b>{s['media']}</b>\n"
        f"Исчезающих: <b>{s['view_once']}</b>\n"
        f"Активных подключений: <b>{s['connections']}</b>"
    )
    await message.answer(text, parse_mode="HTML", reply_markup=webapp_keyboard())
