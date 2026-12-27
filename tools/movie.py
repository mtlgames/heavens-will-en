"""movie.py: the .pms movies as pictures and back, in place (docs/re/graphics.md, Movies).

A movie is a bare MPEG program stream in 2048-byte packs: H.264 Main@2.1, 480x272, 29.97 fps, in groups of pictures
(GOP) that open with an I frame and a 0xBF index packet, and ATRAC3plus audio in stream 0xBD. rebuild() encodes only the
GOPs with a changed frame and puts their data into the same packs: the movie keeps its size, every audio pack and clock
its bytes. (Container code after pmf.py of the weiss-schwarz-portable-second-turn project.)"""
import re
import struct
import subprocess
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
PACK, W, H, FPS = 2048, 480, 272, "30000/1001"
PTS_FRAMES = (16, 32, 48)
X264 = ("profile=main:level=2.1:ref=1:bframes=0:keyint=600:min-keyint=600:scenecut=0:aud=1:nal-hrd=vbr:pic-struct=1"
        ":no-8x8dct=1:weightp=0:colorprim=smpte170m:transfer=smpte170m:colormatrix=smpte170m:threads=1")
FFMPEG = ["ffmpeg", "-nostdin", "-v", "error"]


def source(name):
    """The dump's movie, from the unpacked archive."""
    return (ROOT / f"work/dat/data/movie/{name}.pms").read_bytes()


# ---- container

def pts_of(b):
    return ((b[0] >> 1) & 7) << 30 | b[1] << 22 | (b[2] >> 1) << 15 | b[3] << 7 | b[4] >> 1


def ts(prefix, v):
    """5-byte PES timestamp with the 4-bit prefix (3 = PTS of a PTS+DTS pair, 1 = its DTS)."""
    return bytes([prefix << 4 | ((v >> 30) & 7) << 1 | 1, (v >> 22) & 0xFF, ((v >> 15) & 0x7F) << 1 | 1,
                  (v >> 7) & 0xFF, (v & 0x7F) << 1 | 1])


def packs(data):
    """[(pack, [(stream id, offset, length with its 6-byte start, offset of the payload)])]."""
    out = []
    for at in range(0, len(data), PACK):
        pk = data[at:at + PACK]
        if pk[:4] != b"\0\0\1\xba":
            raise ValueError(f"no pack at {at:X}")
        o, items = 14 + (pk[13] & 7), []
        while o < PACK and pk[o:o + 3] == b"\0\0\1" and pk[o + 3] != 0xB9:
            n = struct.unpack_from(">H", pk, o + 4)[0]
            items.append((pk[o + 3], o, 6 + n, o + 9 + pk[o + 8] if pk[o + 3] in (0xE0, 0xBD) else o + 6))
            o += 6 + n
        out.append((pk, items))
    return out


def video(pk):
    return b"".join(p[pay:o + n] for p, items in pk for sid, o, n, pay in items if sid == 0xE0)


def access_units(es):
    """The stream split at its access unit delimiters."""
    at = [m.start() for m in re.finditer(b"\0\0\0\1\x09", es)]
    return [es[a:b] for a, b in zip(at, at[1:] + [len(es)])]


def gops(pk):
    """[(first pack, end, frames)] of the groups of pictures."""
    at = [p for p, (_, items) in enumerate(pk) if any(s == 0xBF for s, *_ in items)]
    out = []
    for a, b in zip(at, at[1:] + [len(pk)]):
        pay = next(pay for s, _, _, pay in pk[a][1] if s == 0xBF)
        out.append((a, b, struct.unpack_from(">H", pk[a][0], pay + 16)[0]))
    return out


def pad(n, raw):
    """A padding packet of n bytes that ends a pack; its body keeps the original's bytes, so a patch need not carry any."""
    return b"\0\0\1\xbe" + struct.pack(">H", n - 6) + raw[PACK - n + 6:]


