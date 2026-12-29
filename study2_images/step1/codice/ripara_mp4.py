# Opens the two films of van Elk et al. (2019) whose MP4 structure is broken (Awe09.mp4 and neutral08.mp4).
# The originals are read, never written.
"""Video/audio decoding helpers.

Inputs are opened read-only; every temporary file (decoded audio, repaired
copies, synthetic clips) lives in ``locale.nosync/temporanei`` and is deleted after use.

Main entry points
-----------------
probe(path)                      -> dict of container/stream metadata (ffprobe)
decodable(path)                  -> context manager yielding a DecodeSource; repairs two kinds of
                                    damaged MP4 into a temporary MKV when needed (see below)
iter_frames(path, w, h, ...)     -> generator of uint8 frames from an ffmpeg pipe (deterministic)
read_audio(path, sr, ...)        -> float32 audio (stereo -> explicit mean downmix)
ebur128(path)                    -> integrated loudness (LUFS), loudness range, true peak
integrity_scan(path)             -> decode errors, undecodable frames and damaged time spans of a file
                                    that ffprobe opens normally (e.g. one corrupted block mid-file)

Damaged-file repair (only used for files that ffprobe cannot open)
------------------------------------------------------------------
1. ``moov`` intact, file head overwritten: the sample table still points to valid data
   for part of the file. We rebuild a valid header in a temporary copy, find the first
   keyframe after the damaged region (every sample is checked as a well-formed AVCC NAL
   chain) and stream-copy the clean tail into an MKV. Coverage < 100 % is reported.
2. ``mdat`` intact, ``moov`` lost: for streams written by the same encoder as the intact
   sibling files (AVCC, 4-byte NAL lengths, one access-unit delimiter per frame, AAC-LC
   in interleaved chunks) we walk the ``mdat``, separate video samples from audio chunks,
   rebuild an Annex-B H.264 stream with SPS/PPS taken from an intact sibling of the same
   encoder and decode the audio chunks through ADTS wrapping. The walker reproduces the
   sample tables of intact siblings exactly and the decoded frames/audio are bit-identical
   to the normal decode (checked by ``validate_mdat_walker``).
"""
from __future__ import annotations

import contextlib
import json
import os
import shutil
import struct
import subprocess
import tempfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterator

import numpy as np

CACHE = Path(__file__).resolve().parents[2] / "locale.nosync" / "temporanei"   # temporary files stay in locale.nosync/

FFMPEG = shutil.which("ffmpeg") or "/opt/homebrew/bin/ffmpeg"
FFPROBE = shutil.which("ffprobe") or "/opt/homebrew/bin/ffprobe"
TMP_ROOT = CACHE / "s2_tmp"
REPAIR_VERSION = "repair_v1"
SWS = "area+accurate_rnd+full_chroma_int"


# --------------------------------------------------------------------------------------
# temporary directories
# --------------------------------------------------------------------------------------
@contextlib.contextmanager
def temp_dir(prefix: str = "s2") -> Iterator[Path]:
    """Private temporary directory, removed on exit."""
    TMP_ROOT.mkdir(parents=True, exist_ok=True)
    d = Path(tempfile.mkdtemp(prefix=f"{prefix}_", dir=TMP_ROOT))
    try:
        yield d
    finally:
        shutil.rmtree(d, ignore_errors=True)


def run(cmd: list[str], check: bool = True, **kw) -> subprocess.CompletedProcess:
    r = subprocess.run(cmd, capture_output=True, **kw)
    if check and r.returncode != 0:
        raise RuntimeError(f"command failed ({r.returncode}): {' '.join(map(str, cmd[:6]))} ...\n"
                           f"{r.stderr.decode(errors='replace')[-800:]}")
    return r


# --------------------------------------------------------------------------------------
# probing
# --------------------------------------------------------------------------------------
def _ratio(s: str | None) -> float | None:
    if not s or s in ("0/0", "N/A"):
        return None
    if "/" in s:
        a, b = s.split("/")
        return float(a) / float(b) if float(b) else None
    return float(s)


def ffprobe_json(path: Path) -> dict:
    r = run([FFPROBE, "-v", "error", "-print_format", "json", "-show_format", "-show_streams",
             str(path)], check=False)
    if r.returncode != 0:
        raise RuntimeError(r.stderr.decode(errors="replace").strip()[-300:])
    return json.loads(r.stdout)


