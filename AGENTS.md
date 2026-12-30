# AGENTS.md — working guide for this repository

## What this repo is

Independent security-research verification of the **SPTM GMMU TLB-invalidation
race** (a publicly disclosed-and-patched Apple bug) on
**iPhone Air (iPhone18,4 / d23ap / T8150 / A19 Pro), iOS 27.x**.

Everything here was derived from firmware Apple distributes unencrypted
(CDN range-fetch + LZFSE decode + capstone disassembly) — **no exploit code,
no device experiments, nothing demonstrated on hardware**. All analysis is
static. Every claim in the research docs carries an explicit status:
**[VERIFIED]** (our own disassembly, adversarially fact-checked),
**[CORPUS]** (public research, corroborated), **[HYPOTHESIS]**, or
**[OPEN]** (a hardware/runtime fact static analysis cannot settle).

## Start here

- `DISCOVERIES.md` — the novel findings of this research session, one page.
- `research/sptm-master-findings-and-exploitation.md` — the consolidated
  record: every finding (F1–F14) with instruction-level evidence, plus the
  full exploitation chain (Stages 0–5) and what gates it.
- `research/sptm-binary-verification.md` — binary ground truth (addresses,
  DT gating, fix mechanics, per-build offsets).
- `research/sptm-jailbreak-chain.md` — attack tree, reachability, and the
  three adversarial fact-check rounds (§10) with all verdicts.
- Supporting: `research/krw-*.md`, `vulnerability-surface-hypotheses.md`,
  `sptm-b1-b3-diff.md`, `public-sptm-disclosures.md`, `opa334-sptm.md`,
  `apple-sptm-advisories.md`.
- `ios-firmware-comparison-report.md` — consolidated build-comparison report
  (older; superseded on specific points by the research docs — see in-place
  `[CORRECTED 2026-12-30]` annotations).

## Working corpus (NOT in git — too large)

- `/tmp/opencode/sptm-corpus/<label>/` — decoded artifacts per build:
  `sptm.dec` (decoded SPTM arm64e Mach-O), `dt.dec` (DeviceTree),
  `kernelcache.bin`/`kernelcache.dec` (27.0.1).
  Labels: `27.0.1-24A446`, `27.2b1-24B5084k`, `27.2b3-24B5099f`,
  `27.2.1-24B156`, `27.3-24C69`, `27.3.1-24C101`.
- `/tmp/opencode/sptm-venv/bin/python` — python with capstone 5.0.9 +
  pyliblzfse. Capstone needs `md.skipdata = True`. Invoke as
  `/tmp/opencode/sptm-venv/bin/python - <<'PYEOF' ... PYEOF`.
- `firmware/` — local IPSWs (gitignored; only small metadata is committed).
  Build URLs: `tools/builds.json`, `firmware/catalog.json`.

## Tooling notes

- `tools/range_fetch.py` exists but the **reliable** ZIP method is inline:
  fetch tail 64KB → `PK\x06\x07` zip64 locator → z64 EOCD (cd_size at +40,
  cd_off at +48) → parse CD (`struct.unpack_from("<HHHHHHIIIHHHHHII", ...)`
  + zip64 extra 0x0001) → fetch 30B local header for nlen/elen → member data
  (deflate, `-15`). CRC-verify everything.
- `tools/adt_parse.py` — Apple ADT (DeviceTree) parser; DT property values in
  the docs came from it.
- im4p decode: `liblzfse.decompress()` on the `bvx2` stream past the IM4P
  header (magic at offset 8; stream at 55 for kernelcaches).
- SPTM image layout: `__TEXT_EXEC` fileoff 0xa0000 / VM 0xfffffff0270a4000
  (27.0.1); 0xb0000 / 0xfffffff0270b4000 (post-fix + 27.3.x). `__TEXT`
  strings: file offset = VA − 0xfffffff027004000.

## Hard-won gotchas (do not re-learn these)

1. **`0x1050dc` / `0x10511c` in the 27.0.1 SPTM image are fatal panic
   formatters, not loggers** (callee ends in `wfe; b .-4`). Never treat
   `bl` sites there as tracepoints/log lines — this produced one refuted
   evidence chain already (fact-check E8).
2. **Per-CPU config offsets shift between builds**: counter region
   `+0x82..+0x103` (27.0.1) → `+0x92..+0x113` (post-fix); carveout flag
   `+0x1a0` → `+0x1b0`; per-CPU base `+0x1f8` → `+0x208`. Always use the
   per-build value.
3. 27.0.1 is **`SPTM-820.0.22`**, not the researcher-compared b1 image
   (`820.40.18`) — "byte-identical" public claims are false.
4. The Dekker fix timeout is **200,000 ticks** (`0x30d40`), not 15,680.
5. The `sys c9,c1` instruction space is Apple-proprietary; `sys #0,c9,c1,#2`
   (raw 0xd5089148) = TLBI-by-ASID at both race sites; `sys #4,c9,c1,#4`
   (raw 0xd50c919f) = retype's all-range flush. op1 semantics undocumented.

## Repo rules

- **Never commit firmware binaries** (`firmware/*.ipsw*` is gitignored) or
  decoded images — they live in `/tmp/opencode/sptm-corpus/`.
- Prefer `/tmp/opencode` over generic temp dirs.
- Corrections to older corpus docs are made **in-place with
  `[CORRECTED 2026-12-30 ...]` annotations**, not by rewriting history.
- When adding claims, tag status ([VERIFIED]/[CORPUS]/[HYPOTHESIS]/[OPEN])
  and cite addresses from our own disassembly.
- An external USB drive ("Passport", WD My Passport 2626, serial
  WX32DC2R9XZK) may be connected. It holds the user's backups.
  **Never write to it, never use it as a build/install target, never
  erase/repartition/format/repair/trim it.** Read-only access requires
  reconfirming its exact Linux model/serial/capacity/by-id first; any
  write needs separate explicit user approval.
- Scope guard: this is defensive-security-oriented vulnerability research
  on a publicly disclosed-and-patched race. No exploit code in this repo.
