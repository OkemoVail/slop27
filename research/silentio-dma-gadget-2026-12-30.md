# silentIO/SmartIO — DMA-Write Gadget RE (Q2)

**Status**: static analysis, our own decode of `SmartIO.dec`
(SHA-256 `9c9ec540…a85a3a801`, byte-verified against the public image).
Date: 2026-12-30, late-evening wave. Answers meeting-notes §11 queue item
**#2** (DMA-write gadget RE). Tagged **INTEGRATION (public technique)**.

> **[CORRECTED 2026-12-30 night (F48): the §4.1 addr64 producer chain and
> the §6 gadget mechanism in this doc are REFUTED.** The descriptor field
> this doc calls `addr64` at `+0x28` is **CompTime** — a completion
> timestamp — per the firmware's own dump function (`0x20f8`: `CompTime:
> 0x%016llx` printed from `[desc+0x28]`); the `0x1be8` "notify callback"
> is the `_RTK_DEV_TIMEBASE` clock getter (global `0x1c450`, 20+ idiom
> sites), whose return value is a timestamp; and the "channel register
> block" `0x3370–0x3388` is Owner-object statistics bookkeeping
> (`[Owner+0x14] += Length`, `[Owner+0x28] = CompTime`) — no MMIO
> programming there. The `mov x0,<addr>; ret` return-value-redirect
> gadget does not exist at this seam. Q2 is REOPENED with the narrower,
> better-receipted question: the **Data-PA (`+0x18`) fill path** — the
> `_getDARTMapping` producer this doc's §4.1 originally named. The F42
> delivery geometry and 0-PAC/SPTM-blindness receipts stand. Full decode
> and receipts: [`silentio-q2-correction-2026-12-30.md`](silentio-q2-correction-2026-12-30.md).]

No device contact, no exploit code. Companion doc:
[`silentio-staging-geometry-2026-12-30.md`](silentio-staging-geometry-2026-12-30.md)
(Q1 — staging/patchbay delivery mechanism).

## 0. Firmware map receipts

`SmartIO.dec` Mach-O (plain arm64, no PAC — 0 PAC-family insns across
27,168 disassembled; consistent with upstream's 27,232 census on the
`.macho` variant):

- `__text` VA `0x0` file `0x1000` size `0x1a880`; `__cstring` VA `0x1a880`
  file `0x1b880`.
- `__DATA` VA `0x1c000` file `0x1d000`; `_rtk_patchbay` VA `0x44000` file
  `0x45000` size `0x211` (matches Q1 geometry).
- **Unstripped-adjacent**: `LC_SYMTAB` with 154 named symbols — full RTKit
  runtime surface (`_RTK_*`, `__rtk_*`, the 33 patchbay stubs
  `__rtk_patch_*` at `0x44000–0x44211`, `__rtk_uppl_client_dispatch` at
  `0x44578`, hb/fp contexts, `_gMemoryAllocator`, `_vm_regions`,
  `__nmi_frame`).

Full annotated disasm: `/tmp/opencode/sio_fw_disasm.txt` (27,168 insns,
adrp dataflow resolved to symbols/strings); mapper script
`/tmp/opencode/sio_fw_map.py`.

## 1. The DMA engine (DMASHIM)

The firmware's DMA engine is the **DMASHIM** block — strings receipt the
family: "Attempt to retrieve DMA buffer outside of segment list"
(`0x1ae33`), "Shim DMA unavailable error:" (`0x1b1be`), "bad shim device
type %d" (`0x1b057`), "Accessing the FIFO of %s Shim which is powered off:
DMASHIM_SRAM_STATUS 0x%x" (`0x1b25b`), "Shim machine check: AXI_Error_Status
… AWADDR … ARADDR" (`0x1b2a9`).

The machine-check string names the **AXI master** interface: the shim
issues AXI reads/writes with AWADDR/ARADDR — i.e., true bus-master DMA,
not mailbox-copy.

## 2. Channel/descriptor geometry (instruction receipts)

Global channel table: `__DATA+0x293c0` (loaded via `adrp 0x45000; ldr
[x8,#0x3c0]` — sites `0x2820`, `0x3078`, `0x3200`), with count at
`__DATA+0x293a8` (checked `0x3218 b.hs → panic 0x3b58`, "outside of
segment list").

**Channel index**: `idx = [msg+4]` (w9 at `0x320c`); entries are 12 bytes
(`umaddl x21, w9, w10=0xc, x8` at `0x3224`) — `{u32 ?; u32 ?; u32 io_va}`
class per the copy into `x19+0xca4` (24-byte channel-state copy,
`0x3234–0x3240`).

**Descriptor object** (the DMA op), as consumed at `0x3370–0x3388`:

```
desc+0x00  regbase pointer (DMASHIM channel register block, VA-mapped MMIO)
desc+0x10  buffer pointer (data VA, cache-cleaned at 0x336c)
desc+0x24  length (w)
desc+0x28  64-bit address (the AXI/DMA address field)
```

Consumption (two receipted sites, identical semantics):

```
0x3370: ldr x8, [x25]          ; regbase
0x3374: ldr w9, [x25, #0x24]   ; len
0x3378: ldr w10, [x8, #0x14]   ; reg.count
0x337c: add w9, w10, w9
0x3380: str w9, [x8, #0x14]    ; regbase->count += len
0x3384: ldr x9, [x25, #0x28]   ; addr64
0x3388: str x9, [x8, #0x28]    ; regbase->addr = addr64
```

and `0x29a8–0x29c0` (interrupt/deferred path, same triple). The
consumption ring: head/tail indices at `x19+0x1160/0x1164` (consumer) and
`x19+0x11f0/0x11f4` (deferred ring at `+0x11f8`, capacity 15, wrap at
`cmp #0xe; csinc`).

## 3. The gadget shape

The DMA write primitive is: **program `(addr64, len)` into the channel's
register block and let the DMASHIM AXI master copy `len` bytes between
`desc+0x10` (SIO-side buffer VA) and `addr64`.** The upstream technique
description ("corrupt firmware code to inject DMA write instructions
targeting SPTM-protected pages") maps onto this as: patch the firmware so
that a legitimate message-driven DMA op carries an attacker-chosen
`addr64` (SPTM-protected physical page) instead of the DART-mapped buffer
address. Because SPTM has no SmartIO dispatch entries (upstream receipt,
our corpus confirms independently — see
[`SPTM-SMARTIO-T8150-QUALIFICATION.md`](../../research/SPTM-SMARTIO-T8150-QUALIFICATION.md)),
the AXI write lands with no SPTM interception.

**Two candidate patch classes** (both patchbay-deliverable per Q1):

1. **Descriptor-field redirect (data-only, minimal)**: the `addr64`
   field's producer. Receipted producer site `0x1bf8` (`str x0, [x8,
   #0x28]`) — `x0` there is the return of a virtual call `[x9+0x18]`
   (`0x1be8–0x1bec`), i.e., the address comes from a **vtable-provided
   buffer-mapping method at op time** (the `_getDARTMapping`-shaped
   path). Patching that vtable entry — or the mapping method's body —
   redirects `addr64` for every subsequent op on the channel. One vtable
   slot, one patchbay entry: `writeBackPatchBay` would bake it.
2. **Code patch in the consumer**: replace the `ldr x9, [x25, #0x28]`
   load's source or the `str` target at `0x3384/0x3388` — but this is
   strictly worse than (1): more bytes, same effect.

**The minimal gadget is therefore: the `addr64` source.** One patchbay
entry retargeting the mapping-vtable slot (or the mapping method's
return) converts a legitimate, kernel-driven DMA op into
"attacker-physical-address write" while every existing code path
(dispatch, ring, cache-clean, completion) runs unmodified.

## 4. What the upstream doc does not give (and this adds)

Upstream names `_getDARTMapping` as the physical-address source. This
decode receipts the firmware-side counterpart: the address that reaches
the DMASHIM registers comes from a **vtable call at op time** (`[obj+0x18]`
at `0x1be8`), whose object is the channel's mapping context. The kernel's
`_getDARTMapping` supplies the DART window; the firmware's per-op virtual
call is the seam where the patch lands. Patchbay delivery (Q1) +
addr-redirect patch (Q2) = the full chain without touching kernel code
after staging corruption.

### 4.1 — Producer chain, fully decoded (correction of §3's reading)

The `0x1be8` call's containing function starts at `0x1a00` — the **FIFO
stream-write path** (per-shim ring/FIFO with head/tail at ring+0x20,
window at ring+8, buffer at ring+0x10; copy loop `0x1aec–0x1b9c` writes
to a fixed FIFO-push MMIO port, no writeback — hardware-push model). The
call at `0x1be8` is the **stream consumer's notify callback**
(`x20 = ring/consumer object; [x20] → vtable+0x18`), and its **return
value is stored at `[x19+0x208]+0x28`** (`0x1bf0–0x1bf8`) — i.e. the
notify callback returns the address the DMA hardware should use, and the
firmware records it as the op descriptor's `addr64`. So `addr64` is not
loaded from a static table: **it is the notify callback's return value**,
a per-op virtual-call product.

**Gadget refinement:** the minimal patch is now even smaller — a
*return-value* redirect on the notify callback (`[x20] vtable+0x18`),
or equivalently patching the callback target itself to `mov x0, <chosen
addr>; ret`. Plain arm64, no PAC (0 PAC insns in image) — an injected
`mov x0, #imm; ret` gadget anywhere in the image (e.g. overwriting any
dead code region, or one of the 33 `__rtk_patch_*` stub bodies) gives a
one-instruction-pair physical-write redirect. With the patchbay
delivering that patch, no other firmware byte needs to change.

### 4.2 — AP-side firmware-validation path is dead in this build

`RTBuddy`'s validation logger (`0xfffffe000a8fd0a4`, reads flag
`RTBuddy+0x216c`, prints "WARNING: Bypassing firmware validation.") has
**zero `bl` callers** in the RTBuddy kext — a dead debug path in
27.0.1-24A446. No AP-side post-patch content validation exists beyond
the location-only patchbay bounds asserts (F42 §4). Coproc-side
self-verification of the booted image is unknown [OPEN-device], but the
patch lands in code the ASC demonstrably executes (the DMASHIM op path),
not in a checksummed manifest region — the `_rtk_data_uuid` section is
size 0 in this image.

## 5. Open (bounded)

- **[OPEN-static]** which concrete object/vtable slot the notify callback
  at `0x1be8` binds to at runtime (the consumer object is constructed in
  the configure-op handlers `0x3050+`; one more decode pass pins the
  vtable install site).
- **[OPEN-device]** whether the DMASHIM `count` register semantics
  (`+=len` accumulate vs. set) affects patch sizing — pure mechanics,
  settles on first receipt.
- **[OPEN-device]** reset channel (Q3) ordering: the re-load window is
  the corruption opportunity; patch application timing vs. first DMA op
  on the corrupted channel.
- **[OPEN-device]** coproc-side image self-verification at boot (the
  AP-side path is dead per §4.2; the ASC-side check, if any, is receipted
  on first device run).

## 6. Q2 verdict

**DMA-write gadget located and bounded.** The DMASHIM AXI master consumes
per-op descriptors `{regbase, buffer, len, addr64}` and programs
`(addr64, len)` directly into the channel register block. The `addr64`
field is the **return value of the stream consumer's notify callback**
(`[ring_obj]→vtable+0x18` at `0x1be8`, stored at `0x1bf8` — §4.1), so
the minimal gadget is a return-value redirect: patch the callback to
`mov x0, <chosen-physical>; ret` — two plain arm64 instructions, zero
PAC in the image — deliverable through the F42 patchbay seam. Every other
code path (dispatch, ring walk, cache-clean, completion) runs unmodified;
the AXI write lands with no SPTM interception (zero SmartIO dispatch
entries — corpus-confirmed). The AP-side validation path is dead in this
build (§4.2). Remaining work: the exact vtable slot the notify callback
binds to (configure-path decode), and the reset channel (Q3).

## Receipt index

- Firmware map + symbol dump: `/tmp/opencode/sio_fw_strings.py`,
  `sio_fw_syms.py` (154 symbols), `sio_fw_map.py` → `sio_fw_disasm.txt`
- DMA string census: `sio_fw_map.py` stdout (16 DMA/Shim strings)
- Descriptor consumer: `sio_fw_disasm.txt` lines ~3230–3390 (`0x3364–0x3388`)
- Second consumption site: `0x29a8–0x29c0`
- `addr64` producer: `0x1bd8–0x1bf8`
- Channel table globals: `__DATA+0x293c0` / `+0x293a8`; panic sites `0x3218`, `0x39b4`
