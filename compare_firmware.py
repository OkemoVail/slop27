"""Download stock firmware and inventory changes; does not test exploitation."""
import concurrent.futures
import datetime
import hashlib
import json
import pathlib
import plistlib
import urllib.parse
import urllib.request
import zipfile

ROOT = pathlib.Path(__file__).resolve().parent
OUT = ROOT / "firmware"
VERSIONS = ("27.2.1", "27.3")


def fetch(url):
    with urllib.request.urlopen(url, timeout=120) as response:
        return response.read()


def acquire(record):
    url = record["url"]
    if urllib.parse.urlparse(url).hostname != "updates.cdn-apple.com":
        raise ValueError("Unexpected firmware host")
    dest = OUT / pathlib.PurePosixPath(urllib.parse.urlparse(url).path).name
    if dest.exists():
        raise FileExistsError(dest)
    partial = dest.with_suffix(".ipsw.partial")
    digest = hashlib.sha256()
    total = 0
    print(f"Downloading {record['version']} -> {partial}", flush=True)
    with urllib.request.urlopen(url, timeout=120) as response, partial.open("xb") as output:
        while block := response.read(8 * 1024 * 1024):
            output.write(block)
            digest.update(block)
            total += len(block)
    if total != record["filesize"] or digest.hexdigest() != record["sha256sum"]:
        raise ValueError(f"Integrity check failed: {partial}")
    partial.rename(dest)
    print(f"Verified {dest.name}: {total} bytes", flush=True)
    selected = {}
    with zipfile.ZipFile(dest) as archive:
        manifest_bytes = archive.read("BuildManifest.plist")
        manifest = plistlib.loads(manifest_bytes)
        (OUT / f"{record['version']}-BuildManifest.plist").write_bytes(manifest_bytes)
        for entry in archive.infolist():
            name = entry.filename
            lower = name.lower()
            if entry.is_dir() or not any(term in lower for term in ("sptm", "txm", "kernelcache")):
                continue
            h = hashlib.sha256()
            with archive.open(entry) as source:
                while block := source.read(8 * 1024 * 1024):
                    h.update(block)
            selected[name] = {"size": entry.file_size, "sha256": h.hexdigest()}
        inventory = [{"path": e.filename, "size": e.file_size, "crc32": f"{e.CRC:08x}"}
                     for e in archive.infolist() if not e.is_dir()]
    result = {"metadata": record, "verified_sha256": digest.hexdigest(),
              "manifest_version": manifest.get("ProductVersion"),
              "manifest_build": manifest.get("ProductBuildVersion"),
              "supported_products": manifest.get("SupportedProductTypes"),
              "components": selected, "inventory": inventory}
    (OUT / f"{record['version']}-inventory.json").write_text(json.dumps(result, indent=2) + "\n")
    return result


