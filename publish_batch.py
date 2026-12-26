import asyncio
import logging
import os
import re
from datetime import datetime, timezone
from pathlib import Path
from io import BytesIO

from PIL import Image, ImageDraw, ImageFont
from telegram import Bot

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s: %(message)s")
log = logging.getLogger("hihipuls-editorial")

BOT_TOKEN = os.getenv("BOT_TOKEN", "").strip()
CHANNEL_ID = os.getenv("CHANNEL_ID", "").strip()
CONTENT_FILE = Path("content/launch-batch-8-posts.md")
ROLLOUT_START = datetime(2026, 12, 28, tzinfo=timezone.utc)


def load_posts():
    source = CONTENT_FILE.read_text(encoding="utf-8")
    sections = re.split(r"(?m)^---\\s*$", source)
    posts = []
    for section in sections:
        match = re.match(r"(?s)^\\s*## Пост \\d+ — [^\\n]+\\n(.*)$", section)
        if not match:
            continue
        body = match.group(1).strip()
        body = re.sub(r"\\*\\*(.*?)\\*\\*", r"\\1", body)
        body = re.sub(r"\\n{3,}", "\\n\\n", body).strip()
        if body and not body.startswith("## Редакторская проверка"):
            posts.append(body)
    if not posts:
        raise RuntimeError("No editorial posts found")
    for index, post in enumerate(posts, start=1):
        if len(post) > 4000:
            raise RuntimeError(f"Post {index} exceeds Telegram's message limit")
    return posts


def make_cover(post, number):
    headline = next((line.strip() for line in post.splitlines() if line.strip()), "ИИ И ТЕХНОЛОГИИ")
    headline = re.sub(r"^\\W+", "", headline)
    headline = re.sub(r"[*_#]", "", headline).strip().upper()
    headline = re.sub(r"\\s+", " ", headline)
    image = Image.new("RGB", (1080, 1080))
    pixels = image.load()
    for y in range(1080):
        for x in range(1080):
            t = (x + y) / 2160
            pixels[x, y] = (int(13 + 13*t), int(20 + 20*t), int(36 + 34*t))
    draw = ImageDraw.Draw(image)
    draw.ellipse((700, -180, 1250, 370), fill=(31, 74, 105))
    draw.ellipse((-220, 760, 350, 1330), fill=(65, 52, 112))
    draw.rounded_rectangle((76, 78, 1004, 1002), radius=42, outline=(87, 190, 255), width=4)
    regular = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
    bold = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
    tag_font = ImageFont.truetype(bold, 30)
    title_font = ImageFont.truetype(bold, 66)
    small_font = ImageFont.truetype(regular, 28)
    draw.text((132, 142), "ХИХИПУЛЬС  /  ИИ И ТЕХНОЛОГИИ", font=tag_font, fill=(91, 207, 255))
    words = headline.split()
    lines, current = [], ""
    for word in words:
        candidate = (current + " " + word).strip()
        if draw.textbbox((0, 0), candidate, font=title_font)[2] <= 820:
            current = candidate
        else:
            if current:
                lines.append(current)
            current = word
    if current:
        lines.append(current)
    if len(lines) > 5:
        lines = lines[:5]
        lines[-1] = lines[-1][:max(8, len(lines[-1])-3)] + "…"
    y = 360 if len(lines) <= 3 else 285
    for line in lines:
        draw.text((132, y), line, font=title_font, fill=(248, 250, 255), stroke_width=1, stroke_fill=(10, 15, 25))
        y += 86
    draw.rounded_rectangle((132, 850, 390, 918), radius=24, fill=(37, 145, 197))
    draw.text((166, 866), f"МАТЕРИАЛ #{number:02d}", font=small_font, fill=(255, 255, 255))
    draw.text((132, 948), "Коротко. По делу. С источниками.", font=small_font, fill=(190, 207, 226))
    output = BytesIO()
    image.save(output, format="PNG", optimize=True)
    output.seek(0)
    output.name = f"hihipuls-{number:02d}.png"
    return output


def scheduled_index():
    now = datetime.now(timezone.utc)
    day = (now.date() - ROLLOUT_START.date()).days
    if day < 0:
        return None
    slot = 0 if now.hour < 12 else 1
    return day * 2 + slot


def should_publish(event_name):
    return event_name == "schedule"


async def main():
    posts = load_posts()
    index = scheduled_index()
    if index is None or index >= len(posts):
        log.info("Editorial queue is not scheduled or is complete; no post published.")
        return

    event_name = os.getenv("GITHUB_EVENT_NAME", "manual")
    if not should_publish(event_name):
        log.info("Manual workflow run is validation-only; Telegram publishing is disabled.")
        return

    if not BOT_TOKEN or not CHANNEL_ID:
        raise RuntimeError("BOT_TOKEN or CHANNEL_ID secret is missing")

    post = posts[index]
    cover = make_cover(post, index + 1)
    async with Bot(token=BOT_TOKEN) as bot:
        if len(post) <= 1024:
            message = await bot.send_photo(
                chat_id=CHANNEL_ID,
                photo=cover,
                caption=post,
                parse_mode=None,
            )
        else:
            message = await bot.send_photo(
                chat_id=CHANNEL_ID,
                photo=cover,
                caption=f"ХИХИПУЛЬС • материал #{index + 1:02d}",
            )
            await bot.send_message(
                chat_id=CHANNEL_ID,
                text=post,
                disable_web_page_preview=False,
            )
    log.info("Visual editorial post %s/%s published; Telegram message_id=%s", index + 1, len(posts), message.message_id)


if __name__ == "__main__":
    asyncio.run(main())
