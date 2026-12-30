# The cursed race — full reconstruction from the b1→b3 patchdiff and the local corpus

**F46 · RECONSTRUCTION-FROM-PUBLIC-PATCH · 2026-12-30 night**
Corpus: `sptm.dec` from 27.0.1-24A446 (SPTM-820.0.22), 27.2.1-24B156
(820.40.24), 27.3.1-24C101 (820.60.12); `dt.dec` all four; the a446-b3
rerun JSON; SlGJNF's fix characterization (cross-checked, two of their
claims corrected by our decode).

This document reconstructs the bug Apple patched in 27.2b3 — the UAT/GMMU
TLBI race — end to end from receipts we hold locally: the mechanism, why
it is exploitable in principle, why it stays open on our device, what the
fix does and does not close, and how the exploitation geometry maps onto
the ctx-pool candidate. It is a reconstruction, not a PoC; no exploit code.

---

## 1. The bug, one paragraph

`sptm_uat_remove_ctx_id` (ep11 — ctx teardown at task death) clears the
TTBAT descriptor pair for the dying context, issues a TLBI-by-ASID, and
publishes a **completed-counter bump after only `dsb oshnxs`** — a
non-synchronizing, NXS-domain barrier that does not order against the
GPU's GMMU TLBI engine. Nothing excludes the GMMU from the window between
the descriptor store pair and the TLBI; nothing confirms the GMMU's
invalidation actually completed before SPTM signals "done." The consumer
of that signal — the frame-release path (`0x…b89a4`) — gates its CAS
rewrite of the TTBAT descriptor (slot reuse) on request==completed
(E5). So the oracle that decides when a descriptor slot may be recycled
is told "the GPU is done" before the GPU is done, on **every** pre-fix
invocation — a structurally broken protocol, not a rare interleaving.

## 2. The race window, instruction level (27.0.1, our image)

```
0x…b7b88  str x10, [x9, #8]     ; clear descriptor (PTE store)
0x…b7b90  str x10, [x9]         ; clear descriptor (PTE store)
0x…b7bb0  dsb oshst             ; store barrier ONLY
0x…b7bd4  ldr x9, [x21, #0x1f8] ; per-CPU cfg
0x…b7bd8  ldrb w9, [x9, #0x1a0] ; uat-enforce-gpu-carveout (0 on d23ap)
0x…b7bdc  tbz w9, #0 → TLBI-by-ASID path
0x…b7c08  sys #0, c9, c1, #2, x8   ; TLBI by ASID
0x…b7c0c  dsb oshnxs            ; NXS completion barrier (non-synchronizing)
0x…b7c30  ldaddb …               ; completed-counter bump, unconditional
```

Between the two `str`s and the TLBI sit only a `dsb oshst`, a flag load,
and a branch. The only mutual exclusion in the function is the per-CPU
state-guard CAS (`casab` at `+0x60`) and the ttbat_lock — neither of
which the GMMU participates in.

## 3. The counter protocol and its premature completion (E4/E5/E9 receipts)

- Per-SID byte pairs at per-CPU `+0x82+sid*2` (request) / `+0x83+sid*2`
  (completed), global pair at `+0x102/+0x103`.
- `remove_ctx_id` bumps request (gated by `issue-gmmu-tlbis-at-retype` =
  **1 on d23ap in every build**) → stores → TLBI → `dsb oshnxs` → bumps
  completed unconditionally.
- The frame-release path (`0x…b89a4`) reads the pair, compares
  request vs completed, and on match CASes the TTBAT descriptor halfword
  (`[x0,#6]` @ `0x…b8b44`) into the released form
  `0x4000|count<<8|completed-low-byte`; on mismatch it writes the
  "wait" state `0xffff8000|request<<8`. The rewritten halfword feeds
  real PA-window logic (io-filter range checker `0x…dfc8c`, window
  walker `0x…e80b4`, the gate at `0x…ecaa4`, retype's invariant check at
  `0x…f9acc`) — C1's safety-relevance answer.
- `sptm_retype`'s own invariant check at `0x…fa33c` compares FTE+6's
  request-count byte against the completed counter and on mismatch only
  bumps telemetry (`+0x17f0/+0x17f8`) — no consumer anywhere in either
  image, the retype is not blocked (E9).

**Net: the completed counter is bumped before the GPU has actually
finished, and the load-bearing consumer (frame release / slot reuse)
trusts it.** The chance-based component of exploitation reduces to
(a) GMMU drain latency vs. an attacker-chosen, indefinitely retryable
delay, and (b) the fill-vs-invalidate ordering property (Ping-2o K6) —
a hardware constant, the same on every attempt.