def probe(path: Path) -> dict:
    """Flat metadata summary. Raises RuntimeError if ffprobe cannot open the file."""
    j = ffprobe_json(Path(path))
    fmt = j.get("format", {})
    v = next((s for s in j.get("streams", []) if s.get("codec_type") == "video"), None)
    a = next((s for s in j.get("streams", []) if s.get("codec_type") == "audio"), None)
    out = {
        "container": fmt.get("format_name"),
        "duration_s": float(fmt["duration"]) if fmt.get("duration") else None,
        "bitrate_kbps": round(float(fmt["bit_rate"]) / 1000, 1) if fmt.get("bit_rate") else None,
        "encoder_tag": (fmt.get("tags") or {}).get("encoder") or ((v or {}).get("tags") or {}).get("encoder"),
        "video_present": v is not None,
        "video_codec": (v or {}).get("codec_name"),
        "video_profile": (v or {}).get("profile"),
        "width": (v or {}).get("width"),
        "height": (v or {}).get("height"),
        "pix_fmt": (v or {}).get("pix_fmt"),
        "fps_avg": _ratio((v or {}).get("avg_frame_rate")),
        "fps_r": _ratio((v or {}).get("r_frame_rate")),
        "n_frames": int(v["nb_frames"]) if v and v.get("nb_frames", "N/A") not in ("N/A", None) else None,
        "video_duration_s": float(v["duration"]) if v and v.get("duration") else None,
        "video_bitrate_kbps": round(float(v["bit_rate"]) / 1000, 1) if v and v.get("bit_rate") else None,
        "has_b_frames": (v or {}).get("has_b_frames"),
        "audio_present": a is not None,
        "audio_codec": (a or {}).get("codec_name"),
        "audio_sample_rate": int(a["sample_rate"]) if a and a.get("sample_rate") else None,
        "audio_channels": (a or {}).get("channels"),
        "audio_duration_s": float(a["duration"]) if a and a.get("duration") else None,
        "audio_bitrate_kbps": round(float(a["bit_rate"]) / 1000, 1) if a and a.get("bit_rate") else None,
    }
    return out


# --------------------------------------------------------------------------------------
# minimal MP4 box parsing (read-only, in memory)
# --------------------------------------------------------------------------------------
_CONTAINERS = {b"moov", b"trak", b"mdia", b"minf", b"stbl", b"edts", b"dinf", b"udta"}


def top_level_boxes(data: bytes) -> list[tuple[str, int, int]]:
    """(type, offset, size) of top-level boxes until the structure breaks."""
    out, pos, n = [], 0, len(data)
    while pos + 8 <= n:
        sz, typ = struct.unpack(">I4s", data[pos:pos + 8])
        if sz == 1:
            sz = struct.unpack(">Q", data[pos + 8:pos + 16])[0]
        elif sz == 0:
            sz = n - pos
        try:
            t = typ.decode("ascii")
        except UnicodeDecodeError:
            t = None
        if t is None or not t.isprintable() or sz < 8 or pos + sz > n:
            out.append(("<invalid>", pos, n - pos))
            break
        out.append((t, pos, sz))
        pos += sz
    return out


def _walk_boxes(data: bytes, start: int, end: int, out: list, depth: int = 0) -> list:
    pos = start
    while pos + 8 <= end:
        sz, typ = struct.unpack(">I4s", data[pos:pos + 8])
        hdr = 8
        if sz == 1:
            sz = struct.unpack(">Q", data[pos + 8:pos + 16])[0]
            hdr = 16
        if sz < 8 or pos + sz > end:
            break
        out.append((depth, typ, pos, sz))
        if typ in _CONTAINERS:
            _walk_boxes(data, pos + hdr, pos + sz, out, depth + 1)
        pos += sz
    return out


def moov_tracks(data: bytes, moov_offset: int | None = None) -> list[dict]:
    """Parse the sample tables of every track of the (last) moov box found in ``data``."""
    if moov_offset is None:
        i = data.rfind(b"moov")
        if i < 4:
            return []
        moov_offset = i - 4
    size = struct.unpack(">I", data[moov_offset:moov_offset + 4])[0]
    boxes = _walk_boxes(data, moov_offset, min(len(data), moov_offset + size), [])
    tracks: list[dict] = []
    cur: dict | None = None
    for _, t, p, s in boxes:
        if t == b"trak":
            cur = {}
            tracks.append(cur)
        if cur is None:
            continue
        if t == b"hdlr":
            cur["type"] = data[p + 16:p + 20].decode("latin1")
        elif t == b"mdhd":
            v = data[p + 8]
            if v == 0:
                cur["timescale"], cur["duration"] = struct.unpack(">II", data[p + 20:p + 28])
            else:
                cur["timescale"] = struct.unpack(">I", data[p + 28:p + 32])[0]
                cur["duration"] = struct.unpack(">Q", data[p + 32:p + 40])[0]
        elif t == b"stco":
            n = struct.unpack(">I", data[p + 12:p + 16])[0]
            cur["stco"] = list(struct.unpack(f">{n}I", data[p + 16:p + 16 + 4 * n]))
        elif t == b"co64":
            n = struct.unpack(">I", data[p + 12:p + 16])[0]
            cur["stco"] = list(struct.unpack(f">{n}Q", data[p + 16:p + 16 + 8 * n]))
        elif t == b"stsz":
            ss, n = struct.unpack(">II", data[p + 12:p + 20])
            cur["stsz"] = list(struct.unpack(f">{n}I", data[p + 20:p + 20 + 4 * n])) if ss == 0 else [ss] * n
        elif t == b"stsc":
            n = struct.unpack(">I", data[p + 12:p + 16])[0]
            cur["stsc"] = [struct.unpack(">III", data[p + 16 + 12 * i:p + 28 + 12 * i]) for i in range(n)]
        elif t == b"stss":
            n = struct.unpack(">I", data[p + 12:p + 16])[0]
            cur["stss"] = list(struct.unpack(f">{n}I", data[p + 16:p + 16 + 4 * n]))
        elif t == b"stts":
            n = struct.unpack(">I", data[p + 12:p + 16])[0]
            cur["stts"] = [struct.unpack(">II", data[p + 16 + 8 * i:p + 24 + 8 * i]) for i in range(n)]
    for tr in tracks:
        tr["samples"] = _sample_offsets(tr)
    return tracks


