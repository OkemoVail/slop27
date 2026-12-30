# p438 run log — round 0 (gate-4 breach, instrument death) + round 1 (H1 clean negative)

**Date:** 2026-12-31 00:47 HKT · **Tag:** RECONSTRUCTION-FROM-PUBLIC-PATCH

## What happened

Driver `arm` staged the victim plan (`stalearm`, userspace-only) and
launched Terminus. Receipts (pulled log,
`/tmp/opencode/terminus-docs/p438-live.txt`, 146 lines):

```
00:47:29.952  PROBE_PLAN 0 p438-victim CAL spin=4000000 ms=342.28 spin/ms=11686
00:47:34.736  JB BULK_SESSION open (direct-exact fast reads, pre-carrier)
00:47:40.347  JB SOCKET_CARRIER unavailable (app task bulk read failed:
              bulk retarget candidate 0xfffffe1bb00224e0 is an untagged
              zone address (corrupt form)) — chain falls back to ANE reads
00:47:40.352  JB 1 pidhash lookup begin
00:47:42.135  KBULK POINTER phase=read ... (window 7, retarget
              0xf3fffe241854c760)   <- log ends here
```

Then: **kernel panic, device rebooted** (reconnected at 00:49:30,
BuildVersion 24A446 confirmed).

## Adjudication

**INSTRUMENT-DEATH — no H1 verdict.** Per the outcome table, this row:
"No heartbeats / missing control → no verdict; diagnose before rerun."

**Gate 4 (REGIME) failed — harness wiring, not the spec.** The spec's
design intent (§3): the victim is a plain launch running a userspace-only
plan with **no KRW anywhere in the timed path**. What actually happened:
`viewDidAppear` ([main.m:111-147](/Users/ar12c/Desktop/27codesignthing/Terminus/src/main.m))
runs a userspace-only plan pre-chain but then **falls through to
`[self run]` — the full KRW chain** — concurrently with the victim's
arming. The chain's kernel writes raced the arming; the carrier
bring-up already receipted the corruption signature (`untagged zone
address (corrupt form)` — the F40-class wedge), and the chain died at
JB step 1 in a KBULK pointer-chase → panic.

The receipted fix mechanism exists and was built for exactly this:
the **`chain-skip` marker** (main.m:130-146, "race-hygiene experiments
... need the userspace plan to run WITHOUT the chain's own kernel-write
machinery in flight"). The p438 driver simply never staged it. p431's
runs survived this same shape by luck (the chain completed fast enough
to not wedge against the arming); tonight's chain wedged and panicked.

**Why this is not an F40 refutation of the design:** the spec's claimer
(fresh launch, no chain inheritance) is unaffected — the claimer shape
remains sound. What died is the *victim* launch shape on Terminus: a
userspace-only plan does not suppress the chain on plain launch. The
fix is one driver-side change: stage `Documents/chain-skip` before both
launches. No app rebuild needed.

## Consequences

- The panic is attributed to the chain-vs-arming interference, NOT to
  any race-landing behavior — nothing about H1 was tested.
- The device reboot cleared: KASLR cache, any pending plan, the dead
  victim's process state. The `probe-plan.json` staged at panic time
  was consumed by the panic (the reboot wiped the app's container
  tmp state but the plan file persists in Documents — the driver must
  re-stage on every step anyway, so no cleanup hazard for round 1).
- Re-gate: gates 1-3, 5 unchanged PASS. Gate 4 re-passes **with the
  chain-skip marker staged** — the victim launch then runs the
  userspace-only plan pre-chain with the chain suppressed, which is
  the spec's intended regime verbatim.

## Round 1 result (2026-12-31 01:00–01:03 HKT) — H1 CLEAN NEGATIVE

Executed after the round-0 gate fix (chain-skip staged; victim ran
userspace-only, no JB lines in the receipt log). Receipts
(`/tmp/opencode/terminus-docs/p438-victim.txt`, `p438-claimer.txt`):

```
V-ARM side:  ARM bufs=64 pages=4096 · WRITE1 cpu0=0x41414141 verdict=LIVE
             CAL spin=4000000 ms=342.00 spin/ms=11696
             CHAIN COMMITTED initial_dispatches=120000 spin/dispatch=58480 enc_sec=286.4
             HOLD elapsed=5s  done=117952 pending=10240 drain/s=23590
             HOLD elapsed=25s done=126016 pending=10368 drain/s=1613
             HOLD elapsed=45s done=134272 pending=10304 drain/s=1651 last_dispatch=144576
KILL:        SIGKILL at 01:00:10.6 (pid 613)  — ~10,304 dispatches pending
C-CLAIM:     C-DEV device=Apple A19 Pro GPU dev_ms=0.0 · armed lastdone=134272
             3 rounds × 192 bufs, alloc_ms ≤ 6, 176 scans/round
C-RESIDUE:   round 0/1/2 hits=0 post_death=0 ambiguous=0
C-CONTROL:   gpu_write_live=1
C-VERDICT:   lastdone=134272 post_death_dispatches=0 total_hits=0 ctrl_live=1
             verdict=H1-NEGATIVE (no post-death dispatches; control live —
             firmware aborts the abandoned queue at task death)
```

**Adjudication (outcome-table row 2): H1 clean negative at this
geometry.** All five gates receipted live on-device:

1. Victim armed + 3 heartbeats pre-kill (drain steady ~1,650/s).
2. ~10,304 dispatches provably pending at the kill (last_dispatch
   144576 − done 134272).
3. Claimer = fresh launch, chain suppressed, control GPU write live.
4. All scans completed (3 rounds × 176 scans, 2.3 min total).
5. Zero post-death markers. Zero residue hits — even *below* lastdone.

**What this closes:** the p431 open question — **the GPU firmware
aborts the victim's abandoned queue at task death.** No GMMU-originated
access survives the ep11-at-death TLBI on T8150 silicon. The
task-death-drain variant of the cursed race is dead in this shape.

**What this does NOT close (the spec's retirement rule, §4):** the
GMMU-survival question at the **retype site** — F46 §6's shape, where
the raced TLBI is inside `sptm_retype` with a live ctx, not at
task-death teardown. The victim's queue never survived long enough to
test the *raced* translation because the firmware kills the queue
outright. Any write-side/double-mapping variant must therefore target
the retype-site geometry — a new spec (p439 candidate), not a rerun.

**H2 collateral receipt:** zero residue hits at *any* dispatch value
means the victim's 64 MB backing was not recycled to the claimer's
192 MB fresh allocation within the ~140 s scan window (or was zeroed
on free). The realloc interval, if finite, exceeds this window or
crosses a zeroing boundary — recorded, not adjudicated (H2 was
deferred per gate 5; this round's claimer budget was tuned for H1).

**Instrument notes (cosmetic, no verdict impact):** the claimer's
trailing `FAIL missing/bad va` is the known stalescan fall-through
audit artifact (probe_plan.m:2321 comment — ptlure2 got the `return`,
stalescan hasn't); the C-VERDICT was emitted before it. `C-SHAPE` was
not implemented (spec §3's optional line — no hits to shape this
round). The driver's round-0 `arm` timeout was a receipt-path bug
(userspace-only plans emit to `probe-plan-receipt.txt`, not
`krw-probe.txt`) — driver-side fix, no app change.

## Device state after round 1

Claimer SIGTERM'd (pid 637). The `Documents/chain-skip` marker is
**still staged** — left in place for follow-on p438-family sessions;
it suppresses the chain on plain launch, so REMOVE it before any
KRW-plan session or the chain won't run.

