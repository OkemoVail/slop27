# p438 — Reconstructed-race on-device spec (GMMU survival + realloc interval)

**Date:** 2026-12-30 night · **Status:** spec (pre-build) · **Tag:**
RECONSTRUCTION-FROM-PUBLIC-PATCH
**Decides:** the two on-device unknowns of F46 §8 — (1) does a GMMU
translation survive the ep11 TLBI on T8150 silicon, and (2) what is the
true ep11→ep10 realloc interval. Both must land before any write-side /
double-mapping / endpoint-shape variant is attempted.

## 0. What died and why (the F38–F40 constraints this design must obey)

The mid-chain KRW poll loop is structurally dead (F40: the receipt channel's
allocations wedge on the chain's own corrupted heap; a silent death between
receipts is its signature). The design consequence is absolute:

- **No KRW anywhere in the timed path.** Nothing mid-chain, nothing polling
  through `krw_kreadbuf` (its wrapper's `recordAPIEvent`/`stringWithFormat`
  allocations are exactly the F40 wedge), nothing ANE-budget-metered (F38).
- **Both unknowns are measurable userspace-only**, with the p432
  dispatch-number marker trick as the post-death proof channel — the one
  instrument half receipted working end-to-end (stalearm: 24000 dispatches
  committed, HOLD 252s, queue never empty, SIGKILL landed).
- The TTBAT bracket (ep11/ep10 slot visibility) is **nice-to-have context,
  not a verdict gate** — dropping it drops the ANE/chain hazards with it.
  If a later round wants the bracket, it runs as a separate pre-arm
  `ttbatmap` op (one-shot, not a poll loop).

## 1. Hypotheses, with the exact receipt lines that decide them

**H1 — write-side (GMMU survival, drain behavior).** The victim's queued
GPU work keeps executing after the SIGKILL (ep11 having fired at task
death), writing markers through translations the TLBI was supposed to
kill. Receipt lines (claimer scan, exact strings):

```
V-ARMED ... last_dispatch=<N>            (victim, pre-kill; N = markers armed)
V-HOLD ... done=<D> pending=<P>          (victim heartbeats; D = last completed)
C-RESIDUE round=<r> hits=<h> max=0x… min=0x…
C-HIT round=<r> t=<t> val=0x… POST-DEATH-DISPATCH   (val = 0xA5A50000|d&0xFFFF)
C-VERDICT post_death_dispatches=<count> max_dispatch=<d> vs last_heartbeat=<D>
```

Adjudication: any marker whose 16-bit dispatch field exceeds the last
heartbeat's `done` value `D` was written after the SIGKILL — post-ep11 GPU
write activity, receipted from userspace without touching the kernel.
Zero such markers with the victim control live = clean negative for H1
(see gate 5 for why this is a true negative, not an instrument death).

**H2 — realloc interval (double-mapping shape).** After the victim's
death, fresh allocations in the claimer reuse the victim's freed backing
while post-death dispatches may still be in flight. Receipt lines:

```
C-CLAIM dev_ms=<ms>                     (ep10 at claimer device-create)
C-RESIDUE ... hits=<h>                   (marker hits in never-memset fresh pages)
C-WATCH ...                             (0x33-fill watch, foreign marker arrival)
C-VERDICT alloc_to_first_hit_ms=<ms>    (if any hit)
```

Adjudication: a residue/watch hit proves the victim's backing was recycled
to the claimer with the victim's markers still being written into it —
the double-mapping receipt at userspace level. `alloc_to_first_hit_ms`
bounds the true realloc interval from above.

**H3 — endpoint shape.** If H1 lands, the shape of the surviving
translation is bracketed by which buffers hit: buffers the victim mapped
(tracked VAs) vs claimer-fresh pages. Receipt line:

```
C-SHAPE victim_va_hits=<h1> fresh_alloc_hits=<h2>   (h1>0 = old-VA survival; h2>0 = recycle survival)
```

## 2. The five gates, checked in advance

1. **MECHANISM.** ep11-at-task-death is receipted at this exact geometry
   (p430: post-SIGKILL masked clear, root residue preserved). ep10 at
   device-create is receipted (p429: ~40ms bracket). The queue-drains-after-
   death behavior is the p431 open question this experiment resolves.
   Nothing here is a receipt from another geometry. **PASS.**
