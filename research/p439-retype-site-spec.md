# p439 — Retype-site GMMU-survival spec (the F50 retirement-rule successor)

**Date:** 2026-12-31 · **Status:** spec (pre-build) · **Tag:**
RECONSTRUCTION-FROM-PUBLIC-PATCH
**Decides:** the one remaining on-device unknown of F46 §8 — whether a
GMMU-resident translation survives the **retype-site** TLBI
(`sptm_retype`'s inlined `perform_gmmu_tlbi_if_needed`, F46 §6) on
T8150 silicon. F50 closed the *task-death* geometry (the firmware aborts
the abandoned queue at death); the retype site is where the victim's
queue is **alive by construction** — no death, no abort, the raced TLBI
fires while the victim's GPU work is in flight.

## 0. Why this geometry is different from everything that died

The full receipt inventory of what closed:

- **F25 (p433):** in-flight GPU work pins a Metal buffer backing —
  free-vs-write on the *same buffer* is mutually exclusive.
- **F28/F29 (p434/p435):** the GPU-side chase family (raw unbound CPU
  VA writes) is dead — the GPU drops writes to unmapped VAs; the
  no-arg `detachBacking` frees nothing.
- **F50 (p438):** the task-death drain variant is dead — the firmware
  aborts the abandoned queue at death; no post-death dispatches exist.

What none of these touched: **a live victim whose pages get retyped by
SPTM while its GPU work is in flight, with the raced translation being
the victim's own live mapping** — the F46 §7 unserialized interval
(ctx-teardown → retype hold unrelated locks; the SAPT-permissive window
is exactly there). The victim never dies in this shape; F50's abort
never fires. The retype is driven by **device-wide memory pressure**
(the sptm-lab PT_LANDED receipt family: free <~100MB band), which
userspace can generate (Safari/WebGL at the receipted pressure URL,
or a Terminus-side churn op).

## 1. Hypothesis

**H1-R — retype-site GMMU survival.** Under device-wide pressure deep
enough to force XNU's page-table reclamation/retype of a page in the
victim's live-mapped range, a victim GPU dispatch in flight across the
retype window writes through a translation the retype's TLBI was
supposed to kill — and SAPT does not block it (F45: the retype-site
SAPT mutation happens *before* the TLBI, but the ctx-teardown → retype
interval is unserialized and SAPT-permissive; and the ep-path itself is
SAPT-blind).

The receipt that decides it: a marker written by the victim's *live*
GPU queue, into the victim's *live-mapped* buffer, arriving at a page
that the KRW witness shows **transitioned type** during the window —
i.e., the write landed through a stale translation of a page SPTM
retyped mid-flight.

## 2. The witness problem (and why KRW must be pre-armed)

F28's lesson: a *blind* witness produces clean verdicts that carry no
evidentiary weight. The retype-site witness must be able to *see the
type transition itself*:

- The FTE type code for XNU page tables is receipted: `0x14` =
  `XNU_PAGE_TABLE` (F33), and FTE+6 is the free-path counter pair
  (E5/E9). A KRW read of the victim page's FTE **before and after**
  the pressure window, plus a mid-window sample, receipts the
  transition (or its absence).
- The KRW arming must follow F27/p436: **armed before the pressure
  ramps** — the F40 mid-chain wedge dies if reads are issued mid-
  pressure. The pre-arm read of the FTE range + the post-pressure read
  are the two safe points; a mid-window sample is only safe if issued
  through the receipted bulk-read channel with the trusted-range
  exemption (p437 machinery).

## 3. Architecture sketch (to be detailed at build time)

1. **Victim (stalearm shape, live):** armed marker queue over a large
   live-mapped shared buffer range; heartbeats with `last_dispatch`
   (p438 machinery, unchanged). The victim NEVER dies — no SIGKILL.
2. **Pressure driver:** the receipted Safari/WebGL URL on-device (or a
   Terminus churn op), ramped until `kern.memorystatus_level` receipts
   the free <~100MB band (F25's flat-25/26 negative showed background
   apps don't suffice — the driver must be foreground-heavy).
3. **KRW witness (pre-armed):** pre-pressure, walk the victim buffer's
   backing PAs → FTEs, snapshot types; record the leaf-table geometry
   (p428–p430 TTBAT cartography machinery).
4. **Mid-window:** victim keeps dispatching; pressure holds the band;
   the witness samples FTE type changes + reads the victim buffer for
   markers (bulk-read, trusted-range).
5. **Post-window:** victim still alive, queue drained; full buffer
   scan; FTE re-snapshot; adjudicate.

## 4. Gates (to be checked before the build)

1. **MECHANISM:** retype of a live-mapped page under pressure is
   [CORPUS] (sptm-lab PT_LANDED family), not yet receipted on OUR
   device at OUR geometry — the first job is to receipt that a type
   transition happens at all under our pressure driver (the witness's
   own FTE delta is that receipt).
2. **SUCCESS-REGISTRABLE:** marker arrival at a transitioned page,
   with dispatch number > the last pre-transition heartbeat's done.
3. **FAILURE-REGISTRABLE:** pressure-band receipts (memlvl), FTE
   snapshot deltas (or their absence), victim heartbeats, witness
   scan completeness, control writes.
4. **REGIME:** pressure-driven retype is external to both victim and
   witness; no task death; no chain in the timed path (chain-skip
   staged; KRW pre-armed before the ramp per F27).
5. **BOTH SIDES:** the free side is the FTE type transition (KRW
   witness); the write side is the victim's live queue (heartbeats).
   Both must be receipted live in the same window.

## 5. Honest ledger (pre-build)

- The PT_LANDED free-band (<~100MB) is [CORPUS] (sptm-lab Run 193 /
  ADAM §16), never receipted on this device — p433's memlvl 25–26 and
  p435's 33–50 never entered it. The pressure driver's first job is
  to receipt the band is reachable at all on T8150/iPhone Air (16GB
  device — the band may need the receipted Safari WebGL path, not
  just app churn).
- Whether XNU actually retypes *live-mapped victim pages* vs reclaiming
  clean file-backed/anon pages elsewhere is the gate-1 unknown. A
  clean negative here (no FTE transitions in the victim range under
  full pressure) closes the retype-site variant at this geometry too —
  and the cursed-race reconstruction's on-device program would then
  be fully exhausted, with the chain's remaining hope moving to the
  trigger-placement question (F46 §8's third open) and SmartIO Q4/Q5.
- F29's presscarve-v2 design constraints carry over verbatim:
  retain-and-reclaim only; type-transition witness; v102 write-side
  only if rebuilt.
