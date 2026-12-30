# ep10 SET_CTX_ID — instruction-level analysis (T8150, 27.0.1 + 27.3.1)

Research date: 2026-12-30. Method: fresh CDN range-fetch + LZFSE decode +
capstone disassembly on this machine (corpus rebuilt at
`/tmp/opencode/sptm-corpus/{27.0.1-24A446,27.3.1-24C101}/`; the previous
session's corpus was on a different machine). Every address below was
re-derived from the fresh decodes this session. Status tags per repo
convention. **No exploit code; no device experiments.**

This closes critical-path item 3 (master doc §9) and upgrades F11 from
[CORPUS] to [VERIFIED].

---

## 1. Summary of finding

**`sptm_uat_set_ctx_id` (ep10) installs TTBAT descriptor entries with no
GMMU TLBI, no Dekker handshake, no verification, and no SAPT mutation —
in both the pre-fix image (27.0.1, `SPTM-820.0.22`) and the current signed
image (27.3.1, `SPTM-820.60.12`).** The ADAM corollary (F11's "context-pool
path performs no GMMU invalidation") is confirmed at the instruction level
on T8150: the reallocation path `REMOVE_CTX_ID → SET_CTX_ID` leaves the
GPU entirely unsynchronized at the SET step; safety depends wholly on the
REMOVE step's fire-and-forget TLBI — the same broken oracle (F4) — having
actually completed.

The 27.2 fix family (Dekker + MMIO verify) was applied to ep11
(`remove_ctx_id`) and the retype site, but **never to ep10** — confirmed in
the current signed 27.3.1 image, where the fixed `remove_ctx_id` carries
the (DT-disarmed) Dekker block and `set_ctx_id` still has none.

## 2. `sptm_uat_set_ctx_id` in 27.0.1 — full shape `[VERIFIED]`

Entry `0xfffffff0270b80e4` (`pacibsp`; next entry `0x…b8460`). Located via
string anchor `sptm_uat_set_ctx_id` @ `0xfffffff027005882` → assert-refs at
`0x…b82e4`/`0x…b834c`/`0x…b83ac`/`0x…b8444` → walk-back to `pacibsp`.

```
0x…b8104  bl 0x…cc6a8           ; state-object resolve (same helper as ep11)
0x…b8108  and w8, w19, #0xffff   ; ctx arg
0x…b810c  cmp w8, #0x40
0x…b8110  b.hs panic             ; ctx >= 0x40 rejected
0x…b8114  ldrh w8, [x0, #0x18]
0x…b811c  cmp x8, x9 (0xffff)
0x…b8120  b.ne panic             ; state->context_id must be 0xFFFF (slot free)
0x…b812c–b815c  mrs s3_6_c15_c11_1 ; per-CPU state; +0x60 guard CAS acquire
0x…b8160  strh w19, [x0, #0x18]  ; state->context_id = ctx
0x…b8164–b8170  ldr x10,[cfg,#0x78] ; TTBAT base; x11 = base + ctx*16
0x…b8174  ldp x12, x14, [x11]    ; read both descriptor slots
0x…b817c  tbnz w15, #0 → panic   ; occupied-slot check (either halfword valid bit)
0x…b8190–b81b8  mode/PAI fetch path (state+8/…, cmp #1 …) — resolve PT root paddr
0x…b81bc  and x12, x14, #0x3ffffffc000   ; paddr mask
0x…b81c0  lsl x14, x9, #0x30
0x…b81c4  bfi x12, x9, #0x30, #0xf      ; ctx into bits 48–62
0x…b81c8  orr x12, x12, #1              ; valid bit
0x…b81d0  and x13, x13, #0x3ffffffc000  ; second slot from cfg+0x10 root
0x…b81d4  orr x13, x14, x13
0x…b81d8  orr x13, x13, #1
0x…b81dc  str x12, [x11]                ; TTBAT[ctx*16 + 0] = descriptor 0
0x…b81e0  add x9, x10, x9, lsl #4
0x…b81e4  str x13, [x9, #8]            ; TTBAT[ctx*16 + 8] = descriptor 1
0x…b81e8  dmb osh                       ; release barrier — CPU domain only
0x…b81ec–b8220  guard release (caslb)   ; no TLBI, no counter, nothing GPU-side
0x…b8238–b826c  epilogue / assert paths (panic formatters 0x…10511c/0x…1050dc)
```

Sync-class instruction census over the whole function:
**`dmb osh` @ `0x…b81e8` is the only barrier.** No `sys` of any kind, no
counter bump, no `+0x80`/`+0x81` flag reads, no PAI/SAPT access.

## 3. Descriptor format `[VERIFIED]`

Both stored descriptors: `(phys_root & 0x3FFFFFFC000) | ((ctx & 0x7FFF) << 48) | 1`
— matching the rowanwang67 A15 ep10 model exactly (their claim, now
T8150-verified). Two slots per ctx (`[base+ctx*16]`, `[base+ctx*16+8]`),
same pair shape ep11 clears.

## 4. 27.3.1 (current signed) — ep10 still ungated `[VERIFIED]`

Fresh range-fetch of `24C101` SPTM (`SPTM-820.60.12|2026-11-14`,
1,327,136 B; DT re-checked: `verify-gmmu-tlbis-at-sync` still absent,
`issue-gmmu-tlbis-at-retype`=1, `uat-enforce-gpu-carveout`=0).

- `set_ctx_id` entry `0xfffffff0270c82a4`, size 0x37c (assert-refs at
  `0x…c84a4`/`0x…c850c`/`0x…c856c`/`0x…c8604`. **[CORRECTED 2026-12-30
  night: the size here was first recorded as 0x17c — a transcription
  error; re-measured 0x37c in 27.2.1 AND 27.3.1 AND 27.0.1, all three
  builds, string-anchored (`sptm_uat_set_ctx_id`/
  `validate_uat_context_id`), F47 §2. The 0x37c figure matters: it is
  the exact "unchanged accessor" size the public SlGJNF table pairs with
  b1's `0x…b8100` — their row is ep10 itself, misidentified; the torn
  pair survives the fix byte-for-byte.]**) Sync-class census:
  `casab` guard @ `0x…c8314`, **`dmb osh` @ `0x…c83a8` — the only
  barrier** — guard `caslb` releases. No TLBI, no Dekker, no `+0x81` gate
  read, no counter participation.
- `remove_ctx_id` in the same image: entry `0xfffffff0270c7acc`, and the
  TLBI path now carries `dsb sy` pairs (`0x…c7c50`, `0x…c7c80`) — the
  Dekker-block region — plus `sys #0,c9,c1,#2` @ `0x…c7c24` and
  `dsb oshnxs` @ `0x…c7c28`. The fix is present here but DT-disarmed
  (F3 unchanged in this build; the `+0x81` read sits on the entry path
  and branch-skips the block on this device).

**So on current signed firmware: ep11 got the (disarmed) fix, ep10 got
nothing — and ep10 is the step that hands a freed context ID's TTBAT
slot to a new client.**

## 5. Security consequence `[VERIFIED shape; exploitability HYPOTHESIS/OPEN]`

The context-pool lifecycle:

1. Client A tears down → ep11 `REMOVE_CTX_ID` clears A's TTBAT
   descriptors, issues fire-and-forget TLBI-by-ASID, publishes premature
   "completed" (F4).
2. The freed ctx_id returns to the pool; a new client B may take it.
3. ep10 `SET_CTX_ID` installs B's descriptors into the **same TTBAT slot**
   — with no GMMU-side synchronization of any kind.

If the GPU still holds (or has in flight) translations under A's
context/ASID when step 3 lands, the GMMU's view of that ctx slot changes
underneath it. What the GPU does next is a hardware/RTK-firmware question
(`[OPEN]`): whether a stale translation under the old ASID can survive
into accesses attributed to the new descriptor — and crucially, **no
SAPT mutation occurs anywhere in this path**, so whatever window exists
here is not closed by the retype-side SAPT wall (F6/F7's retype-path
analysis does not protect this path; the ctx-pool path never retypes).

Relationship to the TLBI race (F1/F4): same broken-oracle root cause,
different surface. The retype path was tested by AzozzALFiras (0/64,
SAPT-revoked-first, F6 explains). The ctx-teardown path is untested on
any device. The ctx-pool path (this doc) is a *third* surface: no TLBI
at all at the critical step, no SAPT involvement at any step.

## 6. What this changes in the findings register

- **F11 upgraded [CORPUS] → [VERIFIED]** (instruction-level, T8150,
  both 27.0.1 and current signed 27.3.1).
- The master doc's Stage 4 prerequisite question ("which physical range
  can be left stale AND retyped into a victim") gains a sibling that
  needs no retype at all: **which victim is reachable through a stale
  ctx-slot translation at reallocation time**. `[OPEN]`
- The "DART-side analogue" (F10) and this finding are now the two
  SAPT-free surfaces; both need only trigger engineering, not a SAPT
  ordering property.

## 6a. Kernel-side IOUAT caller analysis (2026-12-30, 24A446 kernelcache) `[VERIFIED]`

Fresh decode of the 27.0.1 kernelcache (`com.apple.kernel` nested image,
stripped; located via `IOUnifiedAddressTranslator.cpp` assert strings).
All addresses unslid kernelcache VAs.

### The CTXID ioctl pair

- **`IOUAT::setClientContextID`** @ `0xfffffe000b425440` (line 728):
  debug receipt → **`commitUnmaps()`** (`0x…b424554`) → object lock
  (`casa`) → `pmap_iommu_ioctl_internal(sel=0xBEE0,
  UAT_PPL_IOCTL_SET_CONTEXT_ID)` → unlock.
- **`IOUAT::removeClientContextID`** @ `0xfffffe000b425580` (line 749):
  same shape, **also drains the unmap queue first** (`commitUnmaps` at
  `0x…b4255c8`), then `sel=0xBEE1` (`UAT_PPL_IOCTL_REMOVE_CONTEXT_ID`).
- Both are IOKit-vtable-dispatched (no direct BL callers); the ioctl
  lands in `pmap_iommu_ioctl_internal` (`0x…ada3cec`, a PPL trampoline —
  `blraa` into PPL space with `x17=0xfc0b`).
- The **death path is asymmetric**: `IOUAT::taskDied` @ `0xfffffe000b42438c`
  (line 792; receipts "The task that owns IOUAT object %p has died")
  calls `commitUnmaps()` then ioctl **`0xBEE2`
  (`UAT_PPL_IOCTL_FREE_ALL_PAGE_TABLES`)** — and **never
  `removeClientContextID`**. (Correction from an earlier read of this
  function: the `0xBEE2` error receipt says "failed to free all page
  tables on task death", confirming the selector's identity.)

### Consequence: the death path is a trigger of its own `[VERIFIED shape]`

> **[CORRECTED 2026-12-30, deathpath on-device run]**: The "user-reachable
> SPTM panic" consequence below was **refuted on hardware** (experiment
> dp30-2, receipts in `/tmp/opencode/terminus-docs/dp-receipt4.txt`):
> Terminus armed a live Metal context (GPU write receipted LIVE), wrote
> `deathpath-arm.txt`, then self-SIGKILLed with an in-flight command buffer
> and no Metal teardown. **No panic, no reboot, no new panic log** — the
> death path absorbed the live context cleanly. The assert's *static* shape
> is unchanged (the `context_id == 0xFFFF` check is real in the binary).
> **The "proves the ordering is load-bearing" corollary is dead**;
> the F11 realloc window statement survives on its own static evidence.
> The device experiment is now part of the ep11/ep10 on-device evidence
> ledger — the first on-device probe of this protocol to date.
>
> **[RESOLVED 2026-12-30, kernel-side trace (same session)]**: The mystery
> of *why* dp30-2 passed is now traced end-to-end. The real kernel-side PPL
> ioctl dispatcher is `pmap_iommu_ioctl` @ `0xfffffe000adc8d88` (not the
> thin trampoline at `0x…ada3cec` — that is a 4-instruction PPL shim that
> funnels into it). It magic-checks wrapper objects (`0x1_0004_BEE5…`),
> and dispatches **six** selectors, BEE0–BEE5 (BEE4/BEE5 were previously
> unknown to this doc; BEE0=SET_CTX, BEE1=REMOVE_CTX, BEE2=FREE_ALL_PAGE_
> TABLES, BEE3=TOTAL_PT_MEM-style getter, BEE4/BEE5 = fw-unmap begin/
> continue pair per handler shape). Key structural discovery: **each
> kernel-side PPL-call wrapper embeds the SPTM mailbox endpoint number in
> `x16`** (`mov x16, #N; movk x16, #7, lsl #32`), so any call site's SPTM
> endpoint is readable from one constant. Cross-validated: the BEE1
> wrapper `0x…b47d7b0` carries `x16 = 0xB` = ep11 REMOVE_CTX_ID ✓; wrapper
> `0x…b47d530` carries `x16 = 1` = **ep1 DESTROY_STATE**; wrappers
> `0x…b47d670/0x…b47d6b0` carry ep6/ep7 = PREPARE_FW_UNMAP_BEGIN/CONTINUE
> (matches the SPTM endpoint-name ordering exactly). **The BEE2
> (task-death) handler @ `0x…adc9174` calls ep1 `sptm_uat_destroy_state`
> via `0x…b47d530` on the dying task's PPL state object** — so destroy_state
> *did* run in dp30-2 and its assert **passed**, meaning the dying app's
> state object carried `context_id == 0xFFFF`: **no CTXID was ever set on
> the app's own state object**. `commitUnmaps` @ `0x…b424554` is a pure
> unmap-queue drain (full disassembly: unmap-list CAS locking, PPL unmap
> batches, no ctx ioctl anywhere), ruling out the queue-drain candidate.
> Combined with the kernel strings `UAT SHARED_MODE_TTBR1` /
> `uat_shared_mode_global_data` / "Unable to allocate the *firmware* IOUAT
> object" (a driver-owned shared object, distinct from per-client state
> objects), the picture is: **TTBAT CTXID is set on driver-owned
> (firmware/shared-mode) IOUAT state objects, not per-app state objects.**
> dp30-2's app died with a *live Metal context* but its own PPL state
> never carried a ctx, so the assert was vacuously satisfied. Implication
> for the chain: **app-level Metal queue churn does NOT drive ep10/ep11
> cycles** — the realloc-race trigger must come from the driver-owned
> firmware/shared object lifecycle (e.g. AGX fw context teardown at the
> driver level: `gpushare-churn`-style MTLCommandQueue create/destroy
> churns the *driver's* fw context, not the app's), which is consistent
> with the F15 result (no software self-heal) and with p426's
> `canary_hits=0` under app-level pressure.

`sptm_uat_destroy_state` @ `0xfffffff0270bae54` (SPTM image, entry via
the `sptm_uat_destroy_state` string assert-refs at `0x…bb118`/`0x…bb180`)
**asserts `state->context_id == 0xFFFF`** before freeing the state:
`ldrh w8,[x19,#0x18]; cmp x8,0xffff; b.ne` → assert-cluster panic
(`uat.c`, assert string `state_object->context_id`, line `0x7f1`=2033).
If the dying client had a ctx still allocated and nobody ran the explicit
remove first, **SPTM panics the device**. Two implications:

1. **Ctx release happens only through the explicit client-driven
   REMOVE_CTX_ID path** (the fire-and-forget TLBI path, F1/F4) — there is
   no alternate death-time release. The F11 realloc window is therefore
   exactly `ep11 remove` → (pool) → `ep10 set`, as hypothesized.
   *[This paragraph's "no alternate death-time release" claim is
   contradicted by the dp30-2 device run — see correction above. The
   realloc-window consequence for F11 stands on the ep10/ep11 static
   evidence alone.]*
2. A user process that dies with its GPU context still holding a live
   ctx (e.g. killed between Metal context creation and normal teardown)
   forces the destroy-state assert — a **user-reachable SPTM panic**, a
   denial-of-service receipt of the protocol gap (not an infosec
   primitive, but a clean negative control for on-device work: it
   proves the remove-before-destroy ordering is load-bearing).
   *[REFUTED by dp30-2 — see correction above. Kept for the record.]*

### Ctx-slot reallocation ordering (kernel side)

`commitUnmaps` drains the deferred-unmap queue before the ioctl in all
three CTXID paths (set, remove, taskDied), so the kernel-side queue is
never stale across the ioctl. The SPTM-side sync gap is the whole story:
ep10 (set) does nothing GMMU-side, ep11 (remove) has the broken
fire-and-forget oracle. The kernel glue cannot close what SPTM leaves
open.

Open sub-questions: exact SPTM-side dispatch target of `0xBEE2`
(computed jump in PPL glue; `[OPEN]`), and whether the destroy-state
assert at line 2033 is reachable from any path where ctx was never
allocated (probably not: `init_state` starts ctx at 0xFFFF).

## 7. Open questions this doc does not answer

- Whether the GPU/RTK ever re-walks the TTBAT slot on ordinary misses,
  or only at context-switch — i.e., what the practical lifetime of the
  stale translation is. **Partially answered 2026-12-30 (F15,
  [`rtk-gmmu-decode.md`](rtk-gmmu-decode.md))**: all three RTK GL2
  personalities contain zero GMMU-invalidation encodings — RTK cannot
  self-heal the window in software; SPTM's TLBI is the only invalidation
  path. Whether the GMMU hardware re-walks TTBAT on ordinary misses
  remains [OPEN] (firmware cannot answer it).
- ~~Whether XNU's context-ID allocator reuses IDs immediately (LIFO) or
  defers~~ → **answered 2026-12-30 (§6a)**: there is no XNU-side
  allocator at all — the ctx is an SPTM-side slot keyed by the IOUAT
  state object; release happens only via the explicit REMOVE_CTX_ID
  ioctl. ~~The death path panics if that was skipped~~ → **[CORRECTED
  2026-12-30, §6 resolution]**: the death path *does* call ep1
  destroy_state (traced), and dp30-2 proved it absorbs a live ctx
  without panic because the CTXID lives on driver-owned fw/shared
  objects, not the app's state (F17). The realloc interval is therefore
  governed by the SPTM mailbox round-trip and driver teardown order,
  not by a kernel allocator policy.
- ~~Whether XNU's context-ID allocator reuses IDs immediately (LIFO) or
  defers — kernelcache.dec is on disk; the IOUAT/AGX allocator path is
  the next static target.~~ → **superseded** (duplicate of the bullet
  above; its premise was refuted by dp30-2 + the F17 kernel-side trace).
- Whether `SET_CTX_ID`'s occupied-slot panic (either-halfword valid-bit
  check at `0x…b817c`) can be reached in practice when ep11 has cleared
  the slot — i.e., whether the CAS-guard ordering guarantees the clear
  is visible. (The `dmb osh` at `0x…b81e8` publishes ep10's writes; the
  ep11 clear is a plain `str` pair + `dsb oshst` — cross-function
  visibility is per-CPU-guard serialized, so likely yes, but unproven.)