def refill(old, units):
    """The packs of a GOP with other access units, or None when they do not fit. Audio packs keep their bytes."""
    es, ends = b"".join(units), np.cumsum([len(u) for u in units])
    pos, last, new, carried = 0, 0, [], []
    for p, (raw, items) in enumerate(old):
        sids = [s for s, *_ in items]
        if 0xE0 not in sids:
            new.append(raw)
            carried.append(0)
            continue
        head, pre = raw[:14 + (raw[13] & 7)], b""
        if p == 0:                              # system header, index, first frame with its time
            o, pay = next((o, pay) for s, o, _, pay in items if s == 0xE0)
            pre, pes, first = raw[len(head):o], bytearray(raw[o:pay]), pts_of(raw[o + 9:o + 14])
        else:
            pes = bytearray(b"\0\0\1\xe0\0\0\x81\0\0")
            full = PACK - len(head) - len(pes)
            starts = [j for j in range(1, len(ends)) if pos <= ends[j - 1] < pos + full]
            goal = next((t for t in PTS_FRAMES if t > last), None)
            k = starts[0] if starts and goal is not None and starts[0] >= goal else None
            if k is not None and ends[k - 1] < pos + full - 10:
                pes = bytearray(b"\0\0\1\xe0\0\0\x81\xc0\x0a") + ts(3, first + 3003 * k) + ts(1, first + 3003 * (k - 1))
                last = k
            elif k is not None:                 # it would start where the time goes: push it into the next pack
                n = int(pos + full - ends[k - 1])
                pes = bytearray(b"\0\0\1\xe0\0\0\x81\0") + bytes([n]) + b"\xff" * n
        room = PACK - len(head) - len(pre) - len(pes)
        take = min(room, len(es) - pos)
        if take <= 0 and p:
            new.append(head + pad(PACK - len(head), raw))
            carried.append(0)
            continue
        if 0 < room - take < 6:                 # too small for a padding packet
            pes[8] += room - take
            pes += b"\xff" * (room - take)
        struct.pack_into(">H", pes, 4, len(pes) - 6 + take)
        packet = head + pre + bytes(pes) + es[pos:pos + take]
        new.append(packet + (pad(PACK - len(packet), raw) if len(packet) < PACK else b""))
        pos += take
        carried.append(take)
    if pos < len(es):
        return None
    done = np.cumsum(carried)
    index = b"\1\xe0" + struct.pack(">4H", *(int(np.searchsorted(done, ends[k])) if k < len(ends) else 0 for k in range(4)))
    index += b"\0" * 4 + struct.pack(">HH", 2 + 4 * len(units), len(units))
    # each frame's size; bit 23 says that another frame follows in this GOP
    index += b"".join(struct.pack(">I", 0x800000 * (k < len(units)) + len(u)) for k, u in enumerate(units, 1))
    o = new[0].index(b"\0\0\1\xbf")
    if struct.unpack_from(">H", new[0], o + 4)[0] != len(index):
        raise ValueError("index of another length")
    new[0] = new[0][:o + 6] + index + new[0][o + 6 + len(index):]
    return b"".join(new)


# ---- pictures

def frames(data, first=0, count=None):
    """Yield the movie's frames as RGB arrays, in order, from the elementary stream (no seeking, nothing dropped)."""
    with tempfile.TemporaryDirectory() as tmp:
        es = Path(tmp) / "v.264"
        es.write_bytes(video(packs(data)))
        cmd = [*FFMPEG, "-r", FPS, "-i", str(es), "-fps_mode", "passthrough"]
        if first:
            cmd += ["-vf", f"select=gte(n\\,{first})"]
        if count is not None:
            cmd += ["-frames:v", str(count)]
        run = subprocess.Popen([*cmd, "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdin=subprocess.DEVNULL,
                               stdout=subprocess.PIPE)
        size = W * H * 3
        while len(raw := run.stdout.read(size)) == size:
            yield np.frombuffer(raw, np.uint8).reshape(H, W, 3).copy()
        run.stdout.close()
        if run.wait() and count is None:
            raise RuntimeError("ffmpeg could not decode the movie")


def drop_version(unit):
    """An access unit without x264's version string (SEI type 5)."""
    at = [m.start() - (m.start() > 0 and unit[m.start() - 1] == 0) for m in re.finditer(b"\0\0\1", unit)]
    parts = [unit[a:b] for a, b in zip(at, at[1:] + [len(unit)])]
    return b"".join(p for p in parts if not (p.lstrip(b"\0")[1] & 31 == 6 and p.lstrip(b"\0")[2] == 5))


def encode(pictures, crf):
    """Access units of the frames as one GOP."""
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp) / "v.264"
        subprocess.run([*FFMPEG[:1], *FFMPEG[2:], "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", FPS,
                        "-i", "-", "-vf", "scale=out_color_matrix=bt601:out_range=tv", "-pix_fmt", "yuv420p", "-c:v",
                        "libx264", "-preset", "slower", "-tune", "animation", "-crf", str(crf), "-maxrate", "3000k",
                        "-bufsize", "3000k", "-x264-params", X264, "-f", "h264", str(out)],
                       input=np.ascontiguousarray(pictures).tobytes(), check=True)
        units = [drop_version(u) for u in access_units(out.read_bytes())]
    if len(units) != len(pictures):
        raise ValueError(f"{len(units)} access units for {len(pictures)} frames")
    return units


