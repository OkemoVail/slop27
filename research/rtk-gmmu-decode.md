# RTK GL2 Firmware Decode — GPU-Side View of the GMMU Race

**Status**: static analysis, our own decode of `rtk.im4p` (a.k.a. `armfw_g18p.im4p`)
from 27.0.1-24A446. Date: 2026-12-30. No exploit code, no device experiments.

Answers the question the master chain left **[OPEN]**: *does the RTK GPU firmware
re-walk or self-heal GMMU translations on context teardown?* Short answer:
**it cannot — the firmware contains no GMMU invalidation mechanism at all.**

---

## 1. Container format (why bvx2 decode failed)

`rtk.im4p` (3,509,977 bytes) is **not LZFSE-compressed**. It is a raw `IM4P`
whose payload is an RTKit boot table (`rkosftab`, magic at file `0x39`) listing
three sub-images, each an **uncompressed arm64 Mach-O** (`feedfacf`):

| Image | Mach-O at | Role |
|---|---|---|
| `a000` | file `0x79` | AGX GL2 firmware personality |
| `b000` | file `0x11da99` | AGX GL2 firmware personality (different config) |
| `a010` | file `0x23b4b9` | AGX GL2 firmware personality (different config) |

Each image: `__TEXT` va `0xfffffc0000000000` fileoff `+0x4000` size `0x50000`;
`__DATA` va `+0x50000` fileoff `+0x54000` size `0xc0000`; plus
`__DATA_SHARED_RO` and a zero-size `__DATA_CONST`. All three carry a full
**`LC_SYMTAB` with 168 symbols** (symtab `+0x11c000`, strtab `+0x11ca80`) —
the complete runtime symbol map of the GPU firmware, including
`new_rtk_start_anywhere_uatv2`, `__rtk_mmu_map/unmap/update_mapping`,
`__rtk_mmu_tlb_invalidate_all`, `__rtk_patch_uat_gptbat_base/size`,
`__rtk_patch_uat_ppl_shared_base/l2_phys`.

All three identify as `RTKit_release-3514.0.15.release` and share the AGX
string corpus (`kAGFIPIORegionTypeFenderRegs*`, `agx_scheduler`, `agx_recovery`,
`MMU gptbat !map: p=%zx, v=%lx, sz=%zu, st=%x`, `MMU uat_handoff !map`,
`GPTBAT !vm export: %x`, `UMA FW id state has bad context ID. context_id: %d`).
`__TEXT` bytes differ between all three (distinct personalities, not copies).

## 2. The decisive scan: no GMMU TLBI exists anywhere in the firmware

Exhaustive 4-byte scan of all three `__TEXT` segments for:

- `sys #0,c9,c1,#2` (raw `0xd5089148`, SPTM's ctx TLBI-by-ASID — both race sites)
- `sys #4,c9,c1,#4` (raw `0xd50c919f`, retype's all-range flush)
- Rt-masked families of both (`0xffffffe0` masked)
- every `sys`-space word with CRn=c9

**Result: zero hits in a000, b000, and a010.**

**Positive control**: the identical scanner over 27.0.1 `sptm.dec`
`__TEXT_EXEC` finds exactly the three known sites —
`0xfffffff0270b7c08`, `0xfffffff0270fa41c` (ctx TLBI-by-ASID) and
`0xfffffff0270fa38c` (retype flush) — so the scan is not blind.

**[VERIFIED]**: the Apple-proprietary GMMU invalidation issued by SPTM is the
*only* GMMU invalidation path in the system. The RTK firmware cannot re-walk,
flush, or self-heal the GPU TLB from its own instruction stream — it has no
encoding for it. The premature `dsb oshnxs` completion signal in
`sptm_uat_remove_ctx_id` (F1) is therefore not backstopped by anything on the
firmware side.

## 3. RTK context teardown: one `dsb sy`, nothing else

The context-teardown function located via the `UMA FW id state has bad
context ID` string xref (7 xrefs per image; teardown anchor):

- a000: `0xfffffc000001d47c` .. `0xfffffc000001db28`
- b000: `0xfffffc000001d028` .. `0xfffffc000001d6d4`

Semantics (a000, b000 equivalent): clear per-context state slot, clear the
context bitmap at `0x7003a0`, update shadow-vs-live register pairs
(`0x210128`/`0x210130`/... shadow set from freed bits, mirrored live regs at
`0x105378`+ cleared via BIC), refcount bookkeeping, then a conditional
`dsb sy` — **the only barrier in the whole function**. No `tlbi`, no `sys`,
no `msr` that could reach the GMMU, no call to any flush primitive.

Residual honestly held: an MMIO *write* to a Fender register (GMMU front-end)
could theoretically act as a flush; Fender region strings exist
(`kAGFIPIORegionTypeFenderRegs*`). We did not trace every MMIO store in the
callee tree, so an MMIO-based flush is **[OPEN]** — but no code path in the
firmware issues the documented TLBI encoding, and the complete symbol map
exposes no flush entry point other than `__rtk_mmu_tlb_invalidate_all`
(`tlbi vmalle1is` — that is RTK's *own EL1 CPU* MMU, not the GMMU).

## 4. RTK's own MMU discipline mirrors SPTM's fire-and-forget shape

The shared map/unmap worker (`__rtk_mmu_map` `0x4447bc` → worker `0x44aec`)
writes each PTE then issues `tlbi vaale1is, <va>` per entry, with a single
`dsb sy` only at batch end. Boot handoff (`new_rtk_start_anywhere_uatv2`,
`0xfffffc000002b7f0` a000 / `0x2b4d0`-region b000) installs PAC keys, builds
the 64-entry **GPTBAT** at `0x10e4a0` (`entry[i] = i << 36`, 64 windows ×
64 GB = 4 TB GPU context space — the GPU-side TTBAT mirror), patches
`uat_gptbat_base/size` and `uat_ppl_shared_base/l2_phys`, maps the UAT
regions, and enables its EL1 MMU with one `tlbi vmalle1is`.

Same engineering culture as SPTM: per-entry invalidation is fire-and-forget,
sync deferred to batch end. The GPU-side peer has no stricter discipline
because it never talks to the GMMU at all.

## 5. What this changes in the chain

1. **The "GMMU self-heals" hypothesis is disfavored at the firmware level.**
   There is no self-heal mechanism in the firmware corpus. If stale GPU
   translations do not persist until SPTM's TLBI lands, the reason must live
   in silicon behavior (TLB capacity misses, per-ASID tagging on the next
   walk) — still **[OPEN]**, but no longer attributable to firmware.
2. **ep10 `SET_CTX_ID` gets a firmware-side corroboration**: SPTM writes the
   TTBAT descriptors with `dmb osh` only (no TLBI — F11), and the firmware
   never invalidates either. A stale-translation window there has *no closer
   anywhere in software*; it is bounded only by hardware re-walk behavior.
3. **canary_hits=0 on p426 now has two live explanations**: (a) our threads
   never landed in the propagation window (timing), or (b) T8150's GMMU
   hardware re-walks/faults before the stale entry is consumed. Explanation
   (c) — "the firmware flushes it" — is now **eliminated**.
4. The decisive remaining experiment is unchanged: hardware measurement of
   stale-window duration on T8150 (the p426 deposit with tightened trigger
   timing), plus the death-path negative control.

## 6. Tooling note

Decode recipe (for AGENTS.md recipes section): Mach-O base offsets `0x79` /
`0x11da99` /`0x23b4b9` in `rtk.im4p`; segment/fileoff mapping per §1;
`md.skipdata = True` mandatory as always. Symbol table parse: ncmds-8 header
at base; `LC_SYMTAB` entries are 16-byte `<IBBHQ` at `base+0x11c000`,
strtab at `base+0x11ca80`.
