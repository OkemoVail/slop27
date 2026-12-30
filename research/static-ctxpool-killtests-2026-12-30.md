# Static ctx-pool kill tests — verdicts (2026-12-30)

**Scope**: the two static kill tests from
[`sptm-bypass-meeting-notes-2026-12-30.md`](sptm-bypass-meeting-notes-2026-12-30.md)
§6 items 1–2 (Attendees 2/4/9 ctx-pool family), plus the 27.2.1 ep10 census
check. Read-only static analysis: 27.0.1-24A446 `rtk.im4p` (a000/b000
personalities), 27.0.1 `kernelcache.dec`, and the freshly extracted
27.2.1-24B156 `sptm.im4p` (now decoded at
`/tmp/opencode/sptm-corpus/27.2.1-24B156/sptm.dec`). No device contact, no
builds. All addresses unslid.

---

## Verdict summary

| Kill test | Verdict | One-line basis |
|---|---|---|
| 1. RTK/Fender MMIO flush trace | **NO-FLUSH** | The teardown callee tree contains zero GMMU-reachable writes; the Fender region strings are host metadata RTK never references; the only Fender-referencing code (`Power down Fender` @ `0xfffffc0000025150`) is unreachable from teardown and is power-gate bookkeeping |
| 2. Kernel ctxid allocator quarantine | **REUSE-FRESH** (no quarantine) | Kernel side: no allocator exists at all (vtable-dispatched pass-through). RTK side: the FW ctx bitmap is BIC-freed with no quarantine bit/generation/deferral, and the claim scan (`clz` find-first-free) can take the just-freed ID on the very next allocation |
| 3. 27.2.1 ep10 census | **UNCHANGED** | 27.2.1 ep10 @ `0xfffffff0270c82a4` is byte-identical to the 27.3.1 reference except 5 bytes in 3 branch-immediate encodings; the `d0/d1` store pair + single `dmb osh` census shape is preserved exactly |

---

## 1. RTK / Fender MMIO flush trace — **NO-FLUSH** `[VERIFIED]`

Question (meeting notes §3, A4/A2): does the RTK ctx-teardown callee tree
issue an MMIO *write* to a Fender register that could act as a GMMU
invalidation? This was the one honestly-held residual in
[`rtk-gmmu-decode.md`](rtk-gmmu-decode.md) §3.

### 1.1 The tree itself

Teardown entry (a000) `0xfffffc000001d47c` (re-derived via the
`UMA FW id state has bad context ID` string xref), full callee tree =
**419 functions**. Barrier/sync census over the whole tree:

- The only `tlbi`-class instruction reachable is
  `tlbi vaale1is` inside `0xfffffc000002c8a8` (via `0x1e650`) — RTK's **own
  EL1 CPU MMU** helper (`__rtk_mmu_tlb_invalidate_all` family,
  `0xfffffc0000048528`), not the GMMU.
- Every `msr`/`dsb` in the tree is CPU-domain (thread-context switch family:
  `msr daif/cpacr_el1/ttbr0_el1/elr_el1/spsr_el1` at `0x24c8..0x2a20`,
  one conditional `dsb sy` at `0x…1d638`). Zero `sys`-class encodings of any
  CRn=c9 form (prior exhaustive raw-word scan, rtk-gmmu-decode §2 — zero
  hits in a000, b000, a010).

### 1.2 The `[0x108308]` global resolved

The teardown body (`0x…1d4b0..0x1d510`) bases stores on the global pointer
at `0xfffffc0000108308`. Resolution:

