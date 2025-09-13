import asyncio
import logging
import os

from aiogram import Bot, Dispatcher, F
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.filters import Command, CommandStart
from aiogram.types import Message
from dotenv import load_dotenv

from isitup.metrics import fmt, snapshot

load_dotenv()
ADMINS = {int(x) for x in os.environ.get("ADMINS", "").split(",") if x}

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("isitup")

dp = Dispatcher()

@dp.message(CommandStart(), F.from_user.id.in_(ADMINS))
async def start(msg: Message):
    log.info("start from %s", msg.from_user.id)
    await msg.answer("живой")

@dp.message(Command("status"), F.from_user.id.in_(ADMINS))
async def status(msg: Message):
    await msg.answer(f"<pre>{fmt(snapshot())}</pre>")

@dp.message(~F.from_user.id.in_(ADMINS))
async def deny(msg: Message):
    log.warning("denied %s: %r", msg.from_user.id, msg.text)

async def main():
    log.info("starting")
    bot = Bot(
        os.environ["TG_TOKEN"],
        default=DefaultBotProperties(parse_mode=ParseMode.HTML),
    )
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
