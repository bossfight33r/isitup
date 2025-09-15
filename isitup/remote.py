import asyncio
import asyncssh

CONNECT_TIMEOUT = 8

def _opts(user, port, key):
    o = {
        "username": user,
        "port": port,
        "known_hosts": None,
        "connect_timeout": CONNECT_TIMEOUT,
    }
    if key:
        o["client_keys"] = [key]
    return o

async def snapshot(row):
    name, host, port, user, key = row
    async with asyncssh.connect(host, **_opts(user, port, key)) as ssh:
        stat1 = await ssh.run("cat /proc/stat", check=True)
        await asyncio.sleep(0.3)
        stat2 = await ssh.run("cat /proc/stat", check=True)
        mem = await ssh.run("cat /proc/meminfo", check=True)
        load = await ssh.run("cat /proc/loadavg", check=True)
        up = await ssh.run("cat /proc/uptime", check=True)
        df = await ssh.run("df -P /", check=True)
    return {
        "cpu": _cpu(stat1.stdout, stat2.stdout),
        "ram": _ram(mem.stdout),
        "load": _load(load.stdout),
        "uptime": _uptime(up.stdout),
        "disk": _disk(df.stdout),
    }

async def check(row):
    name, host, port, user, key = row
    async with asyncssh.connect(host, **_opts(user, port, key)):
        return True

async def run_cmd(row, cmd):
    name, host, port, user, key = row
    async with asyncssh.connect(host, **_opts(user, port, key)) as ssh:
        r = await ssh.run(cmd, check=False)
    return r.exit_status, (r.stdout or "") + (r.stderr or "")

def _cpu_total(line):
    parts = [int(x) for x in line.split()[1:]]
    idle = parts[3] + parts[4]
    total = sum(parts)
    return idle, total

def _cpu(s1, s2):
    i1, t1 = _cpu_total(s1.splitlines()[0])
    i2, t2 = _cpu_total(s2.splitlines()[0])
    di = i2 - i1
    dt = t2 - t1
    if dt == 0:
        return 0.0
    return round((1 - di / dt) * 100, 1)

def _ram(s):
    info = {}
    for line in s.splitlines():
        k, _, v = line.partition(":")
        info[k] = int(v.split()[0])
    total = info["MemTotal"]
    avail = info["MemAvailable"]
    return round((total - avail) / total * 100, 1)

def _load(s):
    a, b, c, *_ = s.split()
    return (float(a), float(b), float(c))

def _uptime(s):
    return float(s.split()[0])

def _disk(s):
    line = s.strip().splitlines()[1]
    pct = line.split()[4].rstrip("%")
    return float(pct)
