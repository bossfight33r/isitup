import asyncio
import os

from aiogram import Bot, Dispatcher
from aiogram.filters import CommandStart
from aiogram.types import Message
from dotenv import load_dotenv

dp = Dispatcher()

@dp.message(CommandStart())
async def start(msg: Message):
    await msg.answer("живой")

async def main():
    load_dotenv()
    bot = Bot(os.environ["TG_TOKEN"])
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
