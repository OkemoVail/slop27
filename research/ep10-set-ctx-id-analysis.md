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

- `set_ctx_id` entry `0xfffffff0270c82a4`, size 0x17c (assert-refs at
  `0x…c84a4`/`0x…c850c`/`0x…c856c`/`0x…c8604`). Sync-class census:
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

## 7. Open questions this doc does not answer

- Whether the GPU/RTK ever re-walks the TTBAT slot on ordinary misses,
  or only at context-switch — i.e., what the practical lifetime of the
  stale translation is. Needs RTK firmware analysis (the 27.0.1
  `armfw_g18p.im4p` is on disk, 3.5 MB, im4p container not yet decoded —
  no bvx2 stream; needs container workup).
- Whether `SET_CTX_ID`'s occupied-slot panic (either-halfword valid-bit
  check at `0x…b817c`) can be reached in practice when ep11 has cleared
  the slot — i.e., whether the CAS-guard ordering guarantees the clear
  is visible. (The `dmb osh` at `0x…b81e8` publishes ep10's writes; the
  ep11 clear is a plain `str` pair + `dsb oshst` — cross-function
  visibility is per-CPU-guard serialized, so likely yes, but unproven.)
- Whether XNU's context-ID allocator reuses IDs immediately (LIFO) or
  defers — kernelcache.dec is on disk; the IOUAT/AGX allocator path is
  the next static target.
- On-device: the reallocation interval, and what the GPU does with a
  TTBAT slot whose descriptors change while translations are live.
  Same class of decisive experiment as Stage 3, but with a different
  trigger placement (reallocation, not retype).

## 8. Provenance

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