- On-device: the reallocation interval, and what the GPU does with a
  TTBAT slot whose descriptors change while translations are live.
  Same class of decisive experiment as Stage 3, but with a different
  trigger placement (reallocation, not retype). Note the on-device
  experiments to date (dp30-2, p426, p427 — §6/§7 and F16/F19) all
  produced clean negatives under app-level pressure; per F17 the
  trigger must drive the *driver-owned fw-context lifecycle*, which
  p427's queue-churn arm approximated (97,836 teardown cycles) without
  producing a stale receipt.

## 7b. Live TTBAT cartography (p428, 2026-12-30) `[VERIFIED]`

With the `kern.sptm.event_counters.*` channel dead (F18), the direct read
is the only observability route — and it works. Kernel-side anchor: the
IOUAT init function (`0x…b4231a0`, 24A446 kernelcache) stores the KVAs of
the four SPTM gfx regions into kernel globals at init:

| global (unslid) | region |
|---|---|
| `0xfffffe000b80ec38` | ASC carveout (`gfx-shared-region-base`) |
| `0xfffffe000b80ec40` | TTBR1 shared L2 table (`gfx-shared-l2-region-base`) |
| `0xfffffe000b80ec48` | **TTBAT** (`gpu-region-base`) |
| `0xfffffe000b80ec50` | GPU handoff region (`gfx-handoff-base`) |

