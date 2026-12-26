import logging
import os
import random
from datetime import time
from zoneinfo import ZoneInfo

from dotenv import load_dotenv
from openai import AsyncOpenAI
from telegram import Update
from telegram.ext import Application, CommandHandler, ContextTypes

load_dotenv()
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
log = logging.getLogger("hihipuls")

BOT_TOKEN = os.getenv("BOT_TOKEN", "").strip()
CHANNEL_ID = os.getenv("CHANNEL_ID", "").strip()
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "").strip()
OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-4o-mini").strip()
TIMEZONE = os.getenv("TIMEZONE", "Europe/Moscow").strip()
POST_TIMES = os.getenv("POST_TIMES", "10:00,14:00,19:00")
ADMIN_IDS = {int(x.strip()) for x in os.getenv("ADMIN_IDS", "").split(",") if x.strip().isdigit()}
ai = AsyncOpenAI(api_key=OPENAI_API_KEY) if OPENAI_API_KEY else None

SYSTEM_PROMPT = """Ты редактор российского юмористического Telegram-канала «ХИХИПУЛЬС».
Создай один оригинальный короткий пост на русском: жизненный юмор, самоирония,
отношения, работа, бытовые ситуации, наблюдения. Остроумно, современно,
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

async def make_post():
    if ai:
        response = await ai.chat.completions.create(
            model=OPENAI_MODEL,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": "Напиши новый пост для канала."},
            ],
            temperature=1.0,
            max_tokens=180,
        )
        result = (response.choices[0].message.content or "").strip()
        if result:
            return result
    return random.choice(FALLBACK)

def allowed(update: Update):
    user = update.effective_user
    return bool(user and (not ADMIN_IDS or user.id in ADMIN_IDS))

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "ХИХИПУЛЬС на связи 😂\n"
        "/status — состояние бота\n"
        "/preview — создать черновик\n"
        "/post — опубликовать пост в канал"
    )

async def status(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        f"Бот работает. ИИ: {'подключён' if ai else 'резервные тексты'}. "
        f"Канал: {'настроен' if CHANNEL_ID else 'не настроен'}."
    )

async def preview(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not allowed(update):
        await update.message.reply_text("Команда доступна только администратору.")
        return
    try:
        await update.message.reply_text("Черновик:\n\n" + await make_post())
    except Exception:
        log.exception("Preview failed")
        await update.message.reply_text("Не удалось создать черновик. Проверь настройки.")

async def publish(context: ContextTypes.DEFAULT_TYPE):
    if not CHANNEL_ID:
        return
    await context.bot.send_message(
        chat_id=CHANNEL_ID,
        text=await make_post(),
        disable_web_page_preview=True,
    )
    log.info("Scheduled post published")

async def post_now(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not allowed(update):
        await update.message.reply_text("Команда доступна только администратору.")
        return
    if not CHANNEL_ID:
        await update.message.reply_text("Канал ещё не настроен в переменных сервиса.")
        return
    try:
        post = await make_post()
        await context.bot.send_message(chat_id=CHANNEL_ID, text=post, disable_web_page_preview=True)
        await update.message.reply_text("Опубликовано в канале. ✅")
    except Exception:
        log.exception("Manual publish failed")
        await update.message.reply_text("Публикация не удалась. Проверь права бота и настройки.")

def main():
    if not BOT_TOKEN:
        raise RuntimeError("BOT_TOKEN is required")
    app = Application.builder().token(BOT_TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("status", status))
    app.add_handler(CommandHandler("preview", preview))
    app.add_handler(CommandHandler("post", post_now))

    if CHANNEL_ID:
        tz = ZoneInfo(TIMEZONE)
        for value in POST_TIMES.split(","):
            value = value.strip()
            if not value:
                continue
            hour, minute = map(int, value.split(":", 1))
            app.job_queue.run_daily(
                publish,
                time=time(hour=hour, minute=minute, tzinfo=tz),
                name=f"post-{hour:02d}-{minute:02d}",
            )
        log.info("Scheduled daily posts at %s (%s)", POST_TIMES, TIMEZONE)
    else:
        log.warning("CHANNEL_ID not set; scheduled publishing disabled")
    app.run_polling(allowed_updates=Update.ALL_TYPES)

if __name__ == "__main__":
    main()
