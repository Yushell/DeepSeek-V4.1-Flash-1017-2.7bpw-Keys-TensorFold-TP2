#!/usr/bin/env python3
"""List the chats the engine keeps on NVMe, and which of their saves are small ones (deltas). Read-only.

The engine reports nothing about this in /metrics or its log, so this is how to tell that SESSION_DELTA=1 is working.

  sudo python3 session_saves.py DIR                 the 8 largest chats: saves, size, length, how many are deltas
  sudo python3 session_saves.py DIR --since EPOCH   also one line per save written after EPOCH (take it with: date +%s)
  sudo python3 session_saves.py DIR --verify [N]    also check the newest N saves (default: all) against their SHA-256

DIR is ~/.cache/dsv41-tensorfold/sessions-<MODEL_NAME>, on either node. A chat is named by a hash of its first 1,024
token ids; no text is read or printed. Works on the TFSESS02 file format of TensorFold 83b5b7f1.
"""
import argparse
import concurrent.futures as cf
import hashlib
import os
import struct
import time

HEAD, SEG, IDS = 160, 80, 1


def read_head(path):
    with open(path, "rb") as f:
        b = f.read(HEAD)
        if b[:8] != b"TFSESS02":
            raise ValueError("not a TFSESS02 file")
        first, _, nseg = struct.unpack_from("<III", b, 116)
        segs = f.read(SEG * nseg)
        chat = None
        for i in range(nseg):
            kind, _, nbytes, off = struct.unpack_from("<IIQQ", segs, SEG * i + 40)
            if kind == IDS and first == 0:
                f.seek(off)
                chat = hashlib.sha256(f.read(min(nbytes, 4096))).hexdigest()[:8]
                break
    st = os.stat(path)
    base = b[64:80]
    return {"path": path, "key": b[48:64], "base": base if any(base) else None, "chat": chat,
            "tokens": struct.unpack_from("<Q", b, 136)[0], "size": st.st_size, "time": st.st_mtime}


def verify(path):
    """None when every chunk matches the digest stored beside it, else what is wrong."""
    with open(path, "rb", buffering=0) as f:
        b = f.read(HEAD)
        head_bytes = struct.unpack_from("<I", b, 12)[0]
        nseg = struct.unpack_from("<I", b, 124)[0]
        total = struct.unpack_from("<Q", b, 144)[0]
        f.seek(0)
        b = f.read(head_bytes)
        if hashlib.sha256(b[:16] + bytes(32) + b[48:]).digest() != b[16:48]:
            return "header differs"
        if os.fstat(f.fileno()).st_size < total:
            return "file is short"
        digests = b[HEAD + SEG * nseg:]
        for i in range(nseg):
            nbytes, off, chunk, stride, first, n = struct.unpack_from("<QQIIII", b, HEAD + SEG * i + 48)
            for c in range(n):
                data = min(chunk, nbytes - c * chunk)
                span = (data + 4095) // 4096 * 4096
                f.seek(off + c * stride)
                buf = bytearray()
                while len(buf) < span:
                    x = f.read(span - len(buf))
                    if not x:
                        break
                    buf += x
                want = digests[32 * (first + c):][:32]
                if want not in (hashlib.sha256(buf[:data]).digest(), hashlib.sha256(buf).digest()):
                    return f"segment {i} chunk {c} differs"
    return None


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("dir")
    ap.add_argument("--since", type=float)
    ap.add_argument("--verify", type=int, nargs="?", const=0)
    a = ap.parse_args()
    saves = []
    for d, _, files in os.walk(a.dir, onerror=lambda e: ap.error(str(e))):
        for f in files:
            if f.endswith(".tfs"):
                try:
                    saves.append(read_head(os.path.join(d, f)))
                except FileNotFoundError:
                    pass  # the engine evicted it while we were looking
                except ValueError as e:
                    print(f"skipped {f}: {e}")
    if not saves:
        ap.error(f"no .tfs saves under {a.dir}")
    saves.sort(key=lambda s: s["time"])
    by_key = {s["key"]: s for s in saves}
    for s in saves:
        root, depth = s, 0
        while root and root["base"]:
            root, depth = by_key.get(root["base"]), depth + 1
        s["depth"], s["of"] = depth, root["chat"] if root else "(its full copy is missing)"
    print(f"{len(saves)} saves, {sum(s['size'] for s in saves) / 2**30:.1f} GiB")
    chats = {}
    for s in saves:
        chats.setdefault(s["of"], []).append(s)
    ranked = sorted(chats.items(), key=lambda c: -sum(s["size"] for s in c[1]))
    for name, ss in ranked[:8]:
        print(f"  chat {name}: {len(ss)} saves, {sum(s['size'] for s in ss) / 2**30:.1f} GiB, up to {max(s['tokens'] for s in ss):,} tokens, "
              f"{sum(bool(s['base']) for s in ss)} deltas, longest chain {max(s['depth'] for s in ss)}")
    if len(ranked) > 8:
        rest = [s for _, ss in ranked[8:] for s in ss]
        print(f"  and {len(ranked) - 8} smaller chats: {len(rest)} saves, {sum(s['size'] for s in rest) / 2**30:.1f} GiB, {sum(bool(s['base']) for s in rest)} deltas")
    if a.since is not None:
        for s in saves:
            if s["time"] >= a.since:
                print(f"  {time.strftime('%H:%M:%S', time.localtime(s['time']))} chat {s['of']} {s['tokens']:>9,} tokens "
                      f"{'delta ' + str(s['depth']) if s['base'] else 'full   '} {s['size'] / 1e6:8.1f} MB")
    if a.verify is not None:
        pick = saves[-a.verify:] if a.verify else saves
        with cf.ThreadPoolExecutor(8) as pool:
            bad = [(os.path.basename(s["path"]), r) for s, r in zip(pick, pool.map(verify, [s["path"] for s in pick])) if r]
        print(f"{len(pick) - len(bad)} of {len(pick)} saves match their checksums" + "".join(f"\n  {n}: {r}" for n, r in bad))
        raise SystemExit(bool(bad))


if __name__ == "__main__":
    main()
