import asyncio
import logging
import os
import random

from telegram import Bot

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s: %(message)s")
log = logging.getLogger("hihipuls-publisher")

BOT_TOKEN = os.getenv("BOT_TOKEN", "").strip()
CHANNEL_ID = os.getenv("CHANNEL_ID", "").strip()
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "").strip()
OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-4o-mini").strip()

SYSTEM_PROMPT = """Ты редактор российского юмористического Telegram-канала «ХИХИПУЛЬС».
Создай один оригинальный короткий пост на русском: жизненный юмор, самоирония,
отношения, работа, бытовые ситуации и наблюдения. Остроумно, современно,
легко переслать. Без травли, унижения, политической агитации, опасных советов
и откровенной порнографии. 1–5 коротких предложений, эмодзи умеренно.
Не выдумывай реальные новости. Верни только готовый текст."""

FALLBACK = [
    "План на день был идеальный. Потом я проснулся. 😂",
    "Взрослая жизнь — это когда радуешься отмене планов, которые сам придумал.",
    "Мой режим экономии включается ровно тогда, когда деньги уже закончились.",
    "Самое сложное в уборке — найти вещь, которую положил «на видное место».",
    "Открыл холодильник в третий раз. Вдруг там уже вышло обновление. 😄",
    "Хотел начать новую жизнь с понедельника. Но понедельник пока не согласился.",
]

def make_post():
    if OPENAI_API_KEY:
        from openai import OpenAI
        client = OpenAI(api_key=OPENAI_API_KEY)
        response = client.chat.completions.create(
            model=OPENAI_MODEL,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": "Напиши новый, не похожий на шаблонные предыдущие, пост для канала."},
            ],
            temperature=1.0,
            max_tokens=180,
        )
        result = (response.choices[0].message.content or "").strip()
        if result:
            return result
    return random.choice(FALLBACK)

async def main():
    if not BOT_TOKEN:
        raise RuntimeError("GitHub Secret BOT_TOKEN is missing")
    if not CHANNEL_ID:
        raise RuntimeError("GitHub Secret CHANNEL_ID is missing")

    post = make_post()
    async with Bot(token=BOT_TOKEN) as bot:
        await bot.send_message(
            chat_id=CHANNEL_ID,
            text=post,
            disable_web_page_preview=True,
        )
    log.info("Post successfully published to %s", CHANNEL_ID)

if __name__ == "__main__":
    asyncio.run(main())
