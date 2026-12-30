# Corrected comparison sources: iPhone Air, iPhone18,4

Verified 2026-12-30. Scope: public-source/report verification only. No complete IPSW, SPTM image, or kernelcache was downloaded; no utility was created or executed from the research repository. Small read-only HTTP ranges retrieved ZIP directory and BuildManifest metadata before the report-only clarification. No actual binary patch comparison is claimed.

## Outcome

**Exact Apple-hosted URLs for both 27.2 beta 1 (`24B5084k`) and beta 3 (`24B5099f`) are publicly published and accessible.** Both returned HTTP 200 to HEAD requests, with byte sizes and SHA-256 metadata from Apple's HTTPS CDN. Small ZIP metadata reads independently confirmed their BuildManifest build numbers and support for `iPhone18,4`. The exact beta pair is therefore obtainable in principle, but was not obtained as binaries here.

The requested report boundary remains **27.0.1 (`24A446`) versus the reported 27.2 beta 3 (`24B5099f`) fix boundary**. Source availability is not proof of the reported fix or a completed patch diff.

## Exact URLs and Apple response metadata

These UUID-bearing URLs were copied from public catalogs, not guessed. All three HEAD requests returned HTTP 200 without changing the URL; responses included `Accept-Ranges: bytes` and `Content-Type: binary/octet-stream`.

### iOS 27.0.1 — 24A446

<https://updates.cdn-apple.com/2026FallFCS/91255a6b-fab1-4e33-a38a-6de41a2bb61c/iPhone18,4_27.0.1_24A446_Restore.ipsw>

- Apple `Content-Length`: **12,508,232,245 bytes**.
- Apple `Last-Modified`: `Sat, 26 Sep 2026 23:41:56 GMT`.
- Apple `x-amz-meta-digest-sha256`: `31bb0febff538c8f5c7695216bc2e4f3f55c66c489b8835d035428000fe55693`.
- Discovery source: <https://api.ipsw.me/v4/device/iPhone18,4?type=ipsw>. Its entry identifies version `27.0.1`, build `24A446`, matching size/URL/SHA-256, release time `2026-09-28T18:54:24Z`, and `signed: false`.
- The same API response did not contain either requested beta build. That catalog omission does **not** establish beta unavailability.

### iOS 27.2 beta 1 — 24B5084k

<https://updates.cdn-apple.com/2026FallSeed/591ff3e4-9b74-448e-b6a7-1a2ddc83fd07/iPhone18,4_27.2_24B5084k_Restore.ipsw>

- Apple `Content-Length`: **12,678,012,834 bytes**.
- Apple `Last-Modified`: `Mon, 14 Sep 2026 11:33:57 GMT`.
- Apple `x-amz-meta-digest-sha256`: `8011429201dd5e31eff879d6a748bd35004d65cf8b9fbd9a8413617fb0d8bb24`.
- Public discovery source: <https://ipsw.dev/download/iPhone18,4/24B5084k>. Its HTML publishes this exact URL in the download link and copy-link field, and supplies the matching SHA-256. The catalog labels it `27.2 beta`, released September 16, 2026, unsigned.

### iOS 27.2 beta 3 — 24B5099f

<https://updates.cdn-apple.com/2026FallSeed/749c9b50-0689-481a-8c1f-87fbe3e432ad/iPhone18,4_27.2_24B5099f_Restore.ipsw>

- Apple `Content-Length`: **12,686,423,611 bytes**.
- Apple `Last-Modified`: `Sat, 03 Oct 2026 15:51:43 GMT`.
- Apple `x-amz-meta-digest-sha256`: `e578a8669d096ef56a78eb3fe8a4e6a26592db41620c6e419e525c6998d72991`.
- Matching exact public links:
  - <https://ipsw.dev/download/iPhone18,4/24B5099f>
  - <https://ipsw.io/download/iPhone18,4/24B5099f>
  - <https://ipswbeta.dev/ios/27.x/27.2-beta-3>
- Catalogs label it beta 3, released October 5, 2026, unsigned. IPSW.dev and IPSW.io supply the same SHA-256 as the Apple HEAD response.
- Their displayed sizes (`12.69 GB` versus `11.82 GB`) are consistent with decimal versus binary units for the exact Apple byte count, despite both being labeled GB.

Catalog signing status was not independently checked with TSS. Download availability and restore signing are different questions; this work neither restores nor recommends installing anything.

## Apple-derived BuildManifest and ZIP metadata

Read-only, bounded HTTP ranges on the exact beta URLs returned HTTP 206. ZIP64 directory metadata located `BuildManifest.plist`; only that compressed metadata member was retrieved and decompressed in memory. Its uncompressed length and ZIP CRC were checked. No metadata was saved as a separate artifact.