def fit(old, pictures):
    """A GOP's packs with these frames, at the best quality that fits."""
    for crf in (14, 16, 18, 20, 22, 24, 27, 30, 34, 38):
        data = refill(old, encode(pictures, crf))
        if data:
            return data, crf
    raise ValueError("a GOP does not fit its packs")


def rebuild(data, edit, jobs=8):
    """(movie, worst crf used). edit(frame number, picture) returns the new picture, or None where nothing changes."""
    pk, at, out, worst = packs(data), 0, bytearray(data), 0
    todo, pictures = [], frames(data)
    with ThreadPoolExecutor(jobs) as pool:
        for a, b, n in gops(pk):
            group, changed = [], False
            for f in range(at, at + n):
                picture = next(pictures)
                new = edit(f, picture)
                changed |= new is not None
                group.append(picture if new is None else new)
            if changed:
                todo.append((a, pool.submit(fit, pk[a:b], np.stack(group))))
                if len(todo) > jobs * 2:            # hold back: decoded frames are large
                    todo[-jobs * 2][1].result()
            at += n
        for a, job in todo:
            new, crf = job.result()
            worst = max(worst, crf)
            out[a * PACK:a * PACK + len(new)] = new
    return bytes(out), worst


def audio(pk):
    """[(pack number, the pack)] of every pack with sound."""
    return [(n, p) for n, (p, items) in enumerate(pk) if any(s == 0xBD for s, *_ in items)]


def mistimed(pk):
    """Video packets whose time is not that of the first frame starting in them (as every packet of the dump's is)."""
    bad = 0
    for a, b, _ in gops(pk):
        starts = [0]
        for unit in access_units(video(pk[a:b])):
            starts.append(starts[-1] + len(unit))
        done, first = 0, None
        for p, items in pk[a:b]:
            for sid, o, size, pay in items:
                if sid != 0xE0:
                    continue
                end = done + o + size - pay
                if p[o + 7] & 0x80:
                    pts = pts_of(p[o + 9:o + 14])
                    dts = pts_of(p[o + 14:o + 19]) if p[o + 7] & 0x40 else pts
                    first = pts if first is None else first
                    k = next((i for i, s in enumerate(starts[:-1]) if done <= s < end), None)
                    bad += k is None or pts != first + 3003 * k or pts - dts != 3003
                done = end
    return bad


def problems(old, new):
    """What differs from the original's layout, sound and timing."""
    a, b, bad = packs(old), packs(new), []
    if len(old) != len(new) or gops(a) != gops(b):
        bad.append("size or GOPs differ")
    if any(x[:14] != y[:14] for (x, _), (y, _) in zip(a, b)):
        bad.append("a clock changed")
    if audio(a) != audio(b):
        bad.append("an audio pack changed")
    # each GOP starts at its original time
    firsts = [[next(pk[x][0][o + 9:o + 14] for s, o, *_ in pk[x][1] if s == 0xE0) for x, *_ in gops(pk)]
              for pk in (a, b)]
    if firsts[0] != firsts[1] or mistimed(b):
        bad.append("the video's timing changed")
    count = sum(n for *_, n in gops(b))
    if len(access_units(video(b))) != count or sum(1 for _ in frames(new)) != count:
        bad.append("frames are missing")
    return bad
