import asyncio
import os

from aiogram import Bot, Dispatcher

async def main():
    bot = Bot(os.environ["TG_TOKEN"])
    dp = Dispatcher()
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
