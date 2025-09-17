import asyncio
import logging
import time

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
        name = r[0]
        try:
            s = await remote.snapshot(r)
        except Exception:
            continue
        await _check(bot, admins, name, s)

async def _check(bot, admins, name, snap):
    for metric, limit in THRESHOLDS.items():
        val = snap.get(metric, 0)
        active = db.alert_active(name, metric)
        if val >= limit and not active:
            db.alert_fire(name, metric, time.time())
            await _notify(bot, admins, f"[!] {name}: {metric} {val:.1f}% >= {limit}%")
        elif val < limit and active:
            db.alert_clear(name, metric)
            await _notify(bot, admins, f"[ok] {name}: {metric} {val:.1f}%")

async def _notify(bot, admins, text):
    for uid in admins:
        try:
            await bot.send_message(uid, text)
        except Exception as e:
            log.warning("notify fail %s: %s", uid, e)