## 4. The fix (b3 ≡ 27.2.1) and what it closes

The Dekker block inserted in `sptm_uat_remove_ctx_id` after the fast
path (gated by per-CPU `+0x81` = `verify-gmmu-tlbis-at-sync`):

- per-CPU gate byte at `+0x91` (CAS acquire, Dekker flags at peer
  `+0x10/+0x11`, turn counter at `+0x14`, `dmb sy` pairs);
- bounded spin against `cntvctss_el0`, 200,000 ns budget, timeout panic
  (`uat_dekkerlock_lock`);
- optional MMIO TLBI-verification read (`gmmu-tlbi-verification-reg`
  `0x48800d878` bit 4 on the b3 DT) — "Failed to verify TLBI" panic;
- the completed-counter bump moved after the handshake.

The same family wraps `sapt_update_permissions_uat_unmap_sync`,
`sptm_uat_prepare_fw_unmap_continue`, one more map-family function
(`0x…c98fc` / `0x…cad88` in 27.2.1), `sptm_retype`'s inlined
`perform_gmmu_tlbi_if_needed`, and `sapt_set_permissions(B)`. The fix
adds **zero SAPT mutation to the ep paths** (F45 §6) — it is purely an
ordering/exclusion/verification fix, which is Apple's own receipt that
the bug was TLBI ordering.

Scale (SlGJNF-reported, our decode confirms the +0x1A8 growth per
mutation function, read-only accessor unchanged): +24 `dmb ish`-class
full barriers, +3,320 B text, the three translation-mutation functions
each grew ~0x1A8, `uat_state_get_root_table_paddr` grew by exactly zero —
the guard is placed where translations change, not where they are read.

## 5. Why the race is still open on our device (d23ap) — the DT disarm

Per-CPU `+0x81` is zero-initialized on missing DT property (explicit
`strb wzr` in the init parser, `0x…cc240` in the fixed image). The d23ap
DT:

- `verify-gmmu-tlbis-at-sync`: **absent in 27.0.1, b1, 27.2.1, 27.3.1**;
  present (=1) only in b3's DT — Apple tested the fix on this device in
  beta and shipped it disarmed.
- `gmmu-tlbi-verification-reg`/`-bit`: same beta-only pattern.
- `issue-gmmu-tlbis-at-retype` = 1 in **every** build (the request-counter
  arming is on).
- `uat-enforce-gpu-carveout` = 0 → the TLBI-by-ASID fast path.

27.3.1 (current signed, SPTM-820.60.12) still has the Dekker code
compiled in and still lacks the arming property. **The fixed function
takes the `tbz` skip on every invocation on our device: the race window
of §2 runs on current builds.**

## 6. The second site: `sptm_retype`'s inlined `perform_gmmu_tlbi_if_needed`

The only other TLBI-class `sys` site in the image (`0x…fa41c`, inside
`sptm_retype` `0x…f988c`). Same fire-and-forget shape pre-fix: per-SID
`ldaddb` in-flight counters, `dsb oshst`, TLBI-by-ASID, `dsb oshnxs`,
counter decrement, no GPU acknowledgment. SAPT mutation happens
**before** this TLBI inside retype (`0x…f9dbc–0x…f9e48`: permission-class
callback, PAI CAS, sync broadcast encodings) — there is no SAPT-lag
window inside retype. Fixed in 27.2.1 with the same Dekker family.

This explains AzozzALFiras's 93.75%-trigger/0-64-stale result at the
instruction level: their test raced the retype path, where SAPT revocation
precedes the TLBI — a stale GPU access passing the TLB in that window
still fails SAPT (`AccessRevoked`). The SAPT-permissive interval is
**ctx-teardown → retype**, not inside retype.

## 7. New receipt: no shared lock bounds the permissive interval

The open question from binary-verification §8 — whether `remove_ctx_id`
and `sptm_retype` run under a shared lock — is settled by the entry
decodes (this session, `sapt25/26.py`):

- `sptm_uat_remove_ctx_id` acquires the **per-CPU state-guard CAS**
  (`casab` on per-CPU `+0x60`, `0x…b7b38`) plus the ttbat_lock.
- `sptm_retype` acquires a **per-FTE CAS** (`casah w8, w9, [x19]` at
  `0x…f9958`, the frame-table entry of the target PA) — a different,
  unrelated lock.

