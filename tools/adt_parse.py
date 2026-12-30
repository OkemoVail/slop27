#!/usr/bin/env python3
"""Minimal Apple ADT parser (node = u32 nprops, u32 nchildren; prop = 32-byte
name, u32 size (top bit = placeholder), value padded to 4). Little-endian.
Usage: adt_parse.py <file> [name-filter]"""
import sys, struct

def parse(data):
    def node(off, depth, path):
        nprops, nchildren = struct.unpack_from("<II", data, off)
        off += 8
        props = {}
        for _ in range(nprops):
            name = data[off:off+32].split(b"\0",1)[0].decode("ascii","replace")
            (size,) = struct.unpack_from("<I", data, off+32)
            ph = bool(size & 0x80000000)
            size &= 0x7fffffff
            off += 36
            props[name] = (data[off:off+size], ph)
            off += (size+3) & ~3
        name = props.get("name", (b"?", False))[0].split(b"\0",1)[0].decode("ascii","replace").rstrip()
        here = path + (name,)
        children = []
        for _ in range(nchildren):
            child, off = node(off, depth+1, here)
            children.append(child)
        return (here, props, children), off
    if len(data) < 8:
        raise ValueError("truncated")
    root, off = node(0, 0, ())
    return root

def walk(n):
    path, props, children = n
    yield path, props
    for c in children:
        yield from walk(c)

def fmt(v):
    b, ph = v
    if ph: return f"<placeholder {len(b)}B>"
    if len(b) == 0: return "(empty)"
    if len(b) == 4:
        return f"{struct.unpack('<I', b)[0]:#x} (u32)"
    if len(b) == 8:
        return f"{struct.unpack('<Q', b)[0]:#x} (u64)"
    if all(32 <= c < 127 or c == 0 for c in b):
        return repr(b)
    return f"{len(b)}B: {b[:32].hex()}{'…' if len(b)>32 else ''}"

if __name__ == "__main__":
    data = open(sys.argv[1], "rb").read()
    root = parse(data)
    filt = sys.argv[2].encode() if len(sys.argv) > 2 else None
    for path, props in walk(root):
        for k, v in props.items():
            if filt and filt not in k.encode(): continue
            print(f"/{'/'.join(path)}: {k} = {fmt(v)}")