def _sample_offsets(tr: dict) -> list[tuple[int, int]]:
    if not all(k in tr for k in ("stco", "stsz", "stsc")):
        return []
    res, si, stsc = [], 0, tr["stsc"]
    for ci, off in enumerate(tr["stco"], 1):
        spc = [e[1] for e in stsc if e[0] <= ci][-1]
        o = off
        for _ in range(spc):
            if si >= len(tr["stsz"]):
                break
            res.append((o, tr["stsz"][si]))
            o += tr["stsz"][si]
            si += 1
    return res


def avcc_parameter_sets(data: bytes) -> tuple[list[bytes], list[bytes]]:
    """SPS and PPS NAL units stored in the avcC box of an intact MP4."""
    i = data.rfind(b"avcC")
    if i < 0:
        return [], []
    p = i + 4
    nsps = data[p + 5] & 31
    q = p + 6
    sps, pps = [], []
    for _ in range(nsps):
        n = int.from_bytes(data[q:q + 2], "big")
        sps.append(data[q + 2:q + 2 + n])
        q += 2 + n
    npps = data[q]
    q += 1
    for _ in range(npps):
        n = int.from_bytes(data[q:q + 2], "big")
        pps.append(data[q + 2:q + 2 + n])
        q += 2 + n
    return sps, pps


def aac_config(data: bytes) -> tuple[int, int, int] | None:
    """(object type, sampling-frequency index, channel configuration) from the esds box."""
    i = data.rfind(b"esds")
    if i < 0:
        return None
    j = data.find(b"\x05", i + 8, i + 80)  # DecoderSpecificInfo tag
    while j != -1:
        k = j + 1
        while data[k] & 0x80:  # variable-length size
            k += 1
        k += 1
        b0, b1 = data[k], data[k + 1]
        ot, sfi, ch = b0 >> 3, ((b0 & 7) << 1) | (b1 >> 7), (b1 >> 3) & 15
        if 1 <= ot <= 5 and sfi < 13 and 1 <= ch <= 7:
            return ot, sfi, ch
        j = data.find(b"\x05", j + 1, i + 80)
    return None


_VALID_NAL = {1, 5, 6, 7, 8, 12}
_AUD = b"\x00\x00\x00\x02\x09"


def _nal_ok(d: bytes, p: int, end: int) -> tuple[bool, int, int]:
    if p + 5 > end:
        return False, 0, 0
    n = int.from_bytes(d[p:p + 4], "big")
    h = d[p + 4]
    return (1 <= n <= end - p - 4 and not (h & 0x80) and (h & 0x1F) in _VALID_NAL), n, h & 0x1F


def sample_is_wellformed(d: bytes, off: int, size: int) -> bool:
    """True if [off, off+size) parses exactly as a chain of plausible AVCC NAL units."""
    p, end = off, off + size
    if end > len(d):
        return False
    while p < end:
        if d[p:p + 5] == _AUD:
            p += 6
            continue
        ok, n, _ = _nal_ok(d, p, end)
        if not ok:
            return False
        p += 4 + n
    return p == end


def _video_start_here(d: bytes, p: int, end: int) -> bool:
    if d[p:p + 5] != _AUD:
        return False
    q, k = p + 6, 0
    while q < end and k < 6:
        if d[q:q + 5] == _AUD:
            return False
        ok, n, t = _nal_ok(d, q, end)
        if not ok:
            return False
        if t in (1, 5):
            return True
        q += 4 + n
        k += 1
    return False


def walk_mdat(d: bytes, start: int, end: int) -> tuple[list[tuple[int, int]], list[tuple[int, int]]]:
    """Split an AUD-delimited interleaved mdat into video samples and audio chunks."""
    vs: list[tuple[int, int]] = []
    ac: list[tuple[int, int]] = []
    p = d.find(_AUD, start, end)
    astart = None
    while 0 <= p < end:
        if _video_start_here(d, p, end):
            if astart is not None:
                ac.append((astart, p - astart))
                astart = None
            q = p + 6
            while q < end and d[q:q + 5] != _AUD:
                ok, n, _ = _nal_ok(d, q, end)
                if not ok:
                    break
                q += 4 + n
            vs.append((p, q - p))
            p = q
        else:
            if astart is None:
                astart = p
            nxt = d.find(_AUD, p + 1, end)
            while nxt != -1 and not _video_start_here(d, nxt, end):
                nxt = d.find(_AUD, nxt + 1, end)
            if nxt == -1:
                ac.append((astart, end - astart))
                break
            p = nxt
    return vs, ac


def annexb_stream(d: bytes, samples: list[tuple[int, int]], sps: list[bytes], pps: list[bytes]) -> bytes:
    out = bytearray()
    for x in sps + pps:
        out += b"\x00\x00\x00\x01" + x
    for o, s in samples:
        q, end = o, o + s
        while q < end:
            n = int.from_bytes(d[q:q + 4], "big")
            out += b"\x00\x00\x00\x01" + d[q + 4:q + 4 + n]
            q += 4 + n
    return bytes(out)


def adts_header(payload_len: int, object_type: int = 2, sfi: int = 3, ch: int = 2) -> bytes:
    n = payload_len + 7
    if n > 8191:
        raise ValueError("ADTS frame too long")
    prof = object_type - 1
    return bytes([0xFF, 0xF1, (prof << 6) | (sfi << 2) | (ch >> 2), ((ch & 3) << 6) | ((n >> 11) & 3),
                  (n >> 3) & 0xFF, ((n & 7) << 5) | 0x1F, 0xFC])


