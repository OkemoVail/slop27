# SmartIO kobject transport wedge — static root-cause (bifurcation + re-attribution)

**Date:** 2026-12-31 · **Status:** static analysis complete, controls
specified (no device work this session) · **Revises:** the `[INFERRED]`
mechanism paragraph of Q4 inventory §4 / F53 (the `[VERIFIED]` transport
*fact* — the wedges happened — stands unchanged).
**Method:** wedge-signature classification across the q4 census run logs
(`/tmp/opencode/terminus-docs/q4-cen*.txt`, `q4-loc*.txt`,
`q4-silocate*.txt`) against the transport mechanics in Terminus
`krw.m`/`probe_plan.m`.

## 1. The finding in one line

**F53 conflated two wedge signatures with different mechanisms. The
carrier-relay wedge is very likely not about the kobject at all — it is
the receipted ANE burst-degradation class (F38 / fd-chain runs 8-9 /
F40) — while the bulk-window fill hang remains a live address-class
hypothesis. Neither was ever tested with a control, and one control
(C1 below) is cheap and decisive.**

## 2. The bifurcation: two signatures, not one

Classifying every census wedge by its last-emitted line:

| Signature | Last line | Wedge site | Runs |
|---|---|---|---|
| **A — carrier load-hang** | `kread64 begin …` (no `KREAD RAW` ever) | inside ANE `loadModelData` — the model load never returns | 34 (clean); 6/7-class censuses (`kread64 begin` then silence) |
| **B — bulk fill-hang** | `KBULK PHASE copyout-begin …` (no `copyout-end`, no `COPYOUT_HANG`) | inside the kernel-side flavor-3 fill (`HostStatisticsFill` worker) | 17/18/20/22/23/25/27/30/32 |

Signature A and B are different code paths on different engines (ANE
model load vs kernel memcpy from the DMA window). They were reported as
one wedge ("both transports wedge on the kobject") — that framing is
what this doc corrects.

## 3. Signature A re-attributed: burst-sensitive ANE degradation, not the kobject `[INFERENCED — strong]`

Three receipts, mutually reinforcing:

1. **Run 7's same-page refutation of address-class** (the decisive
   one): the census read `kobject+0x0` **PASS** (`KOBJ
   vtable=0x4fd6fe0049c64fb8 (NOT-STATIC)`), then `+0x8..+0x88` fine —
   18 carrier reads on the *same object, same 16K page, same MTE tag
   granule family, same session, same transport* — and the 19th read
   (`kobject+0x90`) wedged forever. No page-class, tag-class, or
   object-class mechanism can pass 18 touches and stall the 19th. MTE
   tags are per-16B-granule but kernel allocations carry one tag per
   allocation — the kobject is one allocation; per-granule tag
   variation inside it is not a real thing.
2. **The wedge offset is run-dependent on the same object**: +0x90
   (runs 6/7), +0x30 (run 20), +0x0 (runs 25/30/32/34). A target-class
   mechanism wedges at a fixed boundary; a state-class mechanism
   wedges wherever the state runs out. The observed distribution is
   the latter.
3. **The mechanism class is already receipted on non-kobject reads**:
   fd-chain runs 8/9 (2026-12-29) — "the 3rd *consecutive* slow
   kread64 wedged the chain twice: ANE zero-loads degrade to 'no
   memory (transient)' and the read-carrier model load never returns
   (*fresh boot, fresh budget*)" — on ordinary `fileproc`/ofiles heap
   reads, no SmartIO object in sight. F38 (ANE-budget-metered polling)
   and F40 (p437's mid-chain poll death, same never-returning
   `loadModelData`) are the same class.

**The confound, stated plainly:** every Q4 census was the *first
back-to-back carrier-load burst* of its session — immediately after
either a full walk (runs 6/7: same session) or a fresh chain bring-up
(run 34: fresh session, but the chain itself is a load storm, and the
census read follows the 24-load read-setup + control writes with no
spacing). The walk, by contrast, *never* wedges in any run — its reads
are spaced ~6 s apart by the restore phase (carrier_ms ≈ 2000 +
restore_ms ≈ 3900 per read). The census is the first place the harness
issues unspaced consecutive loads. Target and load-pattern were
perfectly confounded; no census ever read a non-kobject target as a
control.

