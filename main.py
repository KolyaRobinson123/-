import asyncio
import logging
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode

from config import BOT_TOKEN, WEBAPP_URL
from database import init_db
from bot.handlers import router as bot_router
from api.routes import router as api_router

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

bot = Bot(token=BOT_TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
dp = Dispatcher()
dp.include_router(bot_router)


async def start_bot():
    await init_db()
    logger.info("Database initialized")
    # Удаляем вебхук на всякий случай (для polling)
    await bot.delete_webhook(drop_pending_updates=True)
    logger.info("Starting bot polling...")
    await dp.start_polling(
        bot,
        allowed_updates=[
            "business_connection",
            "business_message",
            "edited_business_message",
            "deleted_business_messages",
            "message",
        ],
    )


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Запускаем бота в фоне
    task = asyncio.create_task(start_bot())
    logger.info("Bot task started")
    yield
    task.cancel()
    try:
        await task
    except asyncio.CancelledError:
        pass
    await bot.session.close()
    logger.info("Bot stopped")


app = FastAPI(title="Business Logger Bot", lifespan=lifespan)
app.include_router(api_router)

# Раздаём Mini App
webapp_path = Path(__file__).parent / "webapp"
app.mount("/static", StaticFiles(directory=webapp_path), name="static")


@app.get("/")
async def index():
    return FileResponse(webapp_path / "index.html")


@app.get("/health")
async def health():
    return {"status": "ok", "webapp_url": WEBAPP_URL or "not set"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=False)