def _decode_adts_chunks(d: bytes, chunks: list[tuple[int, int]], cfg: tuple[int, int, int],
                        tmp: Path) -> tuple[np.ndarray, int, list[str]]:
    """Decode raw AAC chunks (several frames each) via one ADTS header per chunk."""
    ot, sfi, ch = cfg
    sr = [96000, 88200, 64000, 48000, 44100, 32000, 24000, 22050, 16000, 12000, 11025, 8000, 7350][sfi]
    buf = bytearray()
    for o, s in chunks:
        buf += adts_header(s, ot, sfi, ch) + d[o:o + s]
    p = tmp / "chunks.aac"
    p.write_bytes(bytes(buf))
    r = run([FFMPEG, "-v", "error", "-nostdin", "-f", "aac", "-i", str(p), "-ac", str(ch), "-ar", str(sr),
             "-f", "f32le", "pipe:1"], check=False)
    errs = [ln for ln in r.stderr.decode(errors="replace").splitlines()
            if ln.strip() and "non monotonically increasing dts" not in ln]
    x = np.frombuffer(r.stdout, np.float32).reshape(-1, ch)
    return x, sr, errs


def validate_mdat_walker(path: Path) -> dict:
    """On an intact sibling: does walk_mdat reproduce the real sample tables, and is the
    Annex-B/ADTS rebuild bit-identical to the normal decode?"""
    d = Path(path).read_bytes()
    mdat = next((o for t, o, s in top_level_boxes(d) if t == "mdat"), None)
    if mdat is None:
        return {"file": Path(path).name, "ok": False, "reason": "no mdat"}
    msz = struct.unpack(">I", d[mdat:mdat + 4])[0]
    vs, ac = walk_mdat(d, mdat + 8, mdat + msz)
    tracks = moov_tracks(d)
    tv = next(t for t in tracks if t.get("type") == "vide")
    ta = next(t for t in tracks if t.get("type") == "soun")
    true_ac, si = [], 0
    for ci, off in enumerate(ta["stco"], 1):
        spc = [e[1] for e in ta["stsc"] if e[0] <= ci][-1]
        true_ac.append((off, sum(ta["stsz"][si:si + spc])))
        si += spc
    sps, pps = avcc_parameter_sets(d)
    with temp_dir("walkval") as tmp:
        (tmp / "v.h264").write_bytes(annexb_stream(d, vs, sps, pps))
        g = ["-f", "rawvideo", "-pix_fmt", "gray", "-s", "160x90", "pipe:1"]
        a1 = run([FFMPEG, "-v", "error", "-nostdin", "-i", str(path), "-an"] + g).stdout
        a2 = run([FFMPEG, "-v", "error", "-nostdin", "-f", "h264", "-framerate", "29.97",
                  "-i", str(tmp / "v.h264")] + g).stdout
        cfg = aac_config(d)
        x, sr, _ = _decode_adts_chunks(d, ac, cfg, tmp)
        ch = cfg[2]
        ref = np.frombuffer(run([FFMPEG, "-v", "error", "-nostdin", "-i", str(path), "-vn", "-ac", str(ch),
                                 "-ar", str(sr), "-f", "f32le", "pipe:1"]).stdout, np.float32).reshape(-1, ch)
    return {"file": Path(path).name, "video_table_identical": vs == tv["samples"],
            "audio_chunks_identical": ac == true_ac, "video_bit_identical": a1 == a2 and len(a1) > 0,
            "audio_bit_identical": bool(x.shape == ref.shape and np.array_equal(x, ref)),
            "n_video": len(vs), "n_audio_chunks": len(ac)}


# --------------------------------------------------------------------------------------
# decodable sources
# --------------------------------------------------------------------------------------
@dataclass
class DecodeSource:
    original: Path
    path: Path                    # file to feed to ffmpeg (original, or a temporary repaired MKV)
    status: str                   # ok | repaired_rebuilt | repaired_partial | failed
    coverage_start_s: float = 0.0  # position of decoded material within the original clip
    coverage_end_s: float | None = None
    notes: list[str] = field(default_factory=list)
    info: dict = field(default_factory=dict)

    @property
    def ok(self) -> bool:
        return self.status != "failed"