- **No static initializer exists** in `__TEXT` — exhaustive scan of every
  adrp→page `0xfffffc0000108000` chain, every `str/stp/stur` form (64/32-bit,
  immediate/unscaled/add-derived), found zero stores to `+0x308`. The only
  nearby site (`0x…3880`) is a store *through* the pointer. The global is
  populated at boot by the DSEG relocation copy
  (`__rtk_patch__dseg_relocate` family, descriptors at `0xfffffc0000049d08`+)
  — i.e. it is a **runtime-mapped region base**, and the surrounding accesses
  identify it: 32-bit config/length fields at `base+0x11bc..0x11f4`
  (`str wzr, [x9,#0x11b8]`, `ldr w19, [x9,#0x11c0]`, …) plus
  page-scaled descriptor installs (`[base + 0x18<<12 + 0x30]`,
  `[base + 0x21<<12 + 0x128..0x140]`). The identical `+0x18<<12` /
  `+0x21<<12` page-offset families appear in the region-install functions
  (`0xfffffc000000c27c`, `0xfffffc000001fc74`, `0xfffffc000002a620`) that
  build the **GPTBAT / shared-memory region descriptor tables**
  (cf. rtk-gmmu-decode §4: GPTBAT at `0x10e4a0`, 64 windows × 64 GB).
- The stores at `0x…1d730..0x1d7b4` write freed-range masks into
  `base+0x21<<12+0x128..0x140` and BIC them out of the shadow pairs at
  `0x105378..0x105390` — shadow-vs-live **register bookkeeping in shared
  RAM**, matching the shape already described in rtk-gmmu-decode §3
  (`0x210128`/`0x105378` family).
- No store in the tree lands in a Fender MMIO register range: every
  `[0x108308]`-derived store resolves into the shared-state struct or the
  descriptor tables above.

### 1.3 The Fender strings are host metadata, not RTK code

All **53** `kAGFIPIORegionType*` strings (including the 13
`FenderRegs*` variants: GFenderCfg, GCPMS, KSMFE, MCW, ScratchRam, Bumper,
PRC, DFenderMGPUCfg, DFenderPowerTransG16G, DFenderCSCfg, IVDM, AFRNIA,
HWL — at `0xfffffc000004b350..0x4b5f5`) have:

- **zero** adrp/add/ldr xrefs in all of RTK `__TEXT`, and
- **zero** qword/pointer references anywhere in the image (full-file scan
  for both 64-bit and 32-bit encodings of each string VA).

They are consumed by the kernel-side AGX driver (IOR region naming), never
by RTK firmware. The AGFHAL string family nearby
(`AGFHALTestForCompressionErrors`, `0xfffffc0000049f42`) confirms this is
the host-driver string block.

### 1.4 The one Fender code path is unreachable from teardown

`Power down Fender` (fn `0xfffffc0000025150`, string xrefs
`0xfffffc0000025458/0x25464`) is **not in the 419-function teardown tree**.
Its own stores are power-gate state (flag `0x107968`), shadow-save register
pairs (`0x108ea0/0x108ea8`), `ldsetal` power-state atomics (`0x…25248`) —
the power-gate save/restore path, not GMMU invalidation. Nothing in it
writes a TLBI-class register.

### 1.5 b000 personality equivalence `[VERIFIED]`

b000 teardown (`0xfffffc000001d028..0x1d6d4`) is instruction-for-instruction
the same shape: 427 insns, identical BIC-free (`0x…1d248`) and OR re-mark
(`0x…1d5b0`) bitmap paths at the same relative offsets, same shadow-pair
BICs (`0x…1d2f0..0x1d360`). The prior exhaustive encoding scan already
covered b000 and a010 (zero GMMU TLBI encodings).

### Verdict

**NO-FLUSH.** The hardware half of S1 survives its kill test: nothing in
the RTK context-teardown path writes a Fender register, issues any
GMMU-reachable invalidation, or backstops the premature `dsb oshnxs`
completion in `sptm_uat_remove_ctx_id`. Combined with
rtk-gmmu-decode §2 (zero GMMU TLBI encodings firmware-wide), the
"firmware flushes it" explanation is eliminated on this path as well. The
only remaining close for the stale-translation window is silicon re-walk
behavior, which stays `[OPEN]` (hardware measurement, unchanged).

---

## 2. ctxid allocator quarantine — **REUSE-FRESH** `[VERIFIED]`

Question (meeting notes §6 item 2, A4): does the ctxid allocator quarantine
freed IDs, or hand them back out immediately?

