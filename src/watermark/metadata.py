import datetime
import json
import re
import urllib.request

_PRIVATS = re.compile(
    r"^(10\.|172\.(1[6-9]|2\d|3[01])\.|192\.168\.|127\.|0\.0\.0\.0$|::1$|fc|fd)"
)

def iegut_ip() -> str:
    try:
        with urllib.request.urlopen("https://api.ipify.org", timeout=5) as a:
            return a.read().decode().strip()
    except Exception:
        return "0.0.0.0"

def veidot_zinojumu(ip: str = None) -> str:
    if ip is None:
        ip = iegut_ip()
    tagad = datetime.datetime.now()
    return f"{ip}|{tagad.strftime('%Y-%m-%d')}|{tagad.strftime('%H:%M:%S')}"[:32]

def parset_zinojumu(zinojums: str) -> dict:
    r = {"ip": "", "datums": "", "laiks": "", "raw": zinojums, "derīgs": False}
    if not zinojums:
        return r
    dalas = zinojums.strip().split("|")
    if len(dalas) == 3:
        ip_s, dat, laik = dalas
        if (re.match(r"^\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}$", ip_s)
                and re.match(r"^\d{4}-\d{2}-\d{2}$", dat)
                and re.match(r"^\d{2}:\d{2}:\d{2}$", laik)):
            r.update({"ip": ip_s, "datums": dat, "laiks": laik, "derīgs": True})
    return r

def iegut_atrasanas_vietu(ip: str) -> dict:
    if not ip or _PRIVATS.match(ip) or ip == "0.0.0.0":
        return {}
    try:
        url = f"http://ip-api.com/json/{ip}?fields=status,country,city,lat,lon"
        with urllib.request.urlopen(url, timeout=5) as a:
            d = json.loads(a.read().decode())
        if d.get("status") == "success":
            return {
                "valsts":  d.get("country", ""),
                "pilsēta": d.get("city",    ""),
                "lat":     d.get("lat",     0.0),
                "lon":     d.get("lon",     0.0),
            }
    except Exception:
        pass
    return {}