def _repair_moov_intact(d: bytes, src: Path, tmp: Path) -> DecodeSource:
    moov = d.rfind(b"moov") - 4
    tracks = moov_tracks(d, moov)
    tv = next((t for t in tracks if t.get("type") == "vide"), None)
    ta = next((t for t in tracks if t.get("type") == "soun"), None)
    if tv is None or not tv["samples"]:
        return DecodeSource(src, src, "failed", notes=["moov found but no video sample table"])
    last = max(o + s for o, s in tv["samples"])
    if last > moov:
        return DecodeSource(src, src, "failed", notes=["moov offsets point beyond the media data"])
    good = [sample_is_wellformed(d, o, s) for o, s in tv["samples"]]
    n = len(good)
    bad_idx = [i for i, g in enumerate(good) if not g]
    if not bad_idx:
        first_clean = 0
    else:
        first_clean = max(bad_idx) + 1
    keys = [k - 1 for k in tv.get("stss", range(1, n + 1))]
    start_key = next((k for k in keys if k >= first_clean), None)
    if start_key is None:
        return DecodeSource(src, src, "failed", notes=["no intact keyframe after damaged region"])
    damaged_end = max((tv["samples"][i][0] + tv["samples"][i][1] for i in bad_idx), default=0)
    # timing (constant frame duration assumed from stts)
    ts = tv.get("timescale", 29970)
    stts = tv.get("stts", [(n, 1000)])
    durs = np.concatenate([np.full(c, dt) for c, dt in stts])[:n]
    starts = np.concatenate([[0], np.cumsum(durs)[:-1]]) / ts
    t0 = float(starts[start_key])
    total = float(np.sum(durs) / ts)
    audio_note = "no audio track"
    if ta is not None and ta["samples"]:
        # audio samples located before the end of the damaged region are unusable
        a_ok_from = next((i for i, (o, s) in enumerate(ta["samples"]) if o >= damaged_end), None)
        if a_ok_from is not None:
            ats = ta.get("timescale", 48000)
            a_t = a_ok_from * 1024 / ats
            audio_note = f"audio clean from {a_t:.3f}s"
            if a_t > t0 + 1e-6:
                t0 = a_t  # start where both streams are clean
    fixed = tmp / "header_fixed.mp4"
    ftyp = struct.pack(">I4s4sI8s", 24, b"ftyp", b"mp42", 0, b"mp41isom")
    mdat_hdr = struct.pack(">I4s", moov - 24, b"mdat")
    with open(fixed, "wb") as f:
        f.write(ftyp + mdat_hdr)
        f.write(d[32:])
    out = tmp / "repaired.mkv"
    # seek just past the chosen keyframe without accurate seek -> output starts at that keyframe
    run([FFMPEG, "-v", "error", "-nostdin", "-noaccurate_seek", "-ss", f"{t0 + 1e-4:.6f}", "-i", str(fixed),
         "-map", "0:v:0", "-map", "0:a:0?", "-c", "copy", "-avoid_negative_ts", "make_zero", str(out)])
    fixed.unlink(missing_ok=True)
    return DecodeSource(src, out, "repaired_partial", coverage_start_s=t0, coverage_end_s=total,
                        notes=[f"file head overwritten: {len(bad_idx)}/{n} video samples malformed",
                               f"decoded from keyframe at {t0:.3f}s to {total:.3f}s", audio_note],
                        info={"n_video_samples": n, "n_malformed": len(bad_idx), "first_clean_keyframe": start_key,
                              "damaged_bytes": damaged_end})


def _repair_rebuild(d: bytes, src: Path, refs: list[Path], tmp: Path) -> DecodeSource:
    boxes = top_level_boxes(d)
    mdat = next(((o, s) for t, o, s in boxes if t == "mdat"), None)
    if mdat is None:
        return DecodeSource(src, src, "failed", notes=["neither moov nor mdat recoverable"])
    o, s = mdat
    hdr = 16 if struct.unpack(">I", d[o:o + 4])[0] == 1 else 8
    vs, ac = walk_mdat(d, o + hdr, min(len(d), o + s))
    if len(vs) < 10:
        return DecodeSource(src, src, "failed", notes=["mdat does not contain an AUD-delimited AVCC stream"])
    notes = []
    sizes = np.array([x[1] for x in ac]) if ac else np.array([])
    keep = list(ac)
    if len(sizes) >= 3:
        med = float(np.median(sizes))
        dropped = [(a, b) for a, b in ac if b > 3 * med]
        keep = [(a, b) for a, b in ac if b <= 3 * med]
        if dropped:
            notes.append(f"dropped {len(dropped)} implausible audio region(s) ({sum(b for _, b in dropped)} bytes; "
                         f"median chunk {med:.0f} bytes) - treated as damaged data")
    # choose SPS/PPS from intact siblings: the candidate that decodes without any error
    tried = []
    best = None
    seen = set()
    for ref in refs:
        rd = Path(ref).read_bytes()
        sps, pps = avcc_parameter_sets(rd)
        key = tuple(sps + pps)
        if not sps or key in seen:
            continue
        seen.add(key)
        h264 = tmp / "video.h264"
        h264.write_bytes(annexb_stream(d, vs, sps, pps))
        r = run([FFMPEG, "-v", "error", "-nostdin", "-f", "h264", "-framerate", "29.97", "-i", str(h264),
                 "-f", "null", "-"], check=False)
        nerr = len([ln for ln in r.stderr.decode(errors="replace").splitlines() if ln.strip()])
        tried.append((Path(ref).name, nerr))
        if nerr == 0:
            best = (ref, sps, pps, rd)
            break
    if best is None:
        return DecodeSource(src, src, "failed", notes=[f"no sibling SPS/PPS decodes cleanly: {tried}"])
    ref, sps, pps, rd = best
    h264 = tmp / "video.h264"
    h264.write_bytes(annexb_stream(d, vs, sps, pps))
    cfg = aac_config(rd)
    inputs = ["-f", "h264", "-framerate", "29.97", "-i", str(h264)]
    maps = ["-map", "0:v:0"]
    audio_s = 0.0
    if keep and cfg is not None:
        x, sr, errs = _decode_adts_chunks(d, keep, cfg, tmp)
        if errs:
            notes.append(f"audio decode reported {len(errs)} error line(s)")
        if len(x):
            raw = tmp / "audio.f32"
            raw.write_bytes(np.ascontiguousarray(x, dtype=np.float32).tobytes())
            inputs += ["-f", "f32le", "-ar", str(sr), "-ac", str(cfg[2]), "-i", str(raw)]
            maps += ["-map", "1:a:0"]
            audio_s = len(x) / sr
    out = tmp / "repaired.mkv"
    run([FFMPEG, "-v", "error", "-nostdin"] + inputs + maps + ["-c:v", "copy", "-c:a", "pcm_f32le", str(out)])
    nfr = len(vs)
    notes.insert(0, f"moov lost; rebuilt from mdat with SPS/PPS of {Path(ref).name}: {nfr} frames "
                    f"({nfr / 29.97:.2f}s at 29.97 fps), audio {audio_s:.2f}s, 0 video decode errors")
    return DecodeSource(src, out, "repaired_rebuilt", 0.0, nfr / 29.97, notes=notes,
                        info={"n_video_samples": nfr, "n_audio_chunks": len(keep), "sps_from": Path(ref).name,
                              "audio_s": audio_s, "sps_tried": tried})