### 2.1 Kernel side: there is no allocator at all

- **`IOUAT::setClientContextID`** @ `0xfffffe000b425440`: takes the ctxid in
  `w1` (`stur w1, [x29,#-0x14]` @ `0x…b425458`), passes it **by pointer** to
  `pmap_iommu_ioctl_internal(sel=0xBEE0)` (`blraa` @ `0x…b4254e0`,
  `x17=0x5070`). It is a pure transport — the value is chosen by the caller.
- **`IOUAT::removeClientContextID`** @ `0xfffffe000b425580`: same shape,
  `sel=0xBEE1`, no ctxid argument needed.
- Dispatch is IOKit-vtable only: **zero direct `bl` callers** in
  `__TEXT_EXEC` *and* `__PRELINK_TEXT` (raw branch-immediate scans of both
  segments), and **zero pointer references** to either function anywhere in
  the image (full-segment qword scans, raw and low-32-masked — arm64e
  vtables are PAC-diversified at runtime, so no static pointer exists at
  all). The BEE0/BEE1 ioctl wrappers embed `x16` endpoint constants
  (ep10/ep11 per the R4a map), not allocator state.
- No freelist/bitmap/generation structure exists on the kernel side for
  ctxids: the 21 refs to the IOUAT global block `0xfffffe000b8a0290..0x2b8`
  all sit inside `pmap_iommu_ioctl` (`0xfffffe000adc8d88`) and are its
  object-table plumbing, not an ID allocator. This confirms the §6a
  resolution in [`ep10-set-ctx-id-analysis.md`](ep10-set-ctx-id-analysis.md):
  the ctx is an **SPTM-side TTBAT slot** keyed by the IOUAT state object;
  XNU has no ID-reuse policy of its own.

### 2.2 RTK side: the FW ctx bitmap is immediate-reuse

The firmware *does* keep a ctx bitmap at `0xfffffc00000703a0` (64-bit mask
words, `lsr #3`/`and 0x1ffffff8` indexing). Three code families touch it
(21 refs, 9 functions):

- **Free (teardown, `0x…1d68c..0x1d6a0`)**: `ldr; bic x11, x13, x11; str`
  — a plain BIC of the ctx's bit. **No quarantine bit is set, no generation
  counter increments, no deferral list, no timer.** The complementary OR at
  `0x…1d9f4` is the error/rollback re-mark (with `[x23,#0x44]=1` state),
  not a quarantine.
- **Claim (`0xfffffc000000fe8c`, site `0x…10154..0x10168`, called from 6
  sites incl. `0x…10c50/0x10cc4/0x11de8`)**: `ldr; orr; str` — ORs the bit
  in the moment the slot is claimed, with the only guard being
  `[ctx+0x44] == 0` (state-free). No recency check of any kind.
- **Scan (`0xfffffc00000101d0`, loops `0x…12140..0x12200` and
  `0x…12538..0x125ec`)**: `clz`-based find-first-free over the mask words —
  descending word index, **lowest free ID first** (not LIFO). A just-freed
  bit is eligible in the very next scan; there is no window in which a freed
  ID is withheld.

b000 mirrors both paths exactly (BIC `0x…1d248`, OR `0x…1d5b0`).

### Verdict

**REUSE-FRESH.** No quarantine exists on either side of the mailbox. The
kernel has no allocator; the firmware bitmap frees with a bare BIC and
reclaims with a first-free scan. A context ID released by ep11
(`sptm_uat_remove_ctx_id`) is claimable by the very next ep10
(`sptm_uat_set_ctx_id`) with nothing in between but the mailbox round-trip
and driver teardown order — precisely the `ep11 remove → (pool) → ep10 set`
window the chain hypothesizes, with the added geometry note that the FW
scan prefers the **lowest** free slot, so a just-freed lowest-index ID is
the first to be re-handed under single-slot churn.

### Caveat kept honest

