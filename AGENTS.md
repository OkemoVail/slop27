# AGENTS.md — working guide for this repository

## TL;DR — what this repo is (read this first)

Independent security-research verification of the **SPTM GMMU TLB-invalidation
race** (a publicly disclosed-and-patched Apple bug) on
**iPhone Air (iPhone18,4 / d23ap / T8150 / A19 Pro), iOS 27.x**.

- Everything was derived from firmware Apple distributes unencrypted
  (CDN range-fetch → LZFSE decode → capstone disassembly).
- **No exploit code. No device experiments. Nothing demonstrated on hardware.**
- Every claim in the research docs carries a status tag:
  - **[VERIFIED]** — proven from our own disassembly, survived adversarial
    fact-checking (four subagent rounds so far; latest:
    `research/round3-factcheck-report.md`)
  - **[CORPUS]** — from public research, corroborated or corrected by our decode
  - **[HYPOTHESIS]** — reasoned but never tested
  - **[OPEN]** — a hardware/runtime fact static analysis cannot settle
- Scope: defensive-security-oriented vulnerability research. Keep it that way.

## Quick-start for a new agent (10 minutes)

1. Read `DISCOVERIES.md` (1 page — the session's novel findings).
2. Read `research/sptm-master-findings-and-exploitation.md` — the consolidated
   record: findings register (F1–F14), each finding's evidence and addresses,
   the exploitation chain (Stages 0–5), the honest ledger of what's open.
3. Skim `research/sptm-binary-verification.md` §2–§6 for the binary ground
   truth (the race window, the fix, the DT gating, the counter protocol).
4. Only then go to `research/sptm-jailbreak-chain.md` for the full attack tree
   and fact-check verdicts (§10) if you need the deep detail.
5. If you're going to touch firmware or disassembly, read the Recipes section
   below and the Gotchas section after that — they will save you hours.
6. Before citing any claim, check `research/round3-factcheck-report.md` for
   refuted wordings — the docs carry `[CORRECTED 2026-12-30 ...]` annotations
   at every corrected passage; trust the annotation, not your memory of
   older revisions.

## Glossary (you will hit all of these constantly)

| Term | Meaning |
|---|---|
| **SPTM** | Apple's EL2 page-table monitor. Sole legal writer of page-table/SAPT state. Kernel writes to it are blocked by design. |
| **GMMU** | The GPU's MMU, managed by GPU firmware (RTK) — a separate engine SPTM must synchronize with. |
| **TLBI** | TLB invalidation instruction. The race sites use Apple-custom `sys c9,c1` encodings. |
| **TTBAT** | The descriptor table SPTM clears during context teardown — the raced data structure. |
| **SAPT** | Secure Address Page Table — per-access physical-address permission lookup. The wall that blocked the only public on-device test (0/64). |
| **`remove_ctx_id`** | `sptm_uat_remove_ctx_id` — the verified vulnerable function (ctx teardown). |
| **`sptm_retype`** | The second verified race site; also where SAPT is mutated (before its TLBI). |
| **Counter protocol** | Per-SID request/completed byte pairs in per-CPU config — SPTM's "is the GPU done" oracle. |
| **Dekker block** | Apple's 27.2 fix: Dekker lock + GPU-MMIO verification of TLBI completion. DT-disarmed on this device. |
| **Terminus KRW** | The public kernel read/write exploit (ANE plane-ID OOB), alive 27.0–27.2.1 only. |
| **d23ap** | iPhone Air's board id (T8150). d94ap/iPhone17,2 = A18 Pro — *different silicon*. |
| **ep6–ep11** | SPTM UAT endpoints reached by the kernel's IOUAT layer (ep11 = REMOVE_CTX_ID = our function). |

## File map

```
DISCOVERIES.md                          ← novel findings, 1 page — start here
AGENTS.md                               ← this file
research/
  sptm-master-findings-and-exploitation.md  ← THE consolidated doc (F1–F14 + chain)
  sptm-binary-verification.md           ← binary ground truth (addresses, DT, fix)
  sptm-jailbreak-chain.md               ← attack tree + 3 fact-check rounds (§10)
  krw-callers.md                       ← kernel→SPTM caller trace
  krw-gmmu-paths.md                     ← GMMU path analysis
  krw-primitives-27.0.1.md              ← Terminus KRW survey
  vulnerability-surface-hypotheses.md  ← hypothesis catalog (H1–H6…)
  sptm-b1-b3-diff.md                    ← beta fix diff analysis
  public-sptm-disclosures.md           ← public corpus index
  opa334-sptm.md                       ← opa334's statements
  apple-sptm-advisories.md             ← Apple advisories
  corrected-comparison-sources.md      ← source-correction log
  ep10-set-ctx-id-analysis.md         ← ep10 SET_CTX_ID analysis (F11 [VERIFIED])
ios-firmware-comparison-report.md      ← older report (superseded in places —
                                           see [CORRECTED 2026-12-30] annotations)
tools/
  adt_parse.py                         ← Apple ADT/DeviceTree parser
  range_fetch.py                       ← exists, but prefer the inline recipe below
  builds.json                          ← IPSW URLs per build
firmware/                              ← metadata only in git; IPSWs are local,
                                           gitignored (24 GB)
```

## Working corpus (NOT in git — large)

| Path | Contents |
|---|---|
| `/tmp/opencode/sptm-corpus/<label>/sptm.dec` | decoded SPTM image (arm64e Mach-O) |
| `/tmp/opencode/sptm-corpus/<label>/dt.dec` | decoded DeviceTree.d23ap |
| `/tmp/opencode/sptm-corpus/27.0.1-24A446/kernelcache.dec` | decoded 27.0.1 kernelcache (78.5 MB) |

Labels: `27.0.1-24A446`, `27.2b1-24B5084k`, `27.2b3-24B5099f`, `27.2.1-24B156`,
`27.3-24C69`, `27.3.1-24C101`.

Python: `/tmp/opencode/sptm-venv/bin/python` (capstone 5.0.9 + pyliblzfse).
Invoke as:

```bash
/tmp/opencode/sptm-venv/bin/python - <<'PYEOF'
from capstone import *
md = Cs(CS_ARCH_ARM64, CS_MODE_LITTLE_ENDIAN)
md.skipdata = True   # REQUIRED or disassembly derails on Apple-proprietary sys
...
PYEOF
```

## Recipes

### R1: Load a Mach-O segment table (SPTM or kernelcache)

```python
import struct
d = open("/tmp/opencode/sptm-corpus/27.0.1-24A446/sptm.dec","rb").read()
ncmds = struct.unpack_from("<I", d, 16)[0]
segs, off = {}, 0x20
for _ in range(ncmds):
    cmd, cmdsize = struct.unpack_from("<II", d, off)
    if cmd == 0x19:  # LC_SEGMENT_64
        name = d[off+8:off+24].rstrip(b"\x00").decode()
        vmaddr, vmsize, fileoff, filesize = struct.unpack_from("<QQQQ", d, off+24)
        segs[name] = (vmaddr, vmsize, fileoff, filesize)
    off += cmdsize
```

Known layouts:
- SPTM 27.0.1: `__TEXT_EXEC` VM `0xfffffff0270a4000`, fileoff `0xa0000`;
  post-fix (27.2.1, 27.3.x): VM `0xfffffff0270b4000`, fileoff `0xb0000`.
- SPTM `__TEXT` strings: file offset = VA − `0xfffffff027004000`.
- Kernelcache 27.0.1 segments: `__PRELINK_TEXT` file `0x8000` fs `0xdcc000`
  (VM `0xfffffe000700c000`); `__PRELINK_INFO` file `0x44ac000`;
  `__LINKEDIT` file `0x4a20000`. No LC_SYMTAB (stripped) — kext symbols are
  in the length-prefixed export tries inside `__LINKEDIT`.

### R2: Range-fetch a ZIP member from an Apple IPSW (the reliable method)

`tools/range_fetch.py` exists but had bugs — use this inline method:

```python
import urllib.request, struct, zlib, binascii
def fetch_range(url, a, b):
    r = urllib.request.Request(url); r.add_header("Range", f"bytes={a}-{b}")
    return urllib.request.urlopen(r, timeout=120).read()
# 1) tail 64KB → zip64 EOCD locator "PK\x06\x07" → z64 EOCD at locator+8
#    (cd_size at +40, cd_off at +48 in the "PK\x06\x06" record)
# 2) parse CD entries: struct.unpack_from("<HHHHHHIIIHHHHHII", cd, off+4)
#    (nlen/elen/clen, method, crc, csz, usz, lho) + zip64 extra id 0x0001
# 3) fetch 30B local header at lho → nlen/elen at +26 → data at lho+30+nlen+elen
# 4) zlib.decompress(comp, -15); assert crc32 == crc and len == usz
```

Build URLs: `tools/builds.json`; 27.3/27.3.1 signed URLs in
`firmware/catalog.json`.

### R3: Decode an im4p (SPTM or kernelcache)

```python
import liblzfse
d = open("kernelcache.bin","rb").read()      # or sptm im4p member
assert d[8:12] == b"IM4P"                     # magic at offset 8
dec = liblzfse.decompress(d[55:])            # bvx2 stream at 55 (kernelcache);
                                              # SPTM im4ps similar — find b'bvx2'
```

### R4: Disassemble a VA range in SPTM

```python
def dis(d, segs, va_lo, va_hi):
    eva, _, efile, _ = segs["__TEXT_EXEC"]
    o = efile + (va_lo - eva)
    for ins in md.disasm(d[o:o+(va_hi-va_lo)], va_lo):
        print(f"{ins.address:#x}: {ins.mnemonic:8s} {ins.op_str}")
```

To find a function entry from a known interior VA: walk backwards 4 bytes at
a time until the word `0xD503237F` (`pacibsp`).

### R4a: Name a kernel PPL call's SPTM endpoint (the x16 trick)

Kernel-side PPL-call wrappers embed the SPTM mailbox endpoint number in
`x16`: `mov x16, #N; movk x16, #7, lsl #32` right between the
enter (`0x…aba8018`) / exit (`0x…aba8084`) pair. To identify any kernel
PPL call site's SPTM endpoint, disassemble the wrapper and read the
constant. Known map (27.0.1): ep1 = `sptm_uat_destroy_state` (wrapper
`0x…b47d530`), ep6/ep7 = prepare_fw_unmap begin/continue (`0x…b47d670`/
`0x…b47d6b0`), ep11 = `sptm_uat_remove_ctx_id` (`0x…b47d7b0`). The real
kernel-side PPL ioctl dispatcher is `pmap_iommu_ioctl` @
`0xfffffe000adc8d88` (magic-checked wrapper objects, selectors BEE0–BEE5);
the trampoline at `0x…ada3cec` is a thin shim into it.

### R4b: Raw adrp scanning (when capstone derails)

For exhaustive reference scans do NOT use capstone over large regions
(skipdata derails); decode `adrp` words directly: bit31=1,
bits[28:24]=0b10000, immlo=bits[30:29], immhi=bits[23:5], sign-extend 21
bits, page = (pc & ~0xFFF) + (imm << 12). Compare pages with FULL 64-bit
values (a 40-bit mask silently truncates Apple's 0xfffffe…/0xfffffff0…
addresses and yields false zeros). Then decode the following word as
`add` (0x91000000 mask 0xFF000000) or `ldr` (0xF9400000) for the exact
target. Example scripts from the 2026-12-30 session:
`/tmp/opencode/sptm_raw_adrp3.py`, `/tmp/opencode/kc_raw_sel_scan.py`.

### R5: Decode the RTK GPU firmware (`rtk.im4p` / `armfw_g18p.im4p`)

**Not LZFSE.** Raw IM4P → `rkosftab` boot table → three uncompressed arm64
Mach-O personalities (GL2 firmware) at file offsets `0x79` (`a000`),
`0x11da99` (`b000`), `0x23b4b9` (`a010`). Per image: `__TEXT` va
`0xfffffc0000000000` fileoff `+0x4000` size `0x50000`; `__DATA` va
`+0x50000` fileoff `+0x54000`; full 168-symbol `LC_SYMTAB` at `+0x11c000`
(16-byte entries `<IBBHQ`, strtab `+0x11ca80`). All strings are in `__TEXT`
(file offset = VA − `0xfffffc0000000000` + `0x4000` relative to image base).
See `research/rtk-gmmu-decode.md` for the analysis this enabled (F15).

## Hard-won gotchas (do not re-learn these)

1. **`0x1050dc` / `0x10511c` (27.0.1 SPTM) are fatal panic formatters, NOT
   loggers** (callee ends in `wfe; b .-4`). Never treat `bl` sites there as
   tracepoints — this already produced one refuted evidence chain
   (fact-check E8).
2. **Per-CPU config offsets shift between builds** — always use the per-build
   value:
   | field | 27.0.1 | post-fix |
   |---|---|---|
   | counter region | `+0x82..+0x103` | `+0x92..+0x113` |
   | carveout flag | `+0x1a0` | `+0x1b0` |
   | per-CPU base ptr | `+0x1f8` | `+0x208` |
3. **27.0.1 is `SPTM-820.0.22`**, not the researcher-compared b1 image
   (`820.40.18`). "Byte-identical" public claims are false.
4. Dekker fix spin timeout = **200,000 ticks** (`0x30d40`), not 15,680.
5. `sys c9,c1` is Apple-proprietary: `sys #0,c9,c1,#2` (raw `0xd5089148`) =
   TLBI-by-ASID (both race sites); `sys #4,c9,c1,#4` (raw `0xd50c919f`) =
   retype's all-range flush. op1 semantics undocumented.
6. Capstone **cannot decode** some Apple-proprietary encodings (e.g.
   `0x00201328`/`0x00201401` in the SAPT-sync block) — with `skipdata=True`
   they print as raw words; don't mistake them for data.
7. Capstone without `skipdata=True` derails on those encodings entirely.
8. Kernelcache strings are not proof a class is live: the strongest static
   evidence is (a) export-trie symbols, then (b) demangled-signature
   metadata, then (c) prelink plist declarations. **Sandbox-profile string
   hits are the weakest evidence of all** (round-3 fact-check R2): the
   pre-string byte is a string-table id, not an allow/deny opcode —
   `AppleKeyStoreUserClient` (unopenable by apps) shares the identical
   encoding with AGXDeviceUserClient, and compiled profile bytecode
   direction is not statically determinable without disassembling the
   Sandbox kext's evaluator. Never infer "allow-listed" from a profile
   blob string hit. User-client classes are instantiated on
   `IOServiceOpen`, so absence from prelink plists is expected and proves
   nothing either way.

## Repo rules

- **Never commit firmware binaries** (`firmware/*.ipsw*` gitignored) or
  decoded images — they live in `/tmp/opencode/sptm-corpus/`.
- Prefer `/tmp/opencode` over generic temp dirs.
- Corrections to older docs are made **in-place with
  `[CORRECTED 2026-12-30 ...]` annotations** — never rewrite history.
- New claims: tag status and cite addresses from our own disassembly.
- Git identity: `okemo` / `okemovail@users.noreply.github.com` (already set).

## Safety rules

- **Passport drive**: an external USB drive ("Passport", WD My Passport 2626,
  serial WX32DC2R9XZK, ~5 TB) may be connected. It holds the user's backups.
  **Never write to it, never use it as a build/install target, never
  erase/repartition/format/repair/trim it.** Read-only access requires
  reconfirming its exact Linux model/serial/capacity/by-id first; any write
  requires separate explicit user approval.
- **Scope guard**: defensive-security research on a publicly
  disclosed-and-patched race. No exploit code in this repo.