@contextlib.contextmanager
def decodable(path: Path, refs: list[Path] | None = None) -> Iterator[DecodeSource]:
    """Yield a DecodeSource for ``path``; repaired copies are deleted on exit."""
    path = Path(path)
    first_err = None
    try:
        probe(path)
    except RuntimeError as e:
        first_err = str(e) or "ffprobe error"
    if first_err is None:
        yield DecodeSource(path, path, "ok")
        return
    with temp_dir("repair") as tmp:
        d = path.read_bytes()
        boxes = top_level_boxes(d)
        has_moov_sig = d.rfind(b"moov") >= 4 and d.rfind(b"mvhd") > d.rfind(b"moov")
        try:
            if has_moov_sig and moov_tracks(d):
                srcobj = _repair_moov_intact(d, path, tmp)
            else:
                srcobj = _repair_rebuild(d, path, refs or [], tmp)
        except Exception as e:  # pragma: no cover - defensive
            srcobj = DecodeSource(path, path, "failed", notes=[f"repair error: {e!r}"])
        msg = first_err.splitlines()[-1] if first_err else "error"
        msg = msg.replace(str(path), path.name)  # never store private absolute paths
        srcobj.notes.insert(0, f"ffprobe: {msg}")
        srcobj.info["top_level_boxes"] = [(t, o, s) for t, o, s in boxes[:6]]
        if srcobj.ok:
            try:
                p = probe(srcobj.path)
                srcobj.info["repaired_probe"] = p
                if srcobj.coverage_end_s is None:
                    srcobj.coverage_end_s = p.get("duration_s")
            except RuntimeError as e:
                srcobj.status = "failed"
                srcobj.notes.append(f"repaired copy not readable: {e}")
        yield srcobj


# --------------------------------------------------------------------------------------
# decoding
# --------------------------------------------------------------------------------------
def iter_frames(path: Path, width: int, height: int, pix_fmt: str = "rgb24", fps: float | str | None = None,
                start: float | None = None, duration: float | None = None, threads: int = 1,
                crop: str | None = None, pts_out: list | None = None) -> Iterator[np.ndarray]:
    """Deterministic frame reader. ``fps=None`` returns every decoded frame (passthrough).
    Frames are scaled with area averaging to exactly width x height. If ``pts_out`` is a list,
    it receives the presentation time (s) of every yielded frame once the generator is
    exhausted (frames the decoder drops, e.g. in a corrupted span, leave gaps in these times).
    Single-threaded decoding by default: identical output for valid streams, and the only
    deterministic error concealment for corrupted ones (frame threading varies between runs)."""
    ch = {"rgb24": 3, "gray": 1}[pix_fmt]
    nbytes = width * height * ch
    vf = []
    if fps is not None:
        vf.append(f"fps={fps}:round=near")
    if pts_out is not None:
        vf.append("showinfo")
    if crop:
        vf.append(f"crop={crop}")
    vf.append(f"scale={width}:{height}:flags={SWS}")
    cmd = [FFMPEG, "-v", "info" if pts_out is not None else "error", "-nostdin", "-threads", str(threads)]
    if start is not None:
        cmd += ["-ss", f"{start:.6f}"]
    cmd += ["-i", str(path)]
    if duration is not None:
        cmd += ["-t", f"{duration:.6f}"]
    cmd += ["-an", "-sn", "-dn", "-vf", ",".join(vf)]
    if fps is None:
        cmd += ["-fps_mode", "passthrough"]
    cmd += ["-pix_fmt", pix_fmt, "-f", "rawvideo", "pipe:1"]
    TMP_ROOT.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryFile(dir=TMP_ROOT) as errf:
        proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=errf, bufsize=nbytes * 2)
        try:
            while True:
                buf = proc.stdout.read(nbytes)
                if len(buf) < nbytes:
                    break
                fr = np.frombuffer(buf, np.uint8)
                yield fr.reshape(height, width) if ch == 1 else fr.reshape(height, width, ch)
        finally:
            proc.stdout.close()
            rc = proc.wait()
        if rc not in (0, None):
            errf.seek(0)
            raise RuntimeError(f"ffmpeg frame decode failed ({rc}): {errf.read().decode(errors='replace')[-500:]}")
        if pts_out is not None:
            errf.seek(0)
            for line in errf.read().decode(errors="replace").splitlines():
                if "showinfo" in line and " pts_time:" in line:
                    pts_out.append(float(line.split(" pts_time:")[1].split()[0]))