This is the *code-policy* verdict: no quarantine is *implemented*. It does
not receipt that a specific freed ID gets re-claimed at a specific latency —
that's the driver-owned fw-context lifecycle (F17: app-level Metal churn
does not drive the cycle), and remains the two-ctx experiment's job.

---

## 3. 27.2.1 ep10 census — **UNCHANGED** `[VERIFIED]`

Extraction: `Firmware/sptm.t8150.release.im4p` pulled from the local
`iPhone18,4_27.2.1_24B156_Restore.ipsw`, decoded to
`/tmp/opencode/sptm-corpus/27.2.1-24B156/sptm.dec` (same corpus layout as the
other builds).

- **Entry**: `sptm_uat_set_ctx_id` @ `0xfffffff0270c82a4` — same VA as
  27.3.1, found via the standard string-anchor → adrp+add → pacibsp
  walk-back.
- **Byte-diff vs 27.3.1**: 396 bytes each; **5 differing bytes**, all inside
  3 branch-immediate encodings — `bl 0x…c82c4` (assert helper),
  `bl 0x…c8408` (unmap-dirty call), `b 0x…c841c` (tail branch). Pure
  cross-build call-target shifts; **zero semantic diff**.
- **Barrier/sync census (27.2.1)**: `casab` guard @ `0x…c8314`; descriptor
  store pair (the `d0/d1` TTBAT slot writes) @ `0x…c839c` / `0x…c83a4`;
  **single `dmb osh` @ `0x…c83a8` — the only sync-class instruction in the
  function**; `caslb` pair @ `0x…c83d8`/`0x…c83ec`. No `sys`, no `tlbi`,
  no `msr`, no GPU-MMIO verification of any kind.

The 27.2 Dekker fix went to ep11 only. ep10 — the step that installs a
freed context ID's TTBAT descriptors — remains **ungated and
barrier-identical** across 27.0.1 → 27.2.1 → 27.3.1. F11 stands on all
three signed builds.

---

## 4. Ledger updates

| Finding | Change |
|---|---|
| rtk-gmmu-decode §3 residual ("an MMIO write to a Fender register could theoretically act as a flush — [OPEN]") | **CLOSED → NO-FLUSH** (§1 above). The open item is now only silicon re-walk behavior. |
| ep10-set-ctx-id-analysis §7 "whether XNU's allocator reuses IDs" (struck through, answered "no XNU allocator") | **Corroborated from the RTK side**: the FW bitmap implements immediate reuse, first-free order. The realloc window has no software quarantine anywhere in the loop. |
| F11 (ep10 ungated SET_CTX_ID) | Now receipted on **27.2.1** as well (§3) — all three signed builds in the census. |
| S1 hardware half (kill test 1) | **KILL FAILED** — the kill criteria (a Fender MMIO flush in the teardown tree) is provably absent. S1's stale-write family proceeds to its on-device adjudicator (the two-ctx experiment) un-killed. |
| ctx-pool family (kill test 2) | **KILL FAILED** — quarantine would have killed the realloc geometry; none exists. |

## 5. Tooling note

Scripts from this session (all in `/tmp/opencode/`):
`ep10_2721_census.py` (byte-diff + barrier census),
`rtk_family_census.py` (419-fn teardown tree census),
`rtk_powerdown_check.py` (Fender-fn reachability),
`rtk_fender_strings.py` / `rtk_fender_ptrs.py` (string xref + pointer hunt),
`rtk_108308_final2.py` (exhaustive `[0x108308]` writer scan),
`rtk_region_table.py` (mailbox-ring table decode — the `0x73540` table is
the management/crashlog/gfx_msgs/gfx_ints ring list, *not* an MMIO region
table), `rtk_ctx_bitmap.py` / `rtk_alloc_direction.py` (bitmap family +
scan direction), `rtk_b000_check.py` (personality equivalence),
`kc_ctxid_origin.py` / `kc_setctx_callers.py` / `kc_prelink_callers.py` /
`kc_vtable_scan2.py` / `kc_ptr_format.py` (kernel-side transport proof).