def main():
    OUT.mkdir(exist_ok=True)
    catalog_url = "https://api.ipsw.me/v4/device/iPhone18,4?type=ipsw"
    catalog = json.loads(fetch(catalog_url))
    (OUT / "catalog.json").write_text(json.dumps(catalog, indent=2) + "\n")
    records = []
    for version in VERSIONS:
        matches = [f for f in catalog["firmwares"] if f["version"] == version]
        if len(matches) != 1:
            raise ValueError(f"Expected exactly one build for {version}")
        records.append(matches[0])
    # Preserve the original first-party advisory documents alongside the binaries.
    for version, article in (("27.2.1", "149715"), ("27.3", "150141")):
        (OUT / f"{version}-security.html").write_bytes(fetch(f"https://support.apple.com/en-us/{article}"))
    with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
        old, new = list(pool.map(acquire, records))
    for item in (old, new):
        if item["manifest_version"] != item["metadata"]["version"] or item["manifest_build"] != item["metadata"]["buildid"]:
            raise ValueError("Manifest does not match catalog")
        if "iPhone18,4" not in item["supported_products"]:
            raise ValueError("Manifest does not support target")
    rows = []
    for name in sorted(old["components"].keys() | new["components"].keys()):
        a, b = old["components"].get(name), new["components"].get(name)
        status = "added" if a is None else "removed" if b is None else "unchanged" if a == b else "changed"
        rows.append(f"| `{name}` | {a['size'] if a else '—'} | {b['size'] if b else '—'} | {status} |")
    a = {e["path"]: e for e in old["inventory"]}
    b = {e["path"]: e for e in new["inventory"]}
    diff = {"added": sorted(b.keys() - a.keys()), "removed": sorted(a.keys() - b.keys()),
            "size_or_crc_changed": sorted(k for k in a.keys() & b.keys() if a[k] != b[k])}
    (OUT / "archive-diff.json").write_text(json.dumps(diff, indent=2) + "\n")
    report = f"""# iPhone Air firmware comparison: iOS 27.2.1 → 27.3

## Conclusion

No SPTM bypass has been established by this comparison. The analysis verifies firmware identity and compares archive inventories and hashes of filename-matched SPTM, TXM, and kernelcache components. It is not a semantic disassembly, exploitability assessment, or runtime test.

## Acquisition and identity

- Target: iPhone Air, `iPhone18,4` (catalog identity, cross-checked against both BuildManifest files).
- Catalog: {catalog_url} (third-party metadata; signing flags are not an independent Apple TSS check).
- Acquisition completed: {datetime.datetime.now(datetime.timezone.utc).isoformat()} (host clock).
- 27.2.1: `{old['manifest_build']}`, {old['metadata']['filesize']} bytes; SHA-256 `{old['verified_sha256']}`.
- 27.3: `{new['manifest_build']}`, {new['metadata']['filesize']} bytes; SHA-256 `{new['verified_sha256']}`.
- Both whole-file sizes and SHA-256 hashes match the catalog. Matching a third-party hash is a consistency check, not independent verification of Apple's signing chain.
- Source 27.2.1: {old['metadata']['url']}
- Source 27.3: {new['metadata']['url']}
- Stock archives and extracted manifests are in `firmware/`. No device was flashed or accessed; no external backup drive was accessed.

## Archive comparison

{len(diff['added'])} paths added; {len(diff['removed'])} removed; {len(diff['size_or_crc_changed'])} common paths differ by uncompressed size or CRC-32. CRC-32 is an inventory aid, not a cryptographic integrity check. Details: `firmware/archive-diff.json`.

## Filename-matched component comparison

| Archive path | 27.2.1 bytes | 27.3 bytes | Result |
|---|---:|---:|---|
{chr(10).join(rows) or '| No matching components found | — | — | inconclusive |'}

Component SHA-256 values are recorded in the per-version inventory JSON files. Paths are matched literally; renames appear as additions/removals. This filename filter is not a complete inventory of all security-relevant code. Differences can reflect compression, signatures, build metadata, or implementation changes; they do not prove a vulnerability or fix.

## Published security evidence

Apple's [27.2.1 advisory](https://support.apple.com/en-us/149715) dates that release November 9, 2026 and lists fixes across AirPlay, App Intents, Bluetooth, brotli, CoreUtils, Messages, and rapportd.

Apple's [27.3 advisory](https://support.apple.com/en-us/150141) dates that release December 14, 2026. Its Secure Exclaves entries CVE-2026-145402 (memory corruption) and CVE-2026-145396 (integer overflow) describe an attacker who already achieved kernel code execution potentially bypassing kernel-memory protections. Apple does not explicitly attribute these entries to SPTM or TXM. The advisory does not establish the vulnerable function, affected earlier build, or exploitability on this target.

Neither exact-version advisory explicitly names SPTM or TXM in the retrieved text. Lack of an explicit mention is not proof of absence of vulnerabilities. Advisory lists are fixes announced for a release, not complete vulnerability inventories, and their set difference is not a binary patch diff.

Apple's [operating-system integrity documentation](https://support.apple.com/guide/security/operating-system-integrity-sec8b776536b/web) describes SPTM (Secure Page Table Monitor) and TXM (Trusted Execution Monitor) as protecting page tables even against kernel-write capabilities. A kernel-memory corruption finding or TXM compromise does not itself demonstrate an SPTM bypass.

## Limits and next evidence required

A defensible vulnerability finding would require exact component identity, semantic analysis of the changed validation or memory-management behavior, reachability and privilege prerequisites, and controlled validation on an authorized research device. None of those claims has been established here. No bypass code, exploitation chain, or runtime validation was produced.
"""
    (ROOT / "ios-firmware-comparison-report.md").write_text(report)
    print("Report written: ios-firmware-comparison-report.md", flush=True)


if __name__ == "__main__":
    main()
