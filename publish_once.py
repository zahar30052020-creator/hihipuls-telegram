import asyncio
import html
import logging
import os
import re
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from urllib.parse import quote, urlparse
from urllib.request import Request, urlopen
import xml.etree.ElementTree as ET

from telegram import Bot

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s: %(message)s")
log = logging.getLogger("hihipuls-publisher")

BOT_TOKEN = os.getenv("BOT_TOKEN", "").strip()
CHANNEL_ID = os.getenv("CHANNEL_ID", "").strip()
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "").strip()
OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-4o-mini").strip()

# Темы чередуются по дням. Источники — RSS-выдача Google News;
# в пост всегда попадает ссылка на исходную публикацию.
TOPICS = [
    ("🤖 ИИ И ТЕХНОЛОГИИ", "искусственный интеллект OR нейросети OR робототехника OR технологии"),
    ("💸 ДЕНЬГИ И БИЗНЕС", "экономика OR бизнес OR финансы OR предпринимательство"),
    ("🌍 ГЛАВНОЕ", "важные новости Россия мир"),
    ("🧰 ПОЛЕЗНЫЕ НАХОДКИ", "новые полезные приложения OR цифровые сервисы OR онлайн инструменты"),
    ("🚀 БУДУЩЕЕ И НАУКА", "научные открытия OR космос OR научные технологии"),
]

def clean_text(value):
    value = html.unescape(value or "")
    value = re.sub(r"<[^>]+>", " ", value)
    return re.sub(r"\s+", " ", value).strip()

def fetch_items(query):
    url = (
        "https://news.google.com/rss/search?q=" + quote(query)
        + "&hl=ru&gl=RU&ceid=RU:ru"
    )
    request = Request(url, headers={"User-Agent": "Mozilla/5.0 HihiPulsNewsBot/1.0"})
    with urlopen(request, timeout=20) as response:
        xml_data = response.read()
    root = ET.fromstring(xml_data)
    items = []
    for item in root.findall("./channel/item"):
        title = clean_text(item.findtext("title"))
        link = (item.findtext("link") or "").strip()
        description = clean_text(item.findtext("description"))
        pub_date = item.findtext("pubDate") or ""
        if not title or not link:
            continue
        try:
            published = parsedate_to_datetime(pub_date)
            if published.tzinfo is None:
                published = published.replace(tzinfo=timezone.utc)
        except Exception:
            published = datetime.min.replace(tzinfo=timezone.utc)
        source = item.find("source")
        source_name = clean_text(source.text if source is not None else "")
        if not source_name:
            source_name = urlparse(link).netloc.replace("www.", "")
        items.append({
            "title": title,
            "link": link,
            "description": description,
            "published": published,
            "source": source_name,
        })
    return sorted(items, key=lambda x: x["published"], reverse=True)

def choose_topic():
    # День недели задаёт рубрику, чтобы канал не превращался в ленту одной темы.
    now = datetime.now(timezone.utc)
    index = (now.weekday() + now.hour // 4) % len(TOPICS)
    return TOPICS[index]

def compose_post(topic, item):
    title, query = topic
    snippet = item["description"]
    if snippet:
        # Не публикуем длинные и потенциально обрезанные фрагменты RSS.
        snippet = snippet[:360].rsplit(" ", 1)[0].strip()
    parts = [title, "", f"<b>{html.escape(item['title'])}</b>"]
    if snippet and snippet.lower() not in item["title"].lower():
        parts += ["", html.escape(snippet)]
    parts += ["", f"Источник: {html.escape(item['source'])}", html.escape(item["link"])]
    parts += ["", "ХИХИПУЛЬС — технологии, события и возможности."]
    return "\n".join(parts)

def make_post():
    topic = choose_topic()
    items = fetch_items(topic[1])
    if not items:
        raise RuntimeError(f"No current RSS items for topic: {topic[0]}")
    # При ручном тестовом запуске берём самую свежую запись.
    item = items[0]
    return compose_post(topic, item)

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
            parse_mode="HTML",
            disable_web_page_preview=False,
        )
    log.info("News post successfully published to %s", CHANNEL_ID)

if __name__ == "__main__":
    asyncio.run(main())
