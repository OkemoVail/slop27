# p438 run log — round 0 (gate-4 breach, instrument death)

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

## Round 1 (retry) protocol changes

1. `arm`: stage `Documents/chain-skip` BEFORE launching Terminus.
2. `scan`: same — the claimer is a fresh launch, chain suppressed.
3. The driver now re-stages the plan file on every step (already does).
4. Kill criteria unchanged; if the victim arms and the claimer
   completes with `C-VERDICT`, the round is valid regardless of outcome.
