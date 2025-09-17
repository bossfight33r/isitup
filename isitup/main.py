import asyncio
import logging
import os

import asyncssh
from aiogram import Bot, Dispatcher, F
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.filters import Command, CommandObject, CommandStart
from aiogram.types import Message
from dotenv import load_dotenv

from isitup import db, remote
from isitup.alerts import loop as alerts_loop
from isitup.metrics import _uptime, fmt, snapshot

load_dotenv()
ADMINS = {int(x) for x in os.environ.get("ADMINS", "").split(",") if x}
ALLOWED_CMDS = {c.strip() for c in os.environ.get("ALLOWED_CMDS", "").split(";") if c.strip()}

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
        f"cpu  {s['cpu']:>4.1f}%\n"
        f"ram  {s['ram']:>4.1f}%\n"
        f"disk {s['disk']:>4.1f}%\n"
        f"load {la1:.2f} {la5:.2f} {la15:.2f}\n"
        f"up   {_uptime(s['uptime'])}"
    )

def _fmt_row(name, s):
    return f"{name:<12} cpu {s['cpu']:>4.1f}% ram {s['ram']:>4.1f}% disk {s['disk']:>4.1f}%"

@dp.message(CommandStart(), F.from_user.id.in_(ADMINS))
async def start(msg: Message):
    log.info("start from %s", msg.from_user.id)
    await msg.answer("живой")

@dp.message(Command("status"), F.from_user.id.in_(ADMINS))
async def status(msg: Message, command: CommandObject):
    arg = (command.args or "").strip()
    if not arg:
        await msg.answer(f"<pre>{fmt(snapshot())}</pre>")
        return
    if arg == "all":
        rows = db.list_hosts()
        if not rows:
            await msg.answer("empty")
            return
        results = await asyncio.gather(
            *(remote.snapshot(r) for r in rows),
            return_exceptions=True,
        )
        lines = []
        for r, res in zip(rows, results):
            name = r[0]
            if isinstance(res, Exception):
                lines.append(f"{name:<12} ERR {type(res).__name__}")
            else:
                lines.append(_fmt_row(name, res))
        await msg.answer("<pre>" + "\n".join(lines) + "</pre>")
        return
    row = db.get(arg)
    if not row:
        await msg.answer("not found")
        return
    try:
        s = await remote.snapshot(row)
    except (asyncssh.Error, OSError) as e:
        log.warning("ssh fail %s: %s", arg, e)
        await msg.answer(f"не достучался: {type(e).__name__}")
        return
    await msg.answer(f"<pre>{_fmt_remote(s)}</pre>")

@dp.message(Command("ping"), F.from_user.id.in_(ADMINS))
async def ping(msg: Message, command: CommandObject):
    name = (command.args or "").strip()
    if not name:
        await msg.answer("usage: /ping name")
        return
    row = db.get(name)
    if not row:
        await msg.answer("not found")
        return
    try:
        await remote.check(row)
        await msg.answer("ok")
    except (asyncssh.Error, OSError) as e:
        log.warning("ping fail %s: %s", name, e)
        await msg.answer(f"fail: {type(e).__name__}")

@dp.message(Command("run"), F.from_user.id.in_(ADMINS))
async def run(msg: Message, command: CommandObject):
    args = (command.args or "").strip()
    name, _, cmd = args.partition(" ")
    if not cmd:
        await msg.answer("usage: /run name <cmd>")
        return
    if cmd not in ALLOWED_CMDS:
        log.warning("denied cmd from %s: %r", msg.from_user.id, cmd)
        await msg.answer("not allowed")
        return
    row = db.get(name)
    if not row:
        await msg.answer("not found")
        return
    try:
        code, out = await remote.run_cmd(row, cmd)
    except (asyncssh.Error, OSError) as e:
        log.warning("run fail %s: %s", name, e)
        await msg.answer(f"fail: {type(e).__name__}")
        return
    out = out.strip()[:3500]
    await msg.answer(f"<pre>exit {code}\n{out}</pre>")

@dp.message(Command("allowed"), F.from_user.id.in_(ADMINS))
async def allowed(msg: Message):
    if not ALLOWED_CMDS:
        await msg.answer("empty")
        return
    await msg.answer("<pre>" + "\n".join(sorted(ALLOWED_CMDS)) + "</pre>")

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

@dp.message(Command("edit"), F.from_user.id.in_(ADMINS))
async def edit_host(msg: Message, command: CommandObject):
    parts = (command.args or "").split()
    if len(parts) < 3:
        await msg.answer("usage: /edit name field value")
        return
    name, field, *rest = parts
    if field not in ("host", "user", "port", "key_path"):
        await msg.answer("fields: host, user, port, key_path")
        return
    value = " ".join(rest)
    if field == "port":
        value = int(value)
    db.update(name, **{field: value})
    await msg.answer("ok")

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
    asyncio.create_task(alerts_loop(bot, ADMINS))
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
