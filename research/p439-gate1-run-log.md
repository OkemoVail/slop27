# p439 gate-1 run log — pressure-band reachability (BAND REACHED)

**Date:** 2026-12-31 ~03:00 HKT · **Tag:** RECONSTRUCTION-FROM-PUBLIC-PATCH
**Question (p439 spec gate 1):** can device-wide pressure drive free bytes
below ~100MB (the sptm-lab PT_LANDED band) on T8150 / iPhone Air 16GB?

**Instrument:** new `bandprobe` op (Terminus `2cde74d`) — userspace-only,
chain-skip compatible, free bytes via `host_statistics64` (the
F27-consistent channel), memlvl recorded in parallel, `minFree`/`minMemlvl`
tracked, `VERDICT REACHED/NOT-REACHED`.

## Baseline (no pressure)

```
p439-g1-baseline VERDICT watch=60s minFreeMB=1276 minMemlvl=47 band=NOT-REACHED
```

Free at rest: 1276–1390MB, memlvl 47–48. ~1.2GB of additional wire demand
needed.

## Pressure run (1536MB touched churn + 1024MB shared-file leaf bait)

```
CHURN bytes=1610612736 chunks=192 took=-146ms
HB t=0s    freeMB=87  memlvl=38  <- first dip below 100 already at t=0
HB t=5s    freeMB=219 memlvl=39  <- system rebalanced (speculative freed)
HB t=15s   freeMB=322 memlvl=40
... gradual decline as leaf-bait faults accumulate ...
HB t=105s  freeMB=142 memlvl=37
HB t=120s  freeMB=78  memlvl=37  *** BAND ***
HB t=140s  freeMB=69  memlvl=37  <- minimum
HB t=160s  freeMB=78  memlvl=37
HB t=175s  freeMB=102 memlvl=39
VERDICT watch=180s minFreeMB=69 minMemlvl=37 band=REACHED
```

## Adjudication

**Gate 1: PASS — the band is reachable on T8150.** Sustained ~60+ seconds
inside 69–105MB, twice dipping below 100MB (t=0 transient and the
t=105–175s plateau). No jetsam kill (the ~2GB churn line held, consistent
with the p434 receipts).

**Secondary receipts:**

1. **The pressure driver can be fully in-app** — no Safari/WebGL/camera
   needed for the band itself. This simplifies the p439 §3 architecture:
   the pressure driver and the victim can share one process (the spec's
   separate-driver assumption is unnecessary), which also kills the
   backgrounding risk (in-app pressure cannot be suspended by iOS).
2. **memlvl vs free-MB divergence confirmed live**: memlvl only reached 37
   at free=69MB. The p433/p435 "memlvl 25–26 / 33–50 never entered the
   band" receipts were measuring the wrong channel — the band is a
   free-bytes condition, and it was reachable all along. This partially
   rehabilitates the earlier pressure campaigns: their pressure may have
   been closer to the band than memlvl suggested.
3. **Two-dip shape**: the t=0 dip (87MB, right after churn alloc) shows
   the band is enterable *on demand* by allocation alone; the system then
   rebalances via speculative reclaim before the leaf-bait faults drive
   the sustained dip. A p439 measurement run should target the sustained
   plateau (leaf-bait driven), not the transient.

## Consequence for p439

The retype-site measurement is **unblocked**: the spec's gate-1 unknown is
closed PASS. The remaining gates (2–5) apply to the combined measurement
run (live victim + pressure + pre-armed FTE witness), which needs the
chain live (presscarve PHASE0 machinery) — i.e., **chain-skip must be
removed** for that session. The combined op is the next build:
stalearm's live marker queue + bandprobe's pressure + presscarve's PHASE0
FTE snapshot/re-scan, in one plan op, sequenced: PHASE0 arm → queue
start → pressure ramp → witness scans → verdict.
