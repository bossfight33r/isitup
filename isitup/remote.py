import asyncssh

async def snapshot(row):
    name, host, port, user, key = row
    opts = {"username": user, "port": port, "known_hosts": None}
    if key:
        opts["client_keys"] = [key]
    async with asyncssh.connect(host, **opts) as ssh:
        mem = await ssh.run("cat /proc/meminfo", check=True)
        load = await ssh.run("cat /proc/loadavg", check=True)
        up = await ssh.run("cat /proc/uptime", check=True)
        df = await ssh.run("df -P /", check=True)
    return {
        "ram": _ram(mem.stdout),
        "load": _load(load.stdout),
        "uptime": _uptime(up.stdout),
        "disk": _disk(df.stdout),
    }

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