Also receipted at init: `0xfffffe000b8b2aa0` ← firmware IOUAT object
(the F17 ctx-carrying driver-owned object; its ctor calls
`0x…b42397c` and stores the result at `[b8b2aa0]` when the shared-mode
flag `[b8b2a80]` is 0).

On-device (p428, iPhone Air 27.0.1, 2026-12-30 14:40): all four globals
readable (rc=0). Regions land at `0xfffffe7511098000` /
`0xfffffe7511118000` / **`0xfffffe751111c000`** / `0xfffffe7511120000` —
0x4000 apart, matching the init-time region sizes (`w3=0x4000` at both
TTBAT and handoff allocs).

**TTBAT census (idle device)**: 10/64 slots nonzero, 9 with valid
descriptor pairs:

- Format confirmed live: `(root & 0x3FFFFFFC000) | (ctx << 48) | 1`
  (ep10 §3), valid bit 0, ctx field bits 48–62 — every valid slot's ctx
  field equals its slot index.
- Roots cluster in the `0x100–0x102` GB PA range; the two descriptors
  per ctx are 0x4000 apart (TTBR0/TTBR1 page-table roots of the ctx's
  GPU address space).
- **Slot 8 anomaly**: `d0=0x000000000226c000`, `d1=0x0000000036870000`,
  valid bits clear but nonzero — PA-shaped residue without descriptor
  encoding. Either a freed slot whose ep11 clear only zeroed the valid
  bits (plain `str` pair + `dsb oshst`, per the ep10 analysis — does NOT
  zero the whole qword), or a mid-lifecycle catch. The first shape would
  be race-forensics gold: it receipts *how* ep11 leaves a slot after
  teardown.
