"""Windows x64. Keine Pfade, PIDs oder Gerätekennungen in den Lastprotokollen."""
import ctypes as c
import json
import os
import struct
import time
from pathlib import Path
from statistics import mean

# Fremdlast-Grenze in Prozent; Standard 5, für Ausnahmereihen per Umgebung anheben.
GRENZE = float(os.environ.get("HOMI_FREMD_GRENZE", "5"))

import psutil

ROOT = Path(__file__).resolve().parent
N = psutil.cpu_count()
PDH_MORE_DATA = 0x800007D2


def prozesse():
    # SYSTEM_PROCESS_INFORMATION, Win64. Ein Snapshot statt hunderter OpenProcess-Aufrufe.
    buf = c.create_string_buffer(8 << 20)
    n = c.c_ulong()
    rc = c.windll.ntdll.NtQuerySystemInformation(5, buf, len(buf), c.byref(n))
    if rc:
        raise OSError(rc)
    pos, out = 0, {}
    while True:
        step, = struct.unpack_from("<I", buf, pos)
        birth, user, kernel, length, ptr, pid = struct.unpack_from("<qqqH6xQ8xQ", buf, pos+32)
        if pid and length:
            name = c.wstring_at(ptr, length//2)
            out[pid] = birth, name, (user+kernel)*1e-7
        if not step:
            return out
        pos += step


def snapshot():
    return time.perf_counter(), psutil.cpu_times(), prozesse()


def differenz(start, end, eigene=()):
    dt = end[0] - start[0]
    system = 100*(1-(end[1].idle-start[1].idle)/N/dt)
    top, own = {}, 0
    for pid, (birth, name, secs) in end[2].items():
        old = start[2].get(pid)
        used = max(0, secs-(old[2] if old and old[0] == birth else 0))*100/N/dt
        if pid in eigene:
            own += used
        elif used:
            top[name] = top.get(name, 0) + used
    return dict(dauer_s=round(dt, 3), cpu=round(system, 3), fremd=round(max(0, system-own), 3),
                top={k: round(top[k], 3) for k in sorted(top, key=top.get, reverse=True)[:6]})


class Wert(c.Structure):
    _fields_ = [('name', c.c_wchar_p), ('status', c.c_ulong), ('zahl', c.c_double)]


def gpu_fehler(rc):
    return dict(zaehler=0, max_prozent=None, fehler=f"0x{rc & 0xffffffff:08X}")


def gpu(pdh, counter):
    def read(data):
        return pdh.PdhGetFormattedCounterArrayW(counter, 0x200, c.byref(size), c.byref(count), data) & 0xffffffff

    # Bei wechselnden Instanzen die Größe vor jedem neuen Versuch erneut abfragen.
    for _ in range(6):
        size, count = c.c_ulong(), c.c_ulong()
        rc = read(None)
        if rc not in (0, PDH_MORE_DATA):
            return gpu_fehler(rc)
        if not size.value:
            if rc == PDH_MORE_DATA:
                continue
            return dict(zaehler=0, max_prozent=None)
        buf = c.create_string_buffer(size.value)
        rc = read(buf)
        if rc == PDH_MORE_DATA:
            continue
        if rc:
            return gpu_fehler(rc)
        items = (Wert * count.value).from_buffer(buf)
        valid = [item.zahl for item in items if item.status in (0, 1)]
        return dict(zaehler=len(valid), max_prozent=round(max(valid), 3) if valid else None)
    return gpu_fehler(PDH_MORE_DATA)


def pruefen():
    pdh = c.windll.pdh
    q, counter = c.c_void_p(), c.c_void_p()
    if pdh.PdhOpenQueryW(None, 0, c.byref(q)):
        raise RuntimeError("PDH")
    try:
        add_rc = pdh.PdhAddEnglishCounterW(q, r"\GPU Engine(*)\Utilization Percentage", 0, c.byref(counter))
        if not add_rc:
            pdh.PdhCollectQueryData(q)
        start = snapshot()
        samples = []
        for i in range(10):
            time.sleep(max(0, start[0]+i+1-time.perf_counter()))
            rc = add_rc or pdh.PdhCollectQueryData(q)
            samples.append(gpu_fehler(rc) if rc else gpu(pdh, counter))
        result = differenz(start, snapshot(), [os.getpid()])
        valid = [x["max_prozent"] for x in samples if x["max_prozent"] is not None]
        return dict(**result, gpu=round(mean(valid), 3) if valid else None, proben=samples)
    finally:
        pdh.PdhCloseQuery(q)


def warten(name):
    start = time.monotonic()
    while True:
        result = pruefen()
        with (ROOT / "grundlast.jsonl").open("a", encoding="utf8") as file:
            print(json.dumps(dict(reihe=name, **result)), file=file)
        print(name, result["cpu"], result["fremd"], result["gpu"], result["top"], flush=True)
        if result["fremd"] < GRENZE:
            return result
        if time.monotonic()-start + 130 > 5400:
            raise TimeoutError("Keine Ruhe innerhalb von 90 min")
        time.sleep(120)


if __name__ == "__main__":
    warten("vorbereitung")
