# p440 — ep10 torn-pair on-device interval spec (the SPTM-protocol seam)

**Date:** 2026-12-31 · **Status:** spec (pre-build) · **Tag:**
RECONSTRUCTION-FROM-PUBLIC-PATCH
**Decides:** the last open on-device unknowns of the cursed race now that
both harness-observable geometries are adjudicated negative (F50
task-death, F52 retype-site):

- **H1** — the true ep11→ep10 realloc interval under a *compressed*
  (<500 ms) claim. p431's cross-ctx negative ran with a 9-second claim
  latency (fresh-launch claimer); the compressed cycle the meeting
  demanded (§6 candidate #1, A2) has never been receipted on hardware.
- **H2** — whether the next device creation actually claims the freed
  slot on hardware: the on-device confirm of the find-first-free /
  lowest-index re-hand static receipt (§10.8).
- **H3 (armed, deferred)** — whether the compressed cycle surfaces any
  GPU-visible anomaly (claimer device-create error, command-buffer
  fault, device panic). This is the only channel through which the
  ns-scale torn-pair window is observable at all.

## 0. What this geometry is, and what it is not

Both harness geometries are closed negatives: F50 (the firmware aborts
the abandoned queue at task death) and F52 (no retype landing in the
valid pressure band). What survives is the **seam itself**, receipted at
disassembly level and never observed on hardware:

- ep10's install is two plain stores — d0 at `0x…b81dc`, d1 at
  `0x…b81e4` (27.0.1) — separated by a single `dmb osh`, no TLBI, no
  Dekker, no counter, byte-identical function-relative through 27.3.1
  (F36c, F47b). The per-CPU guard CAS serializes concurrent SPTM
  calls; **nothing orders the pair against the GMMU walking TTBAT in
  hardware.**
- A walk landing between the stores reads d0 = the *new* ctx's TTBR0
  root (valid bit set, new ctx field) with d1 = the *old* residue (valid
  bit clear — ep11's masked clear preserved root bits [1:31], p429/p430
  receipts). A half-installed context.
- **Who can consume a torn pair:** not the claimer (its GPU work does
  not exist at install time), not the dead victim (F50: queue aborted
  at death — its receipt kills the dead-ctx-writer variant, and *only*
  that variant; this spec's geometry contains no dead-ctx in-flight
  writer by construction). The plausible consumer is a **stale
  schedule entry** — GMMU context-switch traffic still targeting the
  freed slot id across the death→claim interval, i.e. system-ctx
  scheduler round-robin, not our processes. Whether the G18P
  scheduler leaves such events live across the interval is
  [HYPOTHESIS]; the ep10 doc §7 ordinary-miss re-walk question stays
  [OPEN].

**Instrument-design consequence (the honest core of this spec):** the
torn-pair window is ~2 EL2 instructions, nanosecond scale. It is not
directly catchable by any AP-side observation — a KRW poll has ~zero
draw and is forbidden mid-chain anyway (F40). **The mid-install state
is observable only through its consumption.** Round 1 therefore
measures the interval and receipts the install (H1/H2); the consumption
channels (H3) are armed but deferred — the p438 round-1 scope-restriction
pattern verbatim.

## 1. Hypotheses and pre-declared kills

| # | Question | Success receipt | Pre-declared kill |
|---|---|---|---|
| H1 | Is the ep11→ep10 interval compressible <500 ms in the resident-claim shape? | timestamped `V-HOLD` gap → `C-DEV` bracket < 500 ms | floor > ~1 s (meeting §6 candidate-#1 kill) → compressed-cycle premise dead at this geometry |
| H2 | Does the next device creation claim the freed slot (find-first-free, on hardware)? | post-run census: slot 8 carries a fresh ep10 encoding `(root & 0x3FFFFFFC000) \| (8<<48) \| 1`, valid bits set, root ≠ victim's PRE root | census shows claimer elsewhere / slot 8 unchanged → realloc premise dead on hardware; contradicts §10.8 static → recorded as a finding either way |
| H3 (deferred) | Does a compressed cycle surface any GPU-visible anomaly? | claimer create/encode/commit error lines; device panic-log census | N clean cycles with all channels live → no anomaly at this sample count — a **weak** negative, recorded as such |

Pre-declared H3-family kills inherited from the meeting (they would
close the anomaly family, not the interval measurement): GMMU re-walks
TTBAT on ordinary misses (no stale window survives install); firmware
queue-abort at death already receipted (F50) for the writer variant.

## 2. The shape (resident-claim relay, no death-writer)

All roles are ordinary apps; none is the chain process. The Mac-side
driver orchestrates via role files (p438 pattern). **No KRW anywhere in
the timed path** (F38/F40 absolute).

- **V (victim):** pre-launched, creates its Metal device (occupies the
  app slot — p429: SET at device create, slot 8, ~40 ms bracket),
  receipts one GPU write (`V-ARM`), heartbeats (`V-HOLD`), then takes an
  external SIGKILL from the Mac. Its death drives ep11 — receipted at
  this exact geometry by p430 (masked clear, root residue).
- **C (claimer):** pre-launched, holds **no** Metal device (no ctx).
  Polls its role file; on the kill receipt it creates the device
  immediately — ep10 fires at create (p429 bracket).
- **Interval** = kill-send ts → `C-DEV` ts. The ep11 side is
  kernel-driven at death (the AGX close path runs ep11 before BEE2
  destroy — p430 + ep10 §6a trace), so the measured interval is
  dominated by death-detection + IPC + device-create, all controllable.
  This is what p431's fresh-launch shape could not do (9 s).
- **Relay (for H3 sample count, round 2):** C becomes the next V; a
  pre-launched next claimer takes over. N compressed cycles per run, N
  resident processes. Per-cycle witnesses are userspace receipts only;
  the KRW census brackets the whole relay (PRE once, POST once), never
  mid-run.

## 3. Witness channels and emit lines

**Userspace, in-band (per cycle):**

```
V-ARM dev=live write1=live          # victim ctx armed + GPU write liveness
V-HOLD ts=<...> done=<...>           # heartbeat; last one = death-bracket start
C-SIGNAL ts=<...>                    # Mac: kill receipted, claim signal sent
C-DEV ts=<...> err=<e>               # device-create completed; interval end
C-WRITE1 live=<0/1>                  # claimer ctx functional — without it:
                                     #   INSTRUMENT-DEATH, no verdict
C-CYCLE <i> done                     # relay step receipt
```

**KRW, out-of-band (session-split, per the silocate/silocensus pattern;
fresh launches, never mid-relay):**

```
K-CART-PRE / K-CART-POST             # ttbatmap census (p428 op): all 64
                                     #   slots, raw d0/d1 qwords, per-slot
                                     #   read attempted/ok/fail counts
K-REG                                # perCPU +0x138 ctx-registration table
                                     #   (27.0.1 offset — re-derive per
                                     #   build, gotcha #2): claimer
                                     #   registered, victim absent
K-PANIC                              # crash-log census: presence/absence
```

**W4 — sysctl telemetry race detector (read-only, no KRW, no transport):**

Three `kern.sptm.event_counters` counters baked into stock iOS 27.0.1,
polled before and after the relay with a single `sysctlbyname` call set:

```
K-TEL-PRE  MARKED=<n> PROCESSED=<n> UNMARKED=<n>
K-TEL-POST MARKED=<n> PROCESSED=<n> UNMARKED=<n>  # drift = (M-P-U)post − (M-P-U)pre
```

Nonzero drift ⇒ slots left in-flight across the relay — a pre-KRW race
signal that works even on sessions where the carriage degrades. From the
dunkeyyfong T8130 analysis (2026-12-31 cross-ref: three
`UAT_UNMAP_MARKED`/`UAT_UNMAP_PROCESSED`/`UAT_UNMAP_UNMARKED` counters,
named by the SPTM state machine phases themselves). The counters are
SoC-independent (they're SPTM firmware globals reported through kernel
telemetry, not hardware registers); the T8150 names are identical.

Census mechanics note: a census read wedge (F53-class — the SmartIO
kobject page wedge generalizing to these reads) is recorded as
**instrument death, no verdict**, and becomes a wedge-root-cause data
point. Read failures emit; no silent `continue` (F28(c) class).

## 4. The five gates, checked in advance

1. **MECHANISM.** Every load-bearing receipt is at this exact geometry:
   ep11 masked clear at task death (p430), ep10 SET at device create
   (p429), store-pair structure (F36c disasm, all three builds),
   find-first-free lowest-index re-hand (§10.8 static). The one
   unreceipted item — the compressed interval — is the *object of
   measurement*, not a premise. F50's queue-abort receipt does not
   transfer as a kill here: this geometry has no dead-ctx in-flight
   writer. **PASS.**
2. **SUCCESS-REGISTRABLE.** H1's success bytes are timestamped
   role-file lines (ms scale — the p432 dispatch-number marker trick is
   not needed at this granularity). H2's are the census slot encoding,
   format p428-verified live. H3's are error/panic receipts. Nothing
   masks them: the census dumps raw per-slot qwords with per-slot
   attempted/ok/fail counts; the claimer performs device-create + one
   control write only (no sweep buffers, no memset that could erase a
   residue channel — round 1 has no residue channel to erase).
   **PASS.**
3. **FAILURE-REGISTRABLE.** Heartbeats on both sides; a missing
   `V-HOLD` after kill or missing `C-WRITE1`/`C-DEV` after signal is
   itself the instrument-death receipt (p438 round-0 lesson: the driver
   polls role files, silence after T seconds emits INSTRUMENT-DEATH).
   Census emits completeness receipts per slot. **PASS.**
4. **REGIME.** The race moment (kill→claim) is externally driven by the
   Mac and receipted by the heartbeat gap + `C-SIGNAL`; both processes
   are ordinary apps with no corrupted-heap inheritance (F40 applies
   only to the chain process; neither role is it). The census runs in
   separate fresh sessions bracketing the relay — it cannot die in the
   band because it is never in the band. **PASS.**
5. **BOTH SIDES RECEIPTED.** The free side (ep11 at death) is receipted
   at this geometry by p430 plus this run's own `V-HOLD` gap; the
   install side is receipted by the POST census (H2). The *consumption*
   side (H3 — system-ctx GPU traffic) is not ours to liveness-receipt;
   its registrable channels (K-PANIC, claimer error lines) are armed,
   and the verdict line must state the restriction. **PASS with the H3
   system-side restriction stated.**

## 5. Kill criteria (explicit)

- **K1** — resident-claim interval floor > ~1 s across calibration
  attempts: compressed-cycle premise dead; record the true floor; the
  family closes at this geometry (meeting §6 candidate-#1 kill).
- **K2** — POST census shows the claimer did not take the freed slot
  (slot 8 unchanged residue, or claimer root in a different slot with 8
  still victim-residue): the realloc premise dies on hardware; the
  §10.8 static receipt is contradicted — a finding either way, filed to
  the register, not a silent move-on.
- **K3** — census transport wedges on the TTBAT/registration reads
  (F53-class): instrument death, no verdict; logged as a
  wedge-root-cause data point (object-specific vs page-specific).
- **K4** — *scope bound, not a kill:* direct torn-pair observation is
  out of scope for round 1 (ns window; declared receipt-hard, meeting
  rank-6). Any round-2 design that claims to catch the pair directly
  must re-pass gate 2 on paper first.
- **K5** — PRE or POST census contradicts the p430 ep11 signature in
  any load-bearing way (e.g. POST shows slot 8 still victim-*valid*
  after a completed death+claim): the free side fails on this run —
  record, do not adjudicate H2.

## 6. Honest ledger (pre-build)

- The stale-schedule-entry consumer (§0) is **[HYPOTHESIS]**; whether
  G18P scheduler switch events targeting ctx 8 survive across the
  death→claim interval is unreceipted. H3's N-cycles-at-ns-draw is a
  weak-negative instrument by construction — the verdict line must say
  so.
- The ~40 ms claimer-create figure is p429's bracket at op start, not
  this shape's; H1 measures it. Target < 500 ms is the meeting's
  demand, not a receipt.
- **Third-party ctx confound for H2:** any *other* process creating a
  Metal device mid-relay could take slot 8 before the claimer.
  Mitigations: idle device (no user foreground apps), short relay
  (minutes), and the K-REG cross-check (registration table shows
  exactly who holds what). If PRE and POST censuses bracket a clean
  relay and slot 8's POST root disagrees with the claimer's expected
  create time, the confound is recorded, not adjudicated.
- Census anchors: TTBAT base via kernel global `0xfffffe000b80ec48`
  (p428 receipt); perCPU `+0x138` is the 27.0.1 value (27.3.1: +0x148)
  — re-derive before the run (gotcha #2).
- Post-run session chain behavior follows the current Terminus state
  (bandprobe unstage receipt, 2026-12-31 session); the run log must
  record the exact Terminus revision used for the census sessions.

## 7. Round plan

- **Round 1:** H1 + H2 only. One calibration pass (single V→C cycle,
  measure the true floor), then a relay of N=3–5 cycles. Census PRE
  once (V armed, C ctx-less), census POST once (relay done), plus
  K-PANIC. H3 channels armed but deferred.
- **Round 2 (gated on H1 PASS < 500 ms and H2 PASS):** raise N for H3
  sampling; consider a GPU-load amplifier (windowserver-visible
  workload) to raise context-switch traffic across install windows —
  spec amendment re-passing all five gates before any build. No
  round-2 build happens on a round-1 instrument death (K3) until the
  wedge root-cause lands.
