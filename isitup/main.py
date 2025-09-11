import asyncio
import os

from aiogram import Bot, Dispatcher, F
from aiogram.filters import CommandStart
from aiogram.types import Message
from dotenv import load_dotenv

load_dotenv()
ADMINS = {int(x) for x in os.environ.get("ADMINS", "").split(",") if x}

dp = Dispatcher()

@dp.message(CommandStart(), F.from_user.id.in_(ADMINS))
async def start(msg: Message):
    await msg.answer("живой")

async def main():
    bot = Bot(os.environ["TG_TOKEN"])
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
