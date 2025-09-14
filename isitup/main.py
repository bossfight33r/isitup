import asyncio
import logging
import os

from aiogram import Bot, Dispatcher, F
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.filters import Command, CommandObject, CommandStart
from aiogram.types import Message
from dotenv import load_dotenv

from isitup import db, remote
from isitup.metrics import _uptime, fmt, snapshot

load_dotenv()
ADMINS = {int(x) for x in os.environ.get("ADMINS", "").split(",") if x}

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("isitup")

dp = Dispatcher()

def _fmt_host(row):
    n, h, p, u, k = row
    tail = f"  key={k}" if k else ""
    return f"{n}  {u}@{h}:{p}{tail}"

def _fmt_remote(s):
    la1, la5, la15 = s["load"]
    return (
        f"ram  {s['ram']:>4.1f}%\n"
        f"disk {s['disk']:>4.1f}%\n"
        f"load {la1:.2f} {la5:.2f} {la15:.2f}\n"
        f"up   {_uptime(s['uptime'])}"
    )

@dp.message(CommandStart(), F.from_user.id.in_(ADMINS))
async def start(msg: Message):
    log.info("start from %s", msg.from_user.id)
    await msg.answer("живой")

@dp.message(Command("status"), F.from_user.id.in_(ADMINS))
async def status(msg: Message, command: CommandObject):
    name = (command.args or "").strip()
    if not name:
        await msg.answer(f"<pre>{fmt(snapshot())}</pre>")
        return
    row = db.get(name)
    if not row:
        await msg.answer("not found")
        return
    s = await remote.snapshot(row)
    await msg.answer(f"<pre>{_fmt_remote(s)}</pre>")

@dp.message(Command("add"), F.from_user.id.in_(ADMINS))
async def add_host(msg: Message, command: CommandObject):
    parts = (command.args or "").split()
    if len(parts) < 3:
        await msg.answer("usage: /add name host user [port] [key_path]")
        return
    name, host, user, *rest = parts
    port = int(rest[0]) if rest else 22
    key_path = rest[1] if len(rest) > 1 else None
    db.add(name, host, user, port, key_path)
    await msg.answer(f"added {name}")

@dp.message(Command("list"), F.from_user.id.in_(ADMINS))
async def list_h(msg: Message):
    rows = db.list_hosts()
    if not rows:
        await msg.answer("empty")
        return
    text = "\n".join(_fmt_host(r) for r in rows)
    await msg.answer(f"<pre>{text}</pre>")

@dp.message(Command("show"), F.from_user.id.in_(ADMINS))
async def show_host(msg: Message, command: CommandObject):
    name = (command.args or "").strip()
    if not name:
        await msg.answer("usage: /show name")
        return
    row = db.get(name)
    if not row:
        await msg.answer("not found")
        return
    await msg.answer(f"<pre>{_fmt_host(row)}</pre>")

@dp.message(Command("rm"), F.from_user.id.in_(ADMINS))
async def rm_host(msg: Message, command: CommandObject):
    name = (command.args or "").strip()
    if not name:
        await msg.answer("usage: /rm name")
        return
    db.remove(name)
    await msg.answer(f"removed {name}")

@dp.message(~F.from_user.id.in_(ADMINS))
async def deny(msg: Message):
    log.warning("denied %s: %r", msg.from_user.id, msg.text)

async def main():
    db.init()
    log.info("starting")
    bot = Bot(
        os.environ["TG_TOKEN"],
        default=DefaultBotProperties(parse_mode=ParseMode.HTML),
    )
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