2. **SUCCESS-REGISTRABLE.** The success bytes are the dispatch-encoded
   markers `0xA5A50000 | (d & 0xFFFF)`, written by the victim's own GPU
   dispatches before death and (per H1) after it. Nothing erases them:
   the claimer's residue pass reads every word of every never-memset
   fresh buffer before any memset (p431 stalescan machinery, unchanged);
   the watch pass then reads word0 of every 250ms. False-positive source:
   allocator residue of the victim's CPU-prefill (`0xA5A50000|page`) —
   excluded by construction: the victim prefill and the GPU marker share
   the `0xA5A5` family, so the adjudication key is the **dispatch number**
   (p432): prefill markers encode page indices (bounded by `pages`), GPU
   markers encode dispatch numbers (monotonically increasing past
   `D`). A residue hit with dispatch field ≤ D and ≥ pages* is
   ambiguous → recorded as `C-RESIDUE-AMBIG`, never counted as a hit.
   **PASS with the ambiguity rule stated.**
3. **FAILURE-REGISTRABLE.** Every channel emits completeness receipts:
   victim `V-ARMED`/`V-HOLD` (arm + liveness + last-done boundary),
   claimer `C-DEV`/`C-CLAIM` (device + ep10 fired), `C-RESIDUE`/`C-WATCH`
   (scans attempted/completed), `C-CONTROL gpu_write_live=` (claim ctx
   functional — without it no verdict, only `INSTRUMENT-DEATH`).
   A silent absence of receipts is detectable: the Mac-side driver polls
   the role files and a missing heartbeat after T seconds is itself an
   instrument-death receipt. **PASS.**
4. **REGIME.** The race moment is the SIGKILL — externally driven by the
   Mac, receipted by the victim's heartbeat gap and the claimer's
   post-kill scan start. The instrument survives its own witness: the
   claimer scan is pure userspace Metal in a separate process, no
   corrupted-heap inheritance (F40 does not apply — the claimer is not
   the chain process). Survivability of the *victim's* process past the
   kill is not required — its death is the event under test. **PASS.**
5. **BOTH SIDES RECEIPTED.** The free side (victim writes landing) is
   receipted by `V-HOLD`'s `done` counter (completed dispatches) and the
   `WRITE1 LIVE` liveness proof. The write side (post-death arrivals) is
   the claimer scan — its liveness is receipted by `C-CONTROL`. Neither
   side has fired post-death on this device yet, so **the first round's
   only job is H1 alone** (drain behavior), with the claimer scan
   armed but the H2 realloc judgment deferred to round 2. **PASS with
   the round-1 scope restriction.**

## 3. Architecture (what exists vs what gets built)

Reuse, receipted working:

- **stalearm** (Terminus op): the self-sustaining marker queue, spin
  calibration, HOLD top-up loop — the victim half, verbatim. Runs as the
  Terminus app plain-launched (pre-chain, userspace-only; the
  `pendingPlanIsUserspaceOnly` gate already allowlists `stalearm`).
- **stalescan** (Terminus op): the claimer scan — residue pass, 0x33
  fill, watch loop. Already allowlisted userspace-only.
- Mac-side driver: kill timing + role-file polling (the existing
  p431/p437 driver pattern).

New build (small, contained):

1. **stalescan v2 additions** (the only Terminus code change):
   - `C-VERDICT post_death_dispatches=` line: classify residue/watch hits
     against the victim's last-heartbeat `done` value, passed in the plan
     JSON (`lastdone`); emit the ambiguity rule of gate 2.
   - `C-SHAPE` line: victim-VA-tracked vs fresh-alloc hit counts, if the
     victim's VA handoff file is present.
   - `C-CONTROL gpu_write_live=` already exists (ctx liveness) — promote
     it to a hard verdict gate in the verdict line.
2. **stalearm v2 addition**: on each `V-HOLD`, also emit the current
   `last_dispatch` boundary so the Mac driver can pass the freshest
   `lastdone` to the claimer plan.

The victim and claimer are separate plain launches of the Terminus app
(no self-spawn — dead per gate 0; no Demo dependency — the claimer needs
Metal-virgin device-create timing, which Terminus-as-claimer provides).

Sequence (one round):

1. Mac pushes `stalearm` plan → Terminus launches, arms, `V-ARMED`, HOLD
   heartbeats appear.