| Field | Beta 1 | Beta 3 |
|---|---|---|
| `ProductBuildVersion` | `24B5084k` | `24B5099f` |
| `ProductVersion` | `27.2` | `27.2` |
| `SupportedProductTypes` | `[iPhone18,4]` | `[iPhone18,4]` |
| `Info.DeviceClass` | `d23ap` | `d23ap` |
| `ApBoardID` | `0x0A` | `0x0A` |
| `ApChipID` | `0x8150` | `0x8150` |
| Uncompressed BuildManifest size | 874,914 bytes | 874,884 bytes |
| BuildManifest SHA-256, computed locally | `0c8f62bb945f25665a33a2000cc855b0a210422a20188bd97a61eb21b76a215d` | `9480d15da142eec3a7ee4896d51b4fd9baad3c8006d03e5cbff98a528e140ca7` |

Each manifest contained three build identities: `Developer Erase Install (IPSW)`, `Developer Upgrade Install (IPSW)`, and `Recovery Customer Install`.

The ZIP directory lists `Firmware/sptm.t8150.release.im4p` in both:

| ZIP member metadata | Beta 1 | Beta 3 |
|---|---:|---:|
| Compressed size | 213,202 bytes | 215,036 bytes |
| Uncompressed IM4P size | 213,846 bytes | 215,638 bytes |

These are ZIP directory sizes, **not** decoded Mach-O sizes or evidence of a particular code change. No `Manifest` key containing `sptm` was present in the examined identities, so no SPTM component digest was established from these manifests. The member itself was not fetched.

## Research repository: provenance and limits

Sources:

- Repository: <https://github.com/SlGJNF/iOS27.0.1-SPTM-Research>
- README: <https://raw.githubusercontent.com/SlGJNF/iOS27.0.1-SPTM-Research/main/README.md>
- Pinned observed tree: <https://github.com/SlGJNF/iOS27.0.1-SPTM-Research/tree/84a5c7dd8151a253cc51ec4e99235db689aa3b95>
- Recursive tree API: <https://api.github.com/repos/SlGJNF/iOS27.0.1-SPTM-Research/git/trees/main?recursive=1>
- Releases API: <https://api.github.com/repos/SlGJNF/iOS27.0.1-SPTM-Research/releases>

At inspection, the complete recursive tree contained a README and Python analysis scripts, **no IPSWs, BuildManifests, SPTM binaries, or kernelcaches**. The releases API returned an empty list. The README refers to local corpus paths that are not distributed by this repository.

The README reports:

- `24A446` and `24B5084k`: `SPTM-820.40.18` and byte-identical decoded SPTM images.
- `24B5099f`: `SPTM-820.40.23` and the reported synchronization changes.
- Decoded image sizes: 1,261,600 bytes for 27.0.1/beta 1 and 1,327,136 bytes for beta 3.

Those are **research-author claims**, not observations reproduced here. In particular, the README's equality assertion concerns decoded SPTM content; it also says the IM4P envelopes differ. Do not turn that assertion into a verified hash equality.

Distinguish three provenance levels:

1. **Research report/scripts:** useful for identifying a claimed boundary and candidate member; not independent firmware evidence.
2. **Source-provided binaries, if acquired elsewhere:** require an explicit origin and independently verified component hashes. None were supplied by the inspected public repository.
3. **Apple-derived firmware:** the exact HTTPS Apple URLs above, with independently observed CDN metadata and beta BuildManifest identities, provide a stronger acquisition source. The whole-IPSW SHA-256 values here are Apple response metadata, corroborated by catalogs, **not hashes computed over downloaded IPSWs**. Full archive/component integrity and Apple cryptographic signatures were not verified.

## Safe report conclusions

- **Supported:** both exact beta builds have public, responding Apple URLs and Apple-derived metadata matching iPhone18,4/T8150. The previously suggested absence from ipsw.me is a catalog limitation, not a blocker.
- **Supported only as attribution:** the repository reports a beta 1 → beta 3 SPTM change and reports equality between 27.0.1 and beta 1 decoded SPTM images.
- **Not established:** the actual binary delta, precise introduction build, security impact, root cause, exploitability, or linkage to a particular Apple advisory/CVE.
- **Boundary caution:** even if the equality assertion is later verified, it places a reported change after beta 1 and by beta 3; it does not show whether beta 2 first contained it. A 27.0.1 → beta 3 report cannot attribute every intervening change to one security fix.
- **Current delivery:** report only. No IPSW/SPTM acquisition or patch-diff implementation is needed or claimed.