def read_audio(path: Path, sr: int = 22050, mono: bool = True, start: float | None = None,
               duration: float | None = None, fill_gaps: bool = False) -> np.ndarray:
    """Float32 audio resampled with ffmpeg's default resampler. Stereo is downmixed as the
    explicit mean of the channels (not ffmpeg's -ac 1 matrix). Empty array if no audio.
    ``fill_gaps=True`` keeps the original timeline when the decoder drops undecodable packets
    (silence is inserted according to the packet timestamps, ``aresample=async=1``); without it
    the decoded audio after a corrupted span is shifted earlier by the length of the span."""
    cmd = [FFMPEG, "-v", "error", "-nostdin"]
    if start is not None:
        cmd += ["-ss", f"{start:.6f}"]
    cmd += ["-i", str(path)]
    if duration is not None:
        cmd += ["-t", f"{duration:.6f}"]
    cmd += ["-vn", "-sn", "-dn", "-map", "0:a:0?"]
    if fill_gaps:
        cmd += ["-af", "aresample=async=1:first_pts=0"]
    cmd += ["-ac", "2", "-ar", str(sr), "-f", "f32le", "pipe:1"]
    r = run(cmd)
    x = np.frombuffer(r.stdout, np.float32)
    if x.size == 0:
        return x
    x = x.reshape(-1, 2)
    return x.mean(axis=1).astype(np.float32) if mono else x


def ebur128(path: Path) -> dict:
    """EBU R128 integrated loudness (LUFS), loudness range (LU) and true peak (dBTP)."""
    r = run([FFMPEG, "-nostats", "-nostdin", "-i", str(path), "-map", "0:a:0", "-af", "ebur128=peak=true",
             "-f", "null", "-"], check=False)
    txt = r.stderr.decode(errors="replace")
    tail = txt[txt.rfind("Summary:"):] if "Summary:" in txt else ""
    out = {"lufs_integrated": np.nan, "loudness_range_lu": np.nan, "true_peak_dbtp": np.nan}

    def grab(label, unit):
        i = tail.find(label)
        if i < 0:
            return np.nan
        seg = tail[i + len(label):].strip().split()
        try:
            return float(seg[0]) if seg and (len(seg) < 2 or seg[1].startswith(unit)) else np.nan
        except ValueError:
            return np.nan
    if tail:
        out["lufs_integrated"] = grab("I:", "LUFS")
        out["loudness_range_lu"] = grab("LRA:", "LU")
        out["true_peak_dbtp"] = grab("Peak:", "dBFS")
    return out


# --------------------------------------------------------------------------------------
# integrity of files that open normally
# --------------------------------------------------------------------------------------
def _null_decode_errors(path: Path) -> dict:
    """Error lines of a full decode of the first video and audio stream, split by decoder. Each
    stream is decoded in its own single-threaded pass, so the counts are reproducible (with
    frame threading, concealment and the interleaving of collapsed log lines vary between runs)."""
    err = b""
    for m in ("0:v:0?", "0:a:0?"):
        r = run([FFMPEG, "-v", "error", "-nostdin", "-threads", "1", "-i", str(path), "-map", m,
                 "-f", "null", "-"], check=False)
        err += r.stderr + b"\n"
    v = a = other = 0
    for line in err.decode(errors="replace").splitlines():
        if not line.strip():
            continue
        lo = line.lower()
        if "[h264" in lo or "[hevc" in lo or "[mpeg4" in lo or "vist#" in lo or "dec:h264" in lo:
            v += 1
        elif "[aac" in lo or "aist#" in lo or "dec:aac" in lo or "[mp3" in lo:
            a += 1
        else:
            other += 1
    return {"decode_error_lines_video": v, "decode_error_lines_audio": a, "decode_error_lines_other": other}


def _frame_counts(path: Path, sel: str) -> tuple[int | None, int | None]:
    r = run([FFPROBE, "-v", "quiet", "-threads", "1", "-select_streams", f"{sel}:0", "-count_frames", "-show_entries",
             "stream=nb_frames,nb_read_frames", "-of", "json", str(path)], check=False)
    try:
        st = json.loads(r.stdout or b"{}").get("streams", [{}])[0]
        f = st.get("nb_frames")
        rd = st.get("nb_read_frames")
        return (int(f) if f not in (None, "N/A") else None), (int(rd) if rd not in (None, "N/A") else None)
    except (ValueError, IndexError, json.JSONDecodeError):
        return None, None


def _sample_times(tr: dict) -> np.ndarray:
    """Decode-order start time (s) of every sample from the stts table."""
    d = np.concatenate([np.full(n, dt, dtype=np.int64) for n, dt in tr.get("stts", [])]) if tr.get("stts") else np.zeros(0, np.int64)
    return np.concatenate([[0], np.cumsum(d)])[:-1] / float(tr["timescale"]) if d.size else d.astype(float)


