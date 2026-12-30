# p439 combined run log — retype-site measurement (chain LIVE)

**Date:** 2026-12-31 ~03:20 HKT · **Tag:** RECONSTRUCTION-FROM-PUBLIC-PATCH
**Design:** presscarve is the combined instrument — it already has every
piece the p439 spec §3 asks for, receipted in prior runs:

- PHASE0: pre-pressure KRW arming (TTBAT → ctx root → leaf-PA snapshot)
- Race: marker pool (0xE7E7xxxx) freed under pressure, leaf-bait forces
  XNU to allocate PT pages from the freed pool
- Witness (c): KRW rescan of our leaf tables — marker inside a PT =
  PT-RETYPE-WITNESSED (the type-transition receipt)
- Witness (a)/(b): fresh-mapping scans for marker/PTE recycling

**Gate check for this round:**

1. **MECHANISM**: gate 1 PASS (band reached, [p439-gate1-run-log.md]).
   Presscarve's race shape is the sptm-lab PT_LANDED geometry. PASS.
2. **SUCCESS-REGISTRABLE**: `PT-LANDED leaf=N word=W val=0xE7E7xxxx` —
   marker inside a page table, explicit per-hit receipts. PASS.
3. **FAILURE-REGISTRABLE**: per-round `data_hits/pte_recycled/pt_landed/
   memlvl/freeMB verdict=` + final RESULT line; missing-channel case
   receipted (`PHASE0 no PT root — channel (c) blind`). PASS.
4. **REGIME**: pressure-driven retype external to the witness; the chain
   runs mid-chain step 7.5 as receipted (chain-skip REMOVED — verified
   gone via UNSTAGE receipt + fetch-error check). PASS.
5. **BOTH SIDES**: free side = PT_LANDED in leaf rescan (KRW); write
   side = markers resident in freed pages. Both live in the same round.
   PASS.

## Run 1 (baseline params: pool=256MB bait=512MB rounds=6)

_(receipts below)_

## Run 1 — presscarve r1 (pool=256MB bait=512MB rounds=6)

Invalid instrument: channel (c) blind (`PHASE0 ctx_id=0xffff` — **root cause
found: the IOUAT/TTBAT walk runs BEFORE MTLCreateSystemDefaultDevice()**, so
the app has no GPU ctx at PHASE0 time; presscarve's channel (c) was
structurally dead by ordering in every prior run — sharpens F28's structural-
blindness verdict with a mechanism). Rounds 1–4 clean at memlvl 30–50,
round 4 hit freeMB=82 (in-band transient). Silent death at round-5 alloc —
jetsam top-consumer signature (256MB pool + 512MB churn on top of the
still-live round-4 churn). Device did not reboot.

## Run 2 — ptlure r2 (victim=256 churn=1536 bait=1024, no external apps)

Valid, OUT-OF-BAND. freeMB min 1105 — the r1 jetsam had cleared and the
system rebalanced to a ~2740MB reservoir; 2.8GB of demand was absorbed by
reclaim/compressor. Adjudication: reservoir-scaling receipt, not an H1-R test.

## Run 3 — ptlure r3 (churn=2048, external apps foreground)

Valid, OUT-OF-BAND. freeMB min 124 (single t=1s transient), then plateau
~430–560MB. **Root cause: the churn fill is memset(0x22) — fully
compressible; the kernel compressor eats the 2GB pool in seconds.** This
also retroactively explains why the gate-1 bandprobe run (memset 0x44) only
held the band ~70s: that was compressor lag, not sustained wire demand.

## Run 4 — ptlure r4 (churnraw=1, arc4random fill, external apps) — ADJUDICATING RUN

```
CHURN 2048MB incompressible + 1024MB leaf bait + 256MB live victim
WATCH t=231s freeMB=95   *** entering band ***
WATCH t=255s freeMB=94
WATCH t=281s freeMB=97
WATCH t=306s freeMB=103
... sustained in-band through t=408s (min 84MB) ...
RESULT foreign_hits=0 committed=214528 verdict=no-landing-observed
```

**In-band for ~3 minutes** (84–127MB, t≈200–420s), 214,528 marker dispatches
over the live-GPU-mapped victim during the band, zero foreign words in CPU
readback.

## p439 ADJUDICATION — H1-R NEGATIVE AT THE RETYPE-SITE GEOMETRY

**Gate 1: PASS** (band reachable on T8150; r4 proves it is sustainably
holdable with incompressible churn + external apps).

**H1-R (live GPU-mapped victim page retyped XNU_DEFAULT→PAGE_TABLE under
device-wide pressure, witnessed as foreign PTE content in CPU readback):
NEGATIVE.** In-band, in-flight-write-covered, witness-armed, run to
completion. No retype landing observed in the valid geometry.

This closes the p439 retype-site measurement per spec: the retype-site race
does not land on this hardware in the ptlure shape. Together with F50
(task-death geometry negative), both cursed-race on-device geometries are
now adjudicated negative on T8150 / 27.0.1 in our harness shapes.

**Instrument receipts this session:**
1. Compressible churn is dead pressure on this kernel — compressor absorbs
   GBs of memset fill in seconds. All future pressure work uses
   arc4random_buf fill (churnraw=1 receipted).
2. Reservoir scaling: band entry depends on the free-reservoir state at run
   start, not just demand size; external apps are needed to eat the rebalance.
3. presscarve PHASE0 ordering bug: IOUAT walk must run AFTER Metal device
   creation for channel (c) to ever be live.