**No shared lock exists between ctx teardown and retype.** The
ctx-teardown→retype interval — exactly the interval where SAPT is
permissive (§6) and the completed counter has already been prematurely
bumped (§3) — is unserialized by construction. A retype of a page whose
dying-context translation is still GMMU-resident can interleave freely
with the teardown path. This is the static green light the §8 question
was waiting on; the remaining unknowns are exactly the two on-device
ones (GMMU re-walk behavior, the real realloc interval).

## 8. Exploitation geometry — mapping onto the ctx-pool candidate (F36/F34)

The natural attacker shape is the ep11→ep10 ctx-pool cycle already
receipted (F34/F36):

1. **A dies** → ep11 `remove_ctx_id` clears A's TTBAT descriptor pair,
   TLBIs by ASID, prematurely publishes completed. A's GMMU
   translation for its mapped buffers may survive the TLBI (the race).
2. **The interval is unserialized** (§7) — a retype of A's physical
   pages can begin before A's GMMU translation is actually dead. SAPT
   is still permissive for A's frames (§6: no SAPT change anywhere in
   the teardown; the ep paths never touch SAPT — F45 §2).
3. **B's first Metal use** → ep10 `set_ctx_id` installs a new root in
   the same TTBAT slot (slot churn receipted live, p429/p430; the claim
   scan picks the lowest free ID — F34(b)). The ep10 seam is the
   confused-deputy shape receipted in F36: nothing binds the state
   object to the calling client, ownership validation exists only on
   the release side, and the d0/d1 store pair remains torn
   (single `dmb osh`, no TLBI/Dekker/counter) through 27.3.1.
4. **The stale translation is consumable**: if A's GMMU entries survive
   the ep11 TLBI, B's legitimately-resident work at colliding VAs
   reads/writes through them. SAPT does not interpose (F45: PA-keyed,
   no ctx dimension, no mutation in the cycle). The frame-release
   oracle has already said "done" (§3), so descriptor reuse races
   freely.

Every kill receipt that closed the neighboring families is absent on
this path: F25 (nothing of B's pins A's frames), F29a (B's buffers are
properly bound), F29c (no SAPT mutation anywhere in the cycle — now
binary-confirmed in both 27.0.1 and 27.2.1), F23/F24 (different writer:
the new ctx's writes), F28 (corpus never varied ctx identity).

What the reconstruction does **not** supply: the on-device receipt that
a GMMU translation actually survives the ep11 TLBI on T8150 silicon
(Ping-2o K6 fill-vs-invalidate ordering, device-INCONCLUSIVE on t8140),
and the true realloc interval. These are exactly the two the closed
mid-chain experiment (F38–F40) was designed to measure; with that
instrument shape dead, they need either the static-free post-bypass
primitive or a fresh instrument design (parked; see meeting §12).

## 9. Honest ledger

- Race window, fix semantics, DT disarm, premature-completion core,
  SAPT re-audit, lock analysis: **[VERIFIED-disasm]**, our own decode,
  both builds, addresses cited.
- AzozzALFiras's 0/64: **explained** (retype-path SAPT ordering), not
  reproduced by us.
- SlGJNF corrections standing: 27.0.1 ships 820.0.22 not 820.40.18
  (F12); the spin budget is 200,000 ns not 15,680 ticks (D1). Their
  fix characterization otherwise matches our decode everywhere we
  checked.
- The bug's reachability from an unprivileged context (which in-kernel
  path drives the vulnerable ep11/retype interleaving with attacker
  control of timing) remains the chain's open half — the AGX
  user-client surface is excluded (SlGJNF negative result); our
  ctx-pool candidate is the leading shape but its trigger placement
  is unproven on-device.
- No exploit code exists in this workspace; per campaign discipline,
  none until the reconstruction is fully receipted.

## Receipt index

| Receipt | Source |
|---|---|
| Race window, 27.0.1 | binary-verification §2; this doc §2 |
| Fix block, b3 ≡ 27.2.1 | binary-verification §3 |
| DT disarm table, four builds | binary-verification §4–5 |
| 27.3.1 still disarmed | binary-verification §5 |
| Counter protocol, E4/E5/E9/C1 | binary-verification §6.1 |
| Second TLBI site = retype | binary-verification §6 |
| AzozzALFiras 0/64 explained | binary-verification §6; this doc §6 |
| SAPT re-audit (PA-keying, ep blindness, soft guards) | F45, `sapt-reaudit-2026-12-30.md` |
| No shared lock (this session) | this doc §7, `sapt25/26.py` entry decodes |
| ep10 seam, torn pair, slot churn | F36, F34, p429/p430 |
