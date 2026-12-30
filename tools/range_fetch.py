#!/usr/bin/env python3
"""range_fetch.py — fetch specific members from remote Apple IPSWs via HTTP ranges.

Read-only: pulls ZIP central directory, then only the byte ranges of the
requested members. No full archives downloaded, nothing written to the
Passport drive or anywhere outside /tmp/opencode.
"""
import argparse
import http.client
import json
import pathlib
import struct
import sys
import urllib.parse
import zlib

CDN = "updates.cdn-apple.com"
OUT = pathlib.Path("/tmp/opencode/sptm-corpus")


def open_conn():
    return http.client.HTTPSConnection(CDN, timeout=120)


def head(url):
    path = urllib.parse.urlparse(url).path
    conn = open_conn()
    conn.request("HEAD", path)
    resp = conn.getresponse()
    resp.read()
    conn.close()
    if resp.status != 200:
        raise RuntimeError(f"HEAD {url}: {resp.status}")
    return int(resp.headers["Content-Length"]), resp.headers.get("x-amz-meta-digest-sha256")


def get_range(url, start, end):
    """end inclusive."""
    path = urllib.parse.urlparse(url).path
    for attempt in range(4):
        try:
            conn = open_conn()
            conn.request("GET", path, headers={"Range": f"bytes={start}-{end}"})
            resp = conn.getresponse()
            data = resp.read()
            conn.close()
            if resp.status not in (200, 206):
                raise RuntimeError(f"range {url}: {resp.status}")
            return data
        except Exception as e:
            if attempt == 3:
                raise
            print(f"  retry {attempt}: {e}", file=sys.stderr)


def zip64_eocd_locator(data):
    """Return (eocd_offset, total_entries, cd_size, cd_offset) from tail scan."""
    idx = data.rfind(b"PK\x06\x07")  # zip64 eocd locator
    if idx < 0:
        raise RuntimeError("no zip64 locator")
    (cd64_offset,) = struct.unpack_from("<Q", data, idx + 8)
    e = data.find(b"PK\x06\x06")   # zip64 eocd
    if e < 0:
        raise RuntimeError("no zip64 eocd")
    total_entries, = struct.unpack_from("<Q", data, e + 32)
    cd_size, = struct.unpack_from("<Q", data, e + 40)
    return idx, total_entries, cd_size, cd64_offset


def read_central_dir(url, total, filesize):
    # EOCD record is in the last 64KB (locator + zip64 EOCD). Fetch generous tail.
    tail = get_range(url, filesize - 65536, filesize - 1)
    _, total_entries, cd_size, cd_offset = zip64_eocd_locator(tail)
    print(f"  zip64: {total_entries} entries, cd {cd_size}B @ {cd_offset}")
    if total_entries != total:
        print(f"  NOTE: header count {total} != zip64 {total_entries}")
    cd = get_range(url, cd_offset, cd_offset + cd_size - 1)
    # locate first CD entry signature inside the fetched block
    base = cd.find(b"PK\x01\x02")
    if base < 0:
        raise RuntimeError("no CD entry sig in fetched block")
    if base:
        print(f"  NOTE: CD data starts {base} bytes into fetched block")
    cd = cd[base:]
    entries = {}
    pos = 0
    while pos < len(cd):
        if cd[pos:pos+4] != b"PK\x01\x02":
            raise RuntimeError(f"bad CD sig at {pos}")
        (sig, ver_made, ver_need, flags, method, mtime, mdate, crc,
         comp_size, uncomp_size) = struct.unpack_from("<IHHHHHHIII", cd, pos)
        name_len, extra_len, comment_len = struct.unpack_from("<HHH", cd, pos + 28)
        name = cd[pos+46:pos+46+name_len].decode("utf-8", "replace")
        extra = cd[pos+46+name_len:pos+46+name_len+extra_len]
        # zip64 extra field
        if comp_size == 0xFFFFFFFF or uncomp_size == 0xFFFFFFFF:
            e = 0
            while e + 4 <= len(extra):
                xid, xsz = struct.unpack_from("<HH", extra, e)
                if xid == 0x0001:
                    vals = struct.unpack_from("<QQ", extra, e + 4)
                    if uncomp_size == 0xFFFFFFFF:
                        uncomp_size = vals[0]
                        comp_size = vals[1]
                    else:
                        comp_size = vals[0]
                    break
                e += 4 + xsz
        # local header offset from fixed part
        (lho,) = struct.unpack_from("<I", cd, pos + 42)
        if lho == 0xFFFFFFFF:
            # in zip64 extra
            e = 0
            while e + 4 <= len(extra):
                xid, xsz = struct.unpack_from("<HH", extra, e)
                if xid == 0x0001:
                    fields = []
                    off = e + 4
                    if uncomp_size == 0xFFFFFFFF: pass  # already parsed above
                    (lho,) = struct.unpack_from("<Q", extra, off)
                    break
                e += 4 + xsz
        entries[name] = {"method": method, "comp_size": comp_size,
                         "uncomp_size": uncomp_size, "lho": lho,
                         "crc32": crc}
        pos += 46 + name_len + extra_len + comment_len
    return entries


def fetch_member(url, name, meta, dest):
    # local file header: 30 bytes + name + extra; fetch a block to find data start
    lh = get_range(url, meta["lho"], meta["lho"] + 512)
    (flags, method) = struct.unpack_from("<HH", lh, 6)
    name_len, extra_len = struct.unpack_from("<HH", lh, 26)
    data_start = meta["lho"] + 30 + name_len + extra_len
    end = data_start + meta["comp_size"] - 1
    comp = get_range(url, data_start, end)
    if meta["method"] == 0:
        raw = comp
    elif meta["method"] == 8:
        raw = zlib.decompress(comp, -15)
    else:
        raise RuntimeError(f"method {meta['method']} for {name}")
    if len(raw) != meta["uncomp_size"]:
        raise RuntimeError(f"size mismatch {name}: {len(raw)} != {meta['uncomp_size']}")
    if zlib.crc32(raw) & 0xFFFFFFFF != meta["crc32"]:
        raise RuntimeError(f"CRC mismatch {name}")
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_bytes(raw)
    print(f"  {name} -> {dest} ({len(raw):,} B) CRC ok")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("builds", help="JSON file: {label: {url, sha256}}")
    ap.add_argument("members", nargs="+")
    args = ap.parse_args()
    manifest = json.load(open(args.builds))
    for label, rec in manifest.items():
        url = rec["url"]
        expect = rec.get("sha256")
        size, sha = head(url)
        print(f"{label}: {size:,} B, cdn sha256={ (sha or '')[:16] }...")
        if expect and sha and sha.lower() != expect.lower():
            raise RuntimeError(f"sha mismatch for {label}: cdn {sha} != expected {expect}")
        entries = read_central_dir(url, size, size)
        for pat in args.members:
            hits = [(n, m) for n, m in entries.items() if pat.lower() in n.lower()]
            if not hits:
                print(f"  NO MATCH: {pat}")
                continue
            for n, m in hits:
                dest = OUT / label / n.replace("/", "_")
                if dest.exists():
                    print(f"  cached: {dest}")
                    continue
                fetch_member(url, n, m, dest)
    print("done")


if __name__ == "__main__":
    main()
