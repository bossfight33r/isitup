import asyncio
import logging

from isitup import db, remote

log = logging.getLogger("isitup.alerts")

# INTERVAL = int(os.environ.get("TICK", "60"))  # пока хардкод
INTERVAL = 60

THRESHOLDS = {"cpu": 90.0, "ram": 90.0, "disk": 90.0}

async def loop(bot, admins):
    while True:
        try:
            await _tick(bot, admins)
        except Exception as e:
            log.exception("tick failed: %s", e)
        await asyncio.sleep(INTERVAL)

async def _tick(bot, admins):
    rows = db.list_hosts()
    for r in rows:
        try:
            s = await remote.snapshot(r)
        except Exception:
            continue
        breached = [k for k, v in THRESHOLDS.items() if s.get(k, 0) >= v]
        if not breached:
            continue
        text = f"[!] {r[0]}: " + ", ".join(f"{k} {s[k]:.1f}%" for k in breached)
        for uid in admins:
            await bot.send_message(uid, text)
