import asyncio
import logging
import os
import re
from datetime import datetime, timezone
from pathlib import Path

from telegram import Bot

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s: %(message)s")
log = logging.getLogger("hihipuls-editorial")

BOT_TOKEN = os.getenv("BOT_TOKEN", "").strip()
CHANNEL_ID = os.getenv("CHANNEL_ID", "").strip()
CONTENT_FILE = Path("content/launch-batch-8-posts.md")
ROLLOUT_START = datetime(2026, 12, 28, tzinfo=timezone.utc)


def load_posts():
    source = CONTENT_FILE.read_text(encoding="utf-8")
    sections = re.split(r"(?m)^---\s*$", source)
    posts = []
    for section in sections:
        match = re.match(r"(?s)^\s*## Пост \d+ — [^\n]+\n(.*)$", section)
        if not match:
            continue
        body = match.group(1).strip()
        body = re.sub(r"\*\*(.*?)\*\*", r"\1", body)
        body = re.sub(r"(?m)^\s*#(?:[\wА-Яа-яЁё]+\s*)+$", lambda m: m.group(0).strip(), body)
        body = re.sub(r"\n{3,}", "\n\n", body).strip()
        if body:
            posts.append(body)
    if len(posts) != 8:
        raise RuntimeError(f"Expected 8 editorial posts, found {len(posts)}")
    for index, post in enumerate(posts, start=1):
        if len(post) > 4000:
            raise RuntimeError(f"Post {index} exceeds Telegram's message limit")
    return posts


def scheduled_index():
    event = os.getenv("GITHUB_EVENT_NAME", "")
    if event == "push":
        return 0
    now = datetime.now(timezone.utc)
    day = (now.date() - ROLLOUT_START.date()).days
    if day < 0:
        return None
    slot = 0 if now.hour < 12 else 1
    return 1 + day * 2 + slot


async def main():
    if not BOT_TOKEN or not CHANNEL_ID:
        raise RuntimeError("BOT_TOKEN or CHANNEL_ID secret is missing")

    posts = load_posts()
    index = scheduled_index()
    if index is None or index >= len(posts):
        log.info("Initial editorial rollout is complete; no post scheduled.")
        return

    async with Bot(token=BOT_TOKEN) as bot:
        message = await bot.send_message(
            chat_id=CHANNEL_ID,
            text=posts[index],
            disable_web_page_preview=False,
        )
    log.info("Editorial post %s/%s published; Telegram message_id=%s", index + 1, len(posts), message.message_id)


if __name__ == "__main__":
    asyncio.run(main())
