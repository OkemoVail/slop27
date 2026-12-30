# p437 — Two-ctx compressed-trigger experiment (design + build log)

**Date:** 2026-12-30 (post-static-wave work order, meeting §10.6 rank #1)
**Status:** instrument built, self-spawn pre-flight (`selfspawn` op) is gate 0 —
runs pre-chain on the next device session, before any chain boot is spent on
`ctxrace` itself.

## What this experiment decides

The ep11→ep10 ctx-pool cycle is the top-ranked surviving candidate (meeting
§3, three-seat convergence; §10.6 rank #1). Every statically-decidable
pre-flight is green (F34: no Fender flush in RTK teardown, no ctxid quarantine,
lowest-free-ID re-hand geometry; F36: the ep10 seam's exploitation half).
The two remaining unknowns are silicon/runtime-owned and are exactly what this
experiment measures:

1. **Does a compressed (<500ms) ep11→ep10 cycle leave a window the GMMU can
   consume?** (silicon re-walk behavior)
2. **What is the true realloc interval** at this geometry? (the p431 negative
   ran with a 9-second claim latency — it says nothing about the window)

Kill criteria (meeting §6 rank 1): zero hits with **both TTBAT brackets live**
is a true negative and retires the family. A hit is the trans-SPTM write-side
receipt.

## Architecture

Receipt-driven constraints that shaped the build:

- fork() is EPERM on iOS (dp30 receipt); staged binaries are EPERM (AMFI
  exec-gate, every pex-* row). The app's **own signed bundle binary** is the
  one untested spawn shape → `selfspawn` pre-flight op (gate 0, pre-chain,
  userspace-only, ~30s, decides buildability before any chain boot).
- Runtime `newLibraryWithSource` is the documented on-device hang (5 frozen
  runs) → **children use blit `fillBuffer` only**, no shaders anywhere.
  Marker words: prefill `0xA5A50000|page`, GPU fill `0xA5` → `0xA5A5A5A5`.
- The KRW window is mid-chain only (JB step 7.5) → **A = the Terminus process
  itself**, running `ctxrace` mid-chain. Children never touch KRW; their
  receipts go to per-role Documents files (`ctxrace-<role>-receipt.txt`).
- ep10 fires at first Metal use; ep11 at task death (F21/F22 receipts) →
  **B (victim)**: self-spawned, arms 64MB of CPU-prefilled shared buffers +
  liveness receipt + continuous blit-fill queue, spins until SIGKILL.
  **C (claimer)**: self-spawned FIRST, does **no Metal** until the go-file
  (premature device-create would claim the slot early — the p431 geometry
  corrected), then `MTLCreateSystemDefaultDevice` = the ep10 claim, followed
  by 3 rounds of raw-residue + 0x33-fill watch scan (p431 stalescan
  machinery).
- **Compression**: B and C are pre-launched; the cycle is
  `kill(B) → go-file` in the same tick. C polls at 200µs; the ep11→ep10 gap
  is bounded by device-init latency, not spawn latency.

## Witness channels

| Channel | Side | Receipt |
|---|---|---|
| C residue pass (never-memset fresh buffers, all words) | claimer | `RESIDUE hits/max/min` per round |
| C watch (0x33-filled, word0/page, 250ms) | claimer | `HIT ... FOREIGN-MARKER` |
| A TTBAT bracket (10ms census polls, mid-chain KRW) | orchestrator | `CENSUS-PRE`, `CENSUS-B` (B's new-slot diff), `EP11-RECEIPT` (B's slot clears), `EP10-RECEIPT` (new slot claims), `flips`/`read_fails` |
| C liveness/controls | claimer | `CLAIM dev_ms`, `CONTROL gpu_write_live` |
| Instrument-death lines | orchestrator | `INSTRUMENT-DEATH ep11/ep10 bracket never fired` — a verdict is evidentiary only with both brackets live |

## Known possible outcomes (recorded in advance)

- **Occupied-slot panic:** if C's ep10 lands while B's slot is mid-teardown,
  ep10's occupied-slot branch is an unconditional panic (F36b, `"Valid
  context ID but the TTBAT already contains invalid entries"`). A reboot
  here is a *collision receipt*, not an experiment failure — it proves the
  compressed cycle reached the seam.
- **B's queue drains at death:** whether B's in-flight CBs keep executing
  post-SIGKILL is the p431 open question; either drain outcome is itself a
  first-order receipt.
- **C gets a different slot** (B's FW bitmap entry not yet freed at claim):
  no collision this round; the `EP10-RECEIPT claimed=` bitmap vs `bSlots`
  adjudicates.

## Deferred to v2 (noted, not blocking)

- A's KRW PA-poll of B's tracked buffer PAs (presscarve UAT-walk machinery) —
  a third channel; adds little while C's two channels + A's bracket are live.
- B's buffer-VA handoff file (only needed for the PA-poll channel).
- Parameterization of B's pool size / C's scan depth.

## Build state

- `Terminus/src/main.m`: headless `-role` dispatch before `UIApplicationMain`.
- `Terminus/sources/krw/probe_plan.m`:
  - `TerminusRunChildRole()` — `selfspawn-probe`, `ctx-victim`, `ctx-claimer`.
  - `selfspawn` op (userspace-only allowlisted) — gate 0.
  - `ctxrace` op (KRW-required) — the orchestrator.
- Build: Debug/arm64e `BUILD SUCCEEDED` (Xcode-beta, iOS 27.0 SDK).

**Sequence on the device:** (1) plain launch with a `selfspawn` plan →
`SELFSPAWN-VIABLE` or `SELFSPAWN-DEAD`; (2) only on viable, chain boot with a
`ctxrace` plan mid-chain; (3) adjudicate per the kill criteria above.