def damaged_spans_mp4(path: Path) -> dict:
    """Time spans of an MP4 whose sample table is intact but whose video samples are not
    well-formed AVCC NAL chains (bytes overwritten). A video span runs from the video sample
    BEFORE the first malformed one (the overwritten block can begin inside that sample's slice
    data without breaking its NAL length fields; observed in one file, whose frame there decoded
    differently from run to run) to the next keyframe after the last malformed sample (P-frames
    until then reference corrupted pictures); the audio span covers every audio sample stored
    between the last intact video sample before and the first intact one after the damage, plus
    one AAC frame of decoder overlap. Only meaningful for streams of the source encoder."""
    d = Path(path).read_bytes()
    out = {"malformed_video_samples": 0, "damaged_video_spans": [], "damaged_audio_spans": [], "damaged_bytes": []}
    try:
        trs = moov_tracks(d)
    except Exception:  # pragma: no cover - defensive
        return out
    vt = next((t for t in trs if t.get("type") == "vide" and t.get("samples")), None)
    at = next((t for t in trs if t.get("type") == "soun" and t.get("samples")), None)
    if vt is None:
        return out
    bad = np.array([not sample_is_wellformed(d, o, sz) for o, sz in vt["samples"]], bool)
    out["malformed_video_samples"] = int(bad.sum())
    if not bad.any():
        return out
    vtimes = _sample_times(vt)
    vdur = vt["stts"][-1][1] / vt["timescale"]
    keys = sorted(k - 1 for k in vt.get("stss", range(1, len(vt["samples"]) + 1)))
    atimes = _sample_times(at) if at else None
    idx = np.flatnonzero(bad)
    runs, s0, prev = [], idx[0], idx[0]
    for i in idx[1:]:
        if i != prev + 1:
            runs.append((s0, prev))
            s0 = i
        prev = i
    runs.append((s0, prev))
    nsmp = len(vt["samples"])
    for a, b in runs:
        nxt = next((k for k in keys if k > b), nsmp)
        t_end = float(vtimes[nxt]) if nxt < nsmp else float(vtimes[-1] + vdur)
        a0 = a - 1 if a > 0 else a          # the sample holding the start of the block may look well-formed
        out["damaged_video_spans"].append((round(float(vtimes[a0]), 3), round(t_end, 3)))
        lo = sum(vt["samples"][a - 1]) if a > 0 else 0
        hi = vt["samples"][b + 1][0] if b + 1 < nsmp else len(d)
        out["damaged_bytes"].append((int(vt["samples"][a][0]), int(sum(vt["samples"][b]))))
        if at is not None:
            ai = [k for k, (o, sz) in enumerate(at["samples"]) if o < hi and o + sz > lo]
            if ai:
                adur = at["stts"][-1][1] / at["timescale"]
                out["damaged_audio_spans"].append((round(float(atimes[ai[0]]), 3),
                                                   round(float(atimes[ai[-1]] + 2 * adur), 3)))
    return out


def integrity_scan(path: Path) -> dict:
    """Decode a file that ffprobe opens and report whether every frame decodes.
    status: intact | damaged (undecodable frames; spans located when the MP4 sample table allows)."""
    path = Path(path)
    out = _null_decode_errors(path)
    out["video_frames_container"], out["video_frames_decoded"] = _frame_counts(path, "v")
    out["audio_frames_container"], out["audio_frames_decoded"] = _frame_counts(path, "a")
    vmiss = (out["video_frames_container"] or 0) - (out["video_frames_decoded"] or 0)
    amiss = (out["audio_frames_container"] or 0) - (out["audio_frames_decoded"] or 0)
    out["video_frames_undecodable"] = max(int(vmiss), 0)
    # AAC streams written with encoder priming report 1-2 fewer decoded frames: not damage
    out["audio_frames_undecodable"] = max(int(amiss), 0) if amiss > 2 else 0
    damaged = out["decode_error_lines_video"] > 0 or out["decode_error_lines_audio"] > 0 or vmiss > 0 or amiss > 2
    out["integrity"] = "damaged" if damaged else "intact"
    out.update({"malformed_video_samples": 0, "damaged_video_spans": [], "damaged_audio_spans": [], "damaged_bytes": []})
    if damaged:
        out.update(damaged_spans_mp4(path))
    return out


def make_synthetic_clip(out: Path, segments: list[dict], size: str = "320x180", fps: int = 30,
                        sr: int = 48000, vcodec: str = "libx264", extra: list[str] | None = None) -> Path:
    """Concatenate lavfi segments into one clip. Each segment: {"video": lavfi source string
    without duration, "audio": lavfi audio source, "d": seconds}. Used by the tests only."""
    cmd = [FFMPEG, "-v", "error", "-nostdin", "-y"]
    for sg in segments:
        sep = ":" if "=" in sg["video"] else "="
        cmd += ["-f", "lavfi", "-t", f"{sg['d']}", "-i", f"{sg['video']}{sep}s={size}:r={fps}"]
        cmd += ["-f", "lavfi", "-t", f"{sg['d']}", "-i", sg["audio"]]
    n = len(segments)
    parts = "".join(f"[{2 * i}:v]format=yuv420p,setsar=1[v{i}];[{2 * i + 1}:a]aresample={sr},"
                    f"aformat=channel_layouts=stereo[a{i}];" for i in range(n))
    parts += "".join(f"[v{i}][a{i}]" for i in range(n)) + f"concat=n={n}:v=1:a=1[v][a]"
    cmd += ["-filter_complex", parts, "-map", "[v]", "-map", "[a]", "-c:v", vcodec, "-g", "15",
            "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k"]
    cmd += (extra or []) + [str(out)]
    run(cmd)
    return out