**Burst model consistency check:** run 7 (census right after the
walk's spaced reads) got 18 reads of grace before degradation;
run 34 (census read 1 right after the chain's dense burst) got zero.
Runs 8/9 (pure back-to-back) wedged at ~3. Directionally consistent
with a stochastic, burst-sensitive budget (F38's "transient"), not
with any fixed count or any address property.

## 4. Signature B: the bulk fill-hang — address-class remains live `[HYPOTHESIS]`

The bulk path's evidence is genuinely different:

- **Within-session discriminator:** runs 20/25/30/32 read the ISP GOT
  statics window *fine* through the same bulk machinery (tagged
  nothing — statics, untagged, below the zone map), then the kobject
  window hang. Same session, same transport state, different target
  class → address-class is not excluded here, unlike signature A.
- **But not all tagged heap hangs:** the fd-chain receipted bulk==slow
  agreement on tagged heap pages (`0xfcfffe2423937280` fileproc slot,
  run 6, 2026-12-29) — other kmem zones fill fine. So the candidate is
  **zone-class, not tag-class**: the AppleSmartIO instance's kmem zone
  (IOKit/kext-instance allocation) vs the proc/file zones.
- **Mechanism candidate:** the flavor-3 fill's source is the ANE DMA
  window; the retarget makes the engine fetch from the target VA. An
  engine-side fetch/translation stall on pages outside the ANE DMA
  path's permitted set (per-engine SAPT/DART permission on that zone)
  would hang the fill without a CPU fault — no panic, exactly the
  observed signature. `[HYPOTHESIS]` — the ofiles/fileproc successes
  say "some kernel zones are fetchable," not "this one is not."
- **Watchdog caveat (harness defect, recorded):** every signature-B run
  shows `copyout-begin` with **no** `COPYOUT_HANG` despite the 10 s
  watchdog (krw.m:5966-5976) that must fire if the fill hangs. Either
  the runs were captured/killed inside the 10 s window, or (more
  likely) the watchdog line emitted but was lost to log-buffering at
  kill. **The last line of a wedge log is a lower bound on the wedge
  site, not a receipt of it** — future wedge harnesses need
  line-flushed emits (or the watchdog emit on a separate flushed
  channel) before the absence of a receipt means anything. This is the
  F28(c) silent-continue lesson in a new coat.

## 5. The controls (cheap, decisive, next session)

- **C1 — the carrier control (decides signature A outright):** after a
  full walk, same session, run the *same back-to-back census shape* on
  a known-good non-kobject target (the portObj's own `+0x0..+0x88`).
  Wedges at a similar distribution → kobject attribution refuted,
  signature A is state-class, full stop. Reads all fine → the kobject
  attribution survives and C3 decides the state question.
- **C2 — the bulk control (decides signature B's class):** same
  session, after the GOT statics window fills fine, bulk-read a
  *different* tagged-heap zone (portObj page) before any kobject
  window. Fills fine → signature B is kobject/zone-specific
  (page-class confirmed for the bulk path). Hangs → signature B is
  also state-class and the zone hypothesis dies.
- **C3 — the spacing control (reopens Q4 1-3 if C1 wedges):** kobject
  census with the walk's ~6 s spacing between reads (or one read per
  fresh session, ctx-file resumed — the silocate/silocensus split
  machinery already supports arbitrary granularity). All 8 qwords land
  → the carrier path fully reopens Q4 items 1–3; the "killed by
  transport" verdict becomes "killed by load-burst management."

C1 and C2 are one session. C3 is at most a handful.

## 6. Consequences

- **F53's transport fact stands; its mechanism paragraph is
  superseded by this doc** (annotation in place at the Q4 inventory).
  The Q4 items 1–3 verdict softens from "not receiptable through
  current KRW transports" to "not receiptable through *unspaced*
  carrier bursts; reopenable pending C1/C3, with the bulk path
  separately gated on C2."
- **F42 (patchbay endgame) and F49 (delivery check) unblock
  conditionally:** if C3 lands, the staging-buffer and ring reads ride
  the carrier with spacing — no new primitive needed.
- **p440 inherits this directly (its K3 kill criterion):** the p440
  census targets are statics/SPTM regions, not IOKit heap, but the
  same burst-sensitivity applies to any post-walk census burst —
  the p440 census design must use spaced reads or session splits, and
  its wedge receipts need flushed emits (the §4 watchdog caveat).
- **The generalization question F53 posed** (does the wedge generalize
  to similar IOKit objects or page classes?) was asking the wrong
  axis: for signature A the right axis is *load pattern*, not page
  class; for signature B it is *kmem zone*, and C2 is the experiment
  that answers it.

## 7. Open questions

- Whether the ANE degradation budget is count-based, thermal, or
  time-window-based — C3's spacing data will show the recovery
  constant; runs 8/9 vs run 7 vs run 34 only bound it.
- The zone-fetch-stall mechanism for signature B (per-engine
  permission) is checkable statically in principle (kmem zone →
  SAPT/DART engine permission mapping in the kernelcache), but the
  C2 control is cheaper than the RE.
- Whether the bulk fill's hang is in the engine fetch or the kernel
  memcpy after it — undistinguishable until the watchdog receipt
  actually survives (flushed emits first, then re-run).

## 8. Public cross-reference: jinsb's vendored Terminus (2026-12-31)

An independent second implementation of the same ANE-carrier KRW
family is now public: `github.com/34306/jinsb` (GPL-3.0 tweak-injection
jailbreak for 27.0–27.2.1, vendoring `jinsb/terminus/krw/`). Verified
against their `krw_ane_read.m` source directly this session.

**Corroborates this doc's attribution:**

- Their read path is a near-verbatim sibling of our `krw.m`: same
  HOST_VM_INFO64 relay protocol (freeze control UINT64_MAX/0x100,
  redirect, decode +0x48/+0x90), same six restore offsets
  `{0, 0xa0, 0xa8, 0xc0, 0x48, 0x90}`, same 900 ms settles, same
  restore-retry loop. Independent derivation of the identical protocol
  = the protocol decode is correct.
- **Their load-result contract classifies flaky load completions as
  expected behavior:** `knownReject` (code 6, or 53/59 with underlying
  status 1/0x13 at stage 4) and `expectedPostStoreReject` ("a rejected
  load can still complete its mapped store", `acceptsCompletedLoad`
  flag) are *named, handled states* — a second-implementation receipt
  that load-state flakiness (hangs, post-reject completes, late async
  stores) is an intrinsic property of this carrier family, not a
  kobject page property. This is precisely the state-class premise of
  §3.
- Their target-profile flags (`transientZeroWrite`, `readCarrierKind`
  native/generic, `socketCompatible`, `cloneArchitecture`) receipt
  that geometry-dependent carrier behavior is a known axis of the
  family.

**Checked and closed — the "missing fix" hypothesis:** diffing their
read path against ours line-by-line: our krw.m **already contains**
every settle/verify/retry they have (restore retry loop at
krw.m:5154-5192, rearm freeze/re-verify at 5206-5226, both settles) plus
emit receipts they lack. Their "1.0.3: read guard without overflow"
commit fixes an overflow in the read guard — our guard
(`prepareReadContextForTarget`-equivalent bounds checks) has the
equivalent `address < 0x40` / add-overflow checks. **No carrier-protocol
fix to adopt; the wedge is not explained by a known bug in our
transport copy.**

**Rejected from the cross-reference (numerology, recorded to prevent
recirculation):** the claim that our run-6/7 census wedge at
`kobject+0x90` "lands exactly on their result-word boundary" conflates
two address spaces — their `+0x90` is a *relay* offset (the frozen
HOST_VM_INFO64 snapshot at a kernel static), while our wedge was at
`kobject+0x90`, a *target* address in the IOKit heap. No mechanism
connects them; the coincidence is an artifact of `0x90` appearing in
both protocols.

**Secondary value, parked:** their injection endgame (SpringBoard
exception-port call channel, SB PAC keys — `Inject.m`/`Pump.m`) is a
public second implementation of the "call don't corrupt" endgame shape
— reference material for the F42 patchbay endgame's *post*-transport
stage, not for the wedge question.
