import time
import psutil

BOOT = psutil.boot_time()

def _uptime(seconds):
    d, r = divmod(int(seconds), 86400)
    h, r = divmod(r, 3600)
    m, _ = divmod(r, 60)
    if d:
        return f"{d}d {h}h"
    if h:
        return f"{h}h {m}m"
    return f"{m}m"

def snapshot():
    mem = psutil.virtual_memory()
    swap = psutil.swap_memory()
    disk = psutil.disk_usage("/")
    return {
        "cpu": psutil.cpu_percent(interval=0.3),
        "ram": mem.percent,
        "swap": swap.percent,
        "disk": disk.percent,
        "load": psutil.getloadavg(),
        "uptime": time.time() - BOOT,
    }

def fmt(s):
    la1, la5, la15 = s["load"]
    return (
        f"cpu  {s['cpu']:>4.1f}%\n"
        f"ram  {s['ram']:>4.1f}%\n"
        f"swap {s['swap']:>4.1f}%\n"
        f"disk {s['disk']:>4.1f}%\n"
        f"load {la1:.2f} {la5:.2f} {la15:.2f}\n"
        f"up   {_uptime(s['uptime'])}"
    )
