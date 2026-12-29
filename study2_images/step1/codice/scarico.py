"""Download of the external materials. It stops by itself on metered networks and resumes from where it was.
With the environment variable RETE_A_CONSUMO=si it also uses those.
Every file is checked before it is used: expected size and, where there is one, the checksum published by the source."""
import json
import os
import struct
import subprocess
import time
import urllib.error
import urllib.request
import zlib
from pathlib import Path

import comune as C


def rete() -> str:
    """"libera" (free), "a consumo" (metered), or "assente" (absent), according to macOS."""
    p = C.LOCALE / "programmi" / "rete"
    if not p.exists():
        subprocess.run(["swiftc", "-O", str(C.STEP1 / "codice" / "rete.swift"), "-o", str(p)], check=True)
    return subprocess.run([str(p)], capture_output=True, text=True).stdout.strip()


def aspetta() -> None:
    detto, buone = False, {"libera", "a consumo"} if os.environ.get("RETE_A_CONSUMO") == "si" else {"libera"}
    while (r := rete()) not in buone:
        if not detto:
            print(time.strftime("%H:%M"), f"rete {r}: in pausa", flush=True)
            detto = True
        time.sleep(60)


def byte(url: str, a: int | None = None, b: int | None = None, prove: int = 6, libera: bool = True) -> bytes:
    """Content of an address, or only the bytes from a to b included."""
    err = None
    for k in range(prove):
        if libera:
            aspetta()
        try:
            h = {"User-Agent": "curl/8.7.1"} | ({"Range": f"bytes={a}-{b}"} if a is not None else {})
            with urllib.request.urlopen(urllib.request.Request(url, headers=h), timeout=120) as r:
                d = r.read()
                if a is not None and (r.status != 206 or len(d) != b - a + 1):
                    raise RuntimeError(f"stato {r.status}, {len(d)} byte")
                return d
        except Exception as e:                                    # unstable network: try again, more and more slowly
            err = e
            if isinstance(e, urllib.error.HTTPError) and e.code == 429:           # the site asks to slow down, and usually says by how much
                dopo = e.headers.get("Retry-After", "")
                time.sleep(min(int(dopo), 300) if dopo.isdigit() else 60)
            else:
                time.sleep(3 * (k + 1))
    raise RuntimeError(f"{url} {a}-{b}: {err}")


def salva(dest: Path, d: bytes) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    t = dest.with_name(dest.name + ".parziale")
    t.write_bytes(d)
    os.replace(t, dest)


def file(url: str, dest: Path, dim: int, pezzo: int = 16 << 20) -> None:
    """Large file, in pieces: if interrupted, it resumes from the last whole piece."""
    if dest.exists() and dest.stat().st_size == dim:
        return
    dest.parent.mkdir(parents=True, exist_ok=True)
    t = dest.with_name(dest.name + ".parziale")
    with open(t, "ab") as f:
        pos = f.tell()
        if pos > dim:
            f.truncate(0)
            pos = 0
        while pos < dim:
            f.write(byte(url, pos, min(pos + pezzo, dim) - 1))
            f.flush()
            pos = f.tell()
    assert t.stat().st_size == dim, dest
    os.replace(t, dest)


def zip_indice(url: str, dim: int, libera: bool = True) -> dict:
    """{name: [position, compressed bytes, full bytes, method, crc]} of a remote zip archive (without the 64-bit extension)."""
    q = min(dim, 1 << 17)
    c = byte(url, dim - q, dim - 1, libera=libera)
    i = c.rfind(b"PK\5\6")
    n, lung, pos = struct.unpack("<HII", c[i + 10:i + 20])
    d = c[pos - (dim - q):][:lung] if pos >= dim - q else byte(url, pos, pos + lung - 1, libera=libera)
    out, k = {}, 0
    while d[k:k + 4] == b"PK\1\2":
        met, crc, cs, us = struct.unpack("<H", d[k + 10:k + 12]) + struct.unpack("<III", d[k + 16:k + 28])
        a, b, e = struct.unpack("<HHH", d[k + 28:k + 34])
        out[d[k + 46:k + 46 + a].decode("utf8", "replace")] = [struct.unpack("<I", d[k + 42:k + 46])[0], cs, us, met, crc]
        k += 46 + a + b + e
    assert len(out) == n, (len(out), n)
    return out


def zip_file(url: str, v: list) -> bytes:
    """A single file from a remote zip archive, with the CRC check."""
    pos, cs, us, met, crc = v
    t = byte(url, pos, pos + 30 + 1024 + cs - 1) if cs else b""
    a, b = struct.unpack("<HH", t[26:30])
    d = t[30 + a + b:][:cs]
    d = d if met == 0 else zlib.decompressobj(-15).decompress(d)
    assert len(d) == us and zlib.crc32(d) == crc, "file rovinato nello scarico"
    return d


def leggi_json(p: Path):
    return json.loads(p.read_text(encoding="utf-8"))