- The fw IOUAT chain walk stopped at hop 1: `[b8b2aa0]` read
  `0xf5fffe2416201900` — not a plain KVA (PAC-signed or packed value).
  A different anchor is needed for the state-object ctx read; the TTBAT
  census already answers the occupancy question without it.

**Open**: which of the 9 live slots belong to the driver's fw/shared
contexts vs. per-app clients (F17 predicts all 9 are driver/system-owned
at idle — no app holds a ctx), and what slot-8's residue actually is.
~~Both are directly answerable by the p429 snapshot-diff experiment.~~
→ **Answered 2026-12-30 (§7c, F21/F22)**: the residue is ep11's masked
clear preserving root bits [1:31]; and app-level Metal *does* occupy a
slot (refuting the F17 prediction).

## 7c. The ctx lifecycle bracket (p429/p430, 2026-12-30) `[VERIFIED]`

p429 (ttbatmap → 20k-iter deposit → ttbatmap) and p430 (SIGKILL the
app, relaunch, ttbatmap) bracket a complete app-ctx lifecycle on slot 8:

| run | time | slot 8 d0 | state |
|---|---|---|---|
| p429 pre | 15:11:40.854 | `0x0` | empty (fresh boot) |
| p429 post | 15:12:41.2 | `0x00080100e7e54001` | **valid — SET by the deposit op's own Metal ctx** (bracket: SET landed between 15:11:40.854 and 15:11:40.894, ~40ms, at device-ctx creation) |
| p430 (post-SIGKILL) | 15:19:46.795 | `0x00000000e7e54000` | **freed — ep11 masked clear; root low bits preserved as residue** |

