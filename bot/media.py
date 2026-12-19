import os
import logging
from datetime import datetime
from aiogram import Bot
from aiogram.types import Message

from config import MEDIA_DIR

logger = logging.getLogger(__name__)


async def extract_and_download_media(bot: Bot, message: Message) -> tuple[str, str | None, str | None, bool]:
    """
    Извлекает тип медиа, file_id и скачивает файл.
    Возвращает: (content_type, file_id, local_path, is_view_once)
    """
    file_id = None
    content_type = message.content_type or "text"
    extension = ""
    is_view_once = False

    # View-once / has_protected_content
    if getattr(message, "has_protected_content", False):
        is_view_once = True

    # Проверяем has_media_spoiler (иногда используется для view-once)
    if message.photo and getattr(message, "has_media_spoiler", False):
        is_view_once = True

    if message.photo:
        file_id = message.photo[-1].file_id
        content_type = "photo"
        extension = ".jpg"
        # В новых версиях API view-once фото могут приходить как photo с флагом
    elif message.video:
        file_id = message.video.file_id
        content_type = "video"
        extension = ".mp4"
        if getattr(message.video, "has_spoiler", False):
            is_view_once = True
    elif message.video_note:
        file_id = message.video_note.file_id
        content_type = "video_note"
        extension = ".mp4"
    elif message.voice:
        file_id = message.voice.file_id
        content_type = "voice"
        extension = ".ogg"
    elif message.audio:
        file_id = message.audio.file_id
        content_type = "audio"
        extension = ".mp3"
    elif message.document:
        file_id = message.document.file_id
        content_type = "document"
        if message.document.file_name:
            extension = os.path.splitext(message.document.file_name)[1] or ""
        else:
            extension = ""
    elif message.sticker:
        file_id = message.sticker.file_id
        content_type = "sticker"
        extension = ".webp" if not message.sticker.is_animated and not message.sticker.is_video else ".webm"
    elif message.animation:
        file_id = message.animation.file_id
        content_type = "animation"
        extension = ".mp4"
    elif message.text:
        content_type = "text"
    else:
        content_type = str(message.content_type) if message.content_type else "unknown"

    local_path = None
    if file_id:
        try:
            file = await bot.get_file(file_id)
            filename = f"{message.chat.id}_{message.message_id}_{datetime.now().strftime('%Y%m%d_%H%M%S')}{extension}"
            filepath = os.path.join(MEDIA_DIR, filename)
            await bot.download_file(file.file_path, filepath)
            local_path = filepath
            logger.info(f"Media saved: {filepath} (view_once={is_view_once})")
        except Exception as e:
            # View-once и protected media часто нельзя скачать — это нормально
            logger.warning(f"Cannot download media {file_id}: {e}")
            local_path = None

    return content_type, file_id, local_path, is_view_once
