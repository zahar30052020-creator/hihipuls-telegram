import asyncio
import logging
import os

from telegram import Bot

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s: %(message)s")
log = logging.getLogger("hihipuls-photo-test")

BOT_TOKEN = os.getenv("BOT_TOKEN", "").strip()
CHANNEL_ID = os.getenv("CHANNEL_ID", "").strip()

# A publicly hosted editorial image illustrating artificial intelligence.
PHOTO_URL = "https://images.unsplash.com/photo-1677442136019-21780ecad995?w=1600&auto=format&fit=crop&q=85"

CAPTION = """🤖 ИИ УЖЕ НЕ ТОЛЬКО ПИШЕТ ТЕКСТЫ

Представьте помощника, который не просто отвечает на вопросы, а помогает выполнять реальные задачи: анализировать документы, готовить материалы и ускорять работу.

Мы будем проверять такие инструменты на практике — без громких обещаний и с объяснением, где ИИ действительно полезен, а где ошибается.

Это тестовый фотопост нового формата канала: одна тематическая картинка, короткий разбор и понятный вывод.

#ИИ #технологии #эксперимент"""

async def main():
    if not BOT_TOKEN or not CHANNEL_ID:
        raise RuntimeError("BOT_TOKEN or CHANNEL_ID secret is missing")
    async with Bot(token=BOT_TOKEN) as bot:
        message = await bot.send_photo(
            chat_id=CHANNEL_ID,
            photo=PHOTO_URL,
            caption=CAPTION,
        )
    log.info("Photo test published; Telegram message_id=%s", message.message_id)

if __name__ == "__main__":
    asyncio.run(main())