Facts receipted:

1. **App-level Metal drives ep10.** The deposit op's
   `MTLCreateSystemDefaultDevice` context SET slot 8 (exact ep10 §3
   encoding; root `0x0100e7e54000` in the same ~1.1TB PA range as
   system slots). **Refutes F17's interpretation in its strong form**
   ("app-level Metal churn never drives ep10/ep11 cycles") — the
   correct statement is narrower: *queue* churn is not the ep11
   trigger; device/ctx teardown is.
2. **97,667 MTLCommandQueue create/destroy cycles did not free the
   slot** — MTLCommandQueue lifetime ≠ ctx lifetime.
3. **ep11's clear is a masked write** (`0x00000000FFFFFFFE`, root bits
   [1:31] preserved — see the 27.0.1 disasm: `mov w10,#-2` → `dup
   v1.2d,x10` → `and` on both descriptors). The p430 residue is the
   arithmetic-exact result. p428's slot-8 anomaly
   (`0x0226c000`/`0x36870000`) is the same signature from a pre-boot
   ctx. **The earlier "plain `str` pair" reading of the clear
   (master doc F1 window, §6a above) is corrected: the stores are
   plain, but the value is masked, not zero.**
4. **dp30-2 fully resolved**: ep11's tail (`0x…b7c50–c54`) executes
   `mov w8,#0xffff; strh w8,[state,#0x18]` — **ep11 itself resets
   `state->context_id = 0xFFFF`** before returning. At task death the
   AGX close path ran ep11 first (p430 residue proves ep11 ran on the
   dying app's ctx), then the BEE2 handler's ep1 `destroy_state` saw
   `context_id == 0xFFFF` and its assert passed vacuously. **The F17
   claim "the app's state never carried a CTXID" is refuted — the app
   carried ctx 8; ep11 ran first and reset the field.** The F17
   *mechanism* trace (BEE2→ep1, commitUnmaps purity, x16 endpoint
   naming) stands unchanged.

**Race-relevant consequences**:

- The ep10→ep11→ep10 realloc cycle the chain needs **is real and
  app-reachable**: an app ctx occupies slot 8 at device creation and
  frees it at death. The chain's Stage 2 trigger can be exactly "create
  a Metal device, let it die" — no driver-internal lifecycle needed.
- A freed slot's residue fingerprints the prior ctx's root (low 32
  bits) — post-race forensics can confirm ep11 ran and which root was
  displaced, from residue alone.
- The 64-slot table is mostly idle (8–10 occupied at any time): slot
  reuse is *not* forced by pressure — the racing allocator will hand
  the freed slot to the next device creation, which an app can drive
  directly.


## 7a. On-device experiment record (2026-12-30) `[VERIFIED receipts]`

Three on-device runs on the stock iPhone Air (iPhone18,4, 27.0.1 24A446),
via Terminus KRW. Receipts: `/tmp/opencode/terminus-docs/`
(dp-receipt4.txt, krw-probe.txt / p427-krw-probe.txt).

| Run | Shape | Result |
|---|---|---|
| dp30-2 | Live Metal ctx + in-flight command buffer, then self-SIGKILL (task death path) | GPU write LIVE pre-kill; **no panic, no reboot, no crash log** — refutes the "death with live ctx reaches the destroy_state assert" corollary (F16), resolved by the F17 trace: the app's state never carried a CTXID |
| p426 | Full 0x4c000 cart pre (29 min) + 20k-iter deposit + cart post | `canary_hits=0`, but **self-verification lost**: the cart-pre burned the 30-min bulk-session bound, cart-post FAIL rc=-4; SPTM-side counters unreadable all run |
| p427 | Compact 32KB carts pre/post + same 20k-iter deposit (97,836 queue teardowns, fails=0, ~100k GPU writes, 319,872 pins, 19,956 VA reuses) | **Self-verified negative**: `canary_hits=0` AND pre/post carts cell-for-cell identical (41 nonzero cells, zero diffs); `kern.sptm.event_counters.UAT_UNMAP_*` all return **ENOENT** (F18 — telemetry sysctls not registered on stock hardware); bulktest op redundant (the JB chain already holds the bulk session open on the plain-launch path) |

Interpretation: app-level Metal pressure (even at ~98k driver-side
fw-context teardowns) does not surface the race through this canary
shape on a stock device. The decisive unknowns — a single stale GPU
access, and the realloc interval under a *true* ep10/ep11 cycle —
remain unobserved; per F17, any future on-device trigger must act on
the driver-owned fw/shared IOUAT object lifecycle directly rather
than app-level queue churn. (p428's live TTBAT read — §7b — now provides
the observability channel those triggers were missing.)

## 7d. The in-flight stale-translation attempt (p431, 2026-12-30) `[VERIFIED negative]`

The decisive live experiment F21/F22 set up: does a dead ctx's queued GPU
work keep writing through its GMMU translations after ep11 frees the slot
and the pages recycle to a new ctx?

**Design.** Two new Terminus probe ops (userspace-only, run pre-chain):

- `stalearm` (victim): Metal ctx + 64MB of shared buffers (4096 pages),
  liveness-proven GPU write, then a **self-sustaining marker queue** —
  every dispatch writes `0xA5A50000 | (page & 0xFFFF)` to one page then
  burns ~5ms in an atomic-RMW spin *on that page* (translation stays hot);
  the HOLD heartbeat measures the real drain rate (~1700 dispatches/s)
  and tops the queue up to ~20s of pending work, so the SIGKILL always
  lands mid-queue.
- `stalescan` (claimer): fresh Metal ctx (ep10 claims the freed slot per
  F21), then 3 rounds × 192MB of `0x33`-filled buffers — sweeping the
  victim's just-freed physical pages — scanned 177×/round for the
  victim's markers, plus a GPU-write control to prove the claimer's own
  ctx is live.

**Engineering receipts worth keeping** (three calibration defects, all
fixed and receipted on-device):

1. A 60s queue of tiny dispatches is **17.6M encoders** — CPU encode is
   ~30µs/dispatch vs 3.4µs GPU execute. The first design wedged CPU-side
   and never committed.
2. The first spin kernel's plain stores were **dead-store-eliminated by
   the shader compiler** (CAL receipted 4M spins in 0.31ms — impossible;
   the real atomic spin measures 342–372ms for the same count).
3. Cold-GPU calibration underestimates the drain rate ~8–10× (clocks ramp
   once the chain starts). The self-sustaining queue makes the timing
   clock-proof — pending work is *measured*, not estimated.

**Run.** Victim armed 16:56:35 (12,032 dispatches committed, ~10.3k
pending at all times), **SIGKILL at 16:57:55 mid-queue**, claimer
launched 16:58:04 — 9s post-death, device created and 192MB allocated
within seconds of that.

**RESULT: `total_hits=0` over 576MB × 3 rounds; claimer control LIVE.**
`verdict=no-stale-write-observed`.

**Reading.** In the ep11-death → free → recycle → ep10-claim window, the
dead ctx's ~10.3k pending GPU marker writes did NOT land on any recycled
page. Two candidate explanations, not yet distinguished:

- The GPU firmware **aborts a dead ctx's pending work** at ctx teardown
  (the queue is dropped, never executed) — consistent with the driver's
  taskDied → removeClientContextID path racing the firmware's queue
  abort; or
- The ep11 teardown path invalidates the ctx's GMMU translations
  thoroughly enough that no window survived the 9s claim latency.

**Scope limit.** This grades the **in-flight-write variant only**. It
does NOT establish that the GMMU drops translations for pages still
mapped in a *live* ctx — the realloc-window variant (free+realloc a
buffer within one process, no death, the original F4 premature-completed
window) remains untested and is now the live-critical-path item.



- Fresh corpus this session (2026-12-30): 27.0.1 sptm/dt/kernelcache/rtk
  fetched from `91255a6b-…` IPSW, 27.3.1 sptm/dt from `c9d8b080-…` IPSW;
  CRC-verified range fetches; LZFSE decode; sizes 1,261,600 B (matches
  F12's documented 820.0.22 size) and 1,327,136 B (matches 820.60.12).
- All F1/F4/F5/F6 claims re-verified on the fresh 27.0.1 decode before
  this analysis (window shape, premature completed bump, frame-release
  CAS values, PAI-CAS-before-TLBI ordering — all reproduced exactly).
- ep10 identification method: string anchor → adrp+add xref scan →
  pacibsp walk-back → full disassembly + barrier census. The assert
  IDs visible in the panic blocks (`0xdba`, `0xdbe`, `0xdd0`,
  `uat.c:`-family strings) match the uat.c assert-cluster pattern of
  the other UAT endpoints.
- §6a kernel-side analysis (2026-12-30, same session): 24A446 kernelcache
  nested `com.apple.kernel` image (stripped; located via its
  `LC_FILESET_ENTRY` at container fileoff `0x8000`). Functions located
  by `IOUnifiedAddressTranslator.cpp` assert-string xrefs (string VAs
  `0xfffffe00070ca50a` file / `0x…ad2` setClientContextID /
  `0x…b29` Removing / `0x…bbb` died / `0x…c02` free-all). Method:
  adrp+add xref scan over kernel `__TEXT_EXEC` (VM `0xfffffe000aba4000`,
  fileoff `0x3ba0000`) → pacibsp walk-back → full disassembly.
- Same-session cross-checks: `commitUnmaps` caller census (6 call sites:
  taskDied, setClientContextID, removeClientContextID, +3 in the
  unmap/queue machinery); SPTM-side `sptm_uat_destroy_state` located via
  its own assert string and disassembled in full (context_id check at
  `0x…bb0ff0..bb12c`); `0xcafebee5` identified as SPTM's generic error
  code (movz+movk pattern), ruling out a raw-selector dispatch for the
  0xBEE0-family inside SPTM TEXT_EXEC.
- §6b p434 run 6 panic adjudication (2026-12-30 evening): the
  `Kernel tag check fault` panic at 18:07:31 is **the KRW bulk walk's
  own tooling crash under pressure, not the retype race landing** —
  see F27 in the master register for the full receipt chain. Two useful
  kernel-side receipts for this file's method: the nested kernel's real
  unslid base is `0xfffffe000700c000` (LC_FILESET_ENTRY vmaddr; the
  earlier `0xfffffe000b718000` figure was `__DATA_SPTM`'s vmaddr, not
  the image base), and KASLR slide `0x3a2b8000` (run-6 cache hit)
  unslides the panic PC to `0xfffffe000b49f178` = a memcpy tail in
  kernel `__TEXT_EXEC`. The "Kernel tag check fault" formatter lives at
  unslid `0xfffffe000adb47dc` (panic-tree fn; caspal `0xdeadbeef`
  signature visible) — the same assert-family method as §6a locates it.