2. Mac watches heartbeats until drain rate is steady (≥3 heartbeats).
3. Mac SIGKILLs Terminus. Victim role file ends (heartbeat gap receipt).
4. Mac immediately pushes the `stalescan` plan → **fresh Terminus launch**
   (the claimer is a new process — no corrupted-heap inheritance, no
   chain, pre-chain userspace-only).
5. Claimer: device-create (`C-CLAIM`, the ep10), residue pass, watch,
   control, verdict.

## 4. Kill criteria and outcome table (recorded in advance)

| Outcome | Receipt | Reading |
|---|---|---|
| Post-death markers above `lastdone` | `C-VERDICT post_death_dispatches>0` | **H1 lands**: GMMU work survived ep11 — the raced translation kept executing. The write-side variant becomes buildable. |
| Zero post-death markers, `C-CONTROL gpu_write_live=1`, all scans completed, ≥3 heartbeats before kill | `C-VERDICT post_death_dispatches=0 ctrl_live=1` | **H1 clean negative** at this geometry: the firmware aborts the victim's queue at task death. GMMU-survival must then be tested at the retype site instead (F46 §6 shape). Not an instrument death — all gates receipted live. |
| Claimer residue hits with dispatch ≤ lastdone | `C-RESIDUE-AMBIG` | Ambiguous (allocator residue); rerun with the ambiguity rule tightened (prefill marker family rotated to a distinct value). |
| No heartbeats / missing control | `INSTRUMENT-DEATH` | No verdict; diagnose before rerun. |
| Watch-phase hit on a residue-clean round | `C-HIT … POST-DEATH-DISPATCH` during watch | Same as row 1 (late drain). |
| H1 landed, then round 2: residue/watch hits in claimer-fresh buffers | `C-SHAPE fresh_alloc_hits>0` | **H2 lands**: backing recycled under in-flight writes — the double-mapping receipt; `alloc_to_first_hit_ms` bounds the realloc interval. |
| H1 landed, H2 zero hits with control live | `C-SHAPE h1=0 h2=0 ctrl=1` | Backing not recycled to the claimer in the window; realloc interval exceeds scan horizon (45s) — rerun with bigger scan budget before concluding. |

**Retirement rule:** the H1-clean-negative row closes only the
*task-death-drain* question. The GMMU-survival question at the ep11 TLBI
then reopens at the retype-site geometry (F46 §6) — that is a new spec,
not a rerun of this one.

## 5. Explicit non-goals (this round)

- No write-side variant, no double-mapping variant, no endpoint-shape
  variant is *attempted* in round 1 — they are only *receipted into*
  if H1/H2 land (the verdict lines above).
- No KRW, no TTBAT polling, no chain boot. The ep10/ep11 slot state is
  inferred from device-create timing and marker arrivals only.
- No exploit code. The marker queue and scan are instrument code; the
  spec stays receipt-driven per campaign discipline.

## 6. Build checklist (Terminus)

- [ ] `stalearm` v2: emit `last_dispatch` in `V-HOLD` heartbeats.
- [ ] `stalescan` v2: `lastdone` plan param; `C-RESIDUE-AMBIG`
      classification; `C-VERDICT` post-death line; `C-SHAPE` line;
      control promoted to a verdict gate.
- [ ] Both ops remain in the userspace-only allowlist (no gate changes).
- [ ] Mac driver: heartbeat watch → kill → claimer plan push
      (parameterized `lastdone`), role-file polling with
      instrument-death timeout.
- [ ] Rebuild + reinstall both apps; receipt `BUILD SUCCEEDED`.

## 7. Honest ledger

- H1's premise — that the victim's queue *can* drain post-death — is the
  p431 open question; a clean negative is a real result (it would mean
  the firmware aborts abandoned queues at task death, narrowing the race
  to the retype-site shape).
- The claimer-as-fresh-launch shape eliminates F40 by construction but
  adds one new assumption: that a fresh Terminus launch can create a
  Metal device while the victim's queue is still draining (no firmware
  serialization of device-create behind the dying queue). If
  `C-CLAIM dev_ms` is anomalously long, that is itself a receipt —
  firmware-serialization evidence, recorded as such.
- The realloc interval bounded by H2 is userspace-visible recycling; the
  kernel-side slot-reuse interval (F46 §3's frame-release CAS) is only
  bracketed by `dev_ms` — the two are related but not identical, and
  the verdict lines keep them separate.
