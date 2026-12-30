# silentIO/SmartIO — Staging-Address Discovery (Q1)

**Status**: static analysis, our own decode of `kernelcache.dec` 27.0.1-24A446
(AppleSmartIO2.kext + RTBuddy.kext + IOSlaveProcessor.kext). Date: 2026-12-30,
late-evening wave. Answers meeting-notes §11 queue item **#1**
(staging-address discovery). Tagged **INTEGRATION (public technique)** per
§11 register discipline — the vector is publicly confirmed; this is our own
loader-side mapping of the staging path, receipted at the instruction level.

No device contact, no exploit code. Receipts are disassembly cites into the
kernelcache's prelink kexts, located via `_PrelinkExecutableLoadAddr` plist
entries (method below).

## 0. Kext location receipts (method + geometry)

Kernelcache kexts live as chained-fixup Mach-Os with **container-absolute
file offsets** in their own load commands (two earlier scans derailed by
adding the kext base on top — see §0.1). Locate kexts by plist:

| kext | `_PrelinkExecutableLoadAddr` | size | __TEXT_EXEC (code) | file |
|---|---|---|---|---|
| AppleSmartIO2.kext | `0xfffffe0007787a70` | 0x4e00 | `0xfffffe0009745550+0xbde4` | `0x2741550` |
| RTBuddy.kext | `0xfffffe0007b56c60` | 0xb408 | `0xfffffe000a8de090+0x47350` | `0x38da090` |
| IOSlaveProcessor.kext | `0xfffffe0007a18260` | 0x706 | — | — |

**0.1 — mapping bug receipts (preserved per repo rules).** Three scans
produced false negatives before the geometry was right: (a) container-level
adrp scan assumed flat `__PRELINK_TEXT` mapping for kext-internal refs —
kexts' own segments have independent VAs (`AppleSmartIO2.__TEXT` at
`0xfffffe0007787a70` vs code at `0xfffffe0009745550` — a 0x1f9 db gap, well
beyond ±4GB adrp reach is irrelevant here but the *window* targets were
computed against the wrong base); (b) kext load-command fileoffs were
double-offset (container-absolute already — adding `KEXT_FO` decoded
another kext's code, caught by the `21:25:30` timestamp landing in a
function that didn't match); (c) fnmap tuple-index bug scanned 40MB of
container as "one function" (58590 pacibsp hits). The corrected receipts
below all come from the fixed scripts
(`/tmp/opencode/sio_kext_map2.py`, `rtb_fnmap.py`, `rtb_keyfns.py`,
`rtb_xref2.py`, `rtb_bodies.py`, `rtb_helpers.py`).

## 1. The staging chain (who holds what)

`AppleSmartIO::start` (`0xfffffe0009745824`) asserts-and-uses, in order:
`_rtbuddyEndpointService`, `_rtbuddyEndpoint`, `_slaveProcessor`
(assert strings at `0x784732/0x784755/0x784771`; the RTBuddy-based start
banner at `0x7846df`). AppleSmartIO is a *consumer* of the loaded firmware;
the load itself is RTBuddy's. The full chain at runtime:

```
IORegistry: AppleSmartIO instance
  +0x90 _slaveProcessor  → IOSlaveProcessor instance
  +0x98 _rtbuddyEndpoint → RTBuddy endpoint
  +0xa0 _rtbuddyEndpointService
IOSlaveProcessor → RTBuddy (owner) → RTBuddyFirmware instance (per load)
```

`SmartIO.dec` identity re-verified this session: firmware image embedded in
`SmartIOFirmware_ASCv7.im4p`, SHA-256
`9c9ec540…a85a3a801` — byte-identical to the publicly-confirmed vector's
target bytes (see SPTM-SMARTIO-T8150-QUALIFICATION.md).

## 2. RTBuddyFirmware object geometry (from the staging functions)

Field map receipted from the real method bodies (§3):

| offset | meaning | receipt |
|---|---|---|
| `+0x88` | staged-buffer IOMemoryMap (kernel-mapped copy of the firmware image) | `copyToTarget` body `0xfffffe000a9078ec` `ldr x0,[x0,#0x88]` |
| `+0x98` | target-memory object (coproc-private, acquired via RTBuddy vtable `+0x5f8`) | `0xfffffe000a907974` `str x0,[x19,#0x98]` |
| `+0xa8` | patchbay/segment table (the `_getSegmentForIopVirtual` backing) | patchbay iterator `0xfffffe000a908614` `ldr x0,[x23,#0xa8]` |
| `+0xb8` | RTBuddy backref (name provider; "Unknown IOP" fallback when null) | `0xfffffe000a921580` |
| `+0xc8` | patchbay-callback context (`callPatchbayCallback` arg; cleared after apply) | `0xfffffe000a9081ec`, cleared at `0xfffffe000a908390` |
| `+0xd0` | secondary name provider (same "Unknown IOP" pattern) | `0xfffffe000a9216c4` |

## 3. `RTBuddyFirmware::copyToTarget` — the copy is kernel-VA → kernel-VA

Real body at `0xfffffe000a9078c8` (the string-annotated functions at
`0xfffffe000a921568+` are **outlined assert cold blocks** — reach them via
conditional branches, `bl` from the hot path at `0xfffffe000a907b40`;
first scan found "zero callers" because it only followed `bl` — receipted
correction in `/tmp/opencode/rtb_xref2.py`).

Decoded flow:

1. `x21 = max(getTargetCapacityA, getTargetCapacityB)` — capacities via
   IOMemoryMap vtable `+0xa0`/`+0xb0` calls on `+0x98` (target object).
2. Target memory acquired: RTBuddy vtable `+0x5f8` dispatch (`blraa`,
   diversifier `0x7376`) on the RTBuddy object — result stored `+0x98`.
3. `prepareTarget(0)` via vtable `+0xe8` → returns `x20` (prepared target map).
4. `getBytesPointer` (vtable `+0x78` on target) → `x21` = target kernel VA.
5. **`copy(dst=targetVA, len, src=stagedVA(+0x88 → vtable +0xd8/+0xa0
   getVirtualAddress/length), …)` via the bounds-checked memcpy helper
   `0xfffffe000a8f47bc`** — 4-byte-granular copy loop with full
   overlap/overflow checks. Both sides are ordinary kernel VAs.
6. `completeTarget(2)` (vtable `+0x88`), `getLength` re-read, target map
   released (`+0x28`).

**Asserts**: line `0x13a` RTBuddyFirmware.cpp "Firmware will not fit in the
target memory region" (`0xfffffe000a9079b8 b.lo → cold 0xfffffe000a907b40`);
line `0x136` "Unable to determine target memory for firmware"
(`0xfffffe000a9079e4 cbz`).

## 4. `writeBackPatchBay` — the injection seam (headline)

Body at `0xfffffe000a9081cc` (located via `bl` xrefs to the patchbay-bounds
cold block; 17 branch-in sites receipted). Flow:

1. Gated on patchbay-callback context `+0xc8` (null → skip) and two flag
   bits at `+0x1c/0x1d` of the context object (`tbz` at
   `0xfffffe000a9081f8/0xfffffe000a908200`).
2. **Iterates patchbay variables** via `0xfffffe000a908580` (see §5),
   reading each entry's offset+size from the table at firmware `+0xa8`.
3. For each entry: maps the target location inside the **staging buffer**
   (`+0x88` map, `getBytesPointer` at vtable `+0x78`), reads old value,
   writes the patch value via the same bounds-checked copy helper, with
   `patch-var-size` asserts on mismatched read/write sizes
   (`RTBuddyPatchBay.h` lines 0x4a/0x4c — helper functions
   `0xfffffe000a9216b4` / `0xfffffe000a909a50`).
4. Bounds asserts (REQUIRE, cold blocks at `0xfffffe000a921784`):
   `patchbay_virt >= map_base` and
   `patchbay_virt + patchbay_size <= map_base + map->getLength()` —
   location checks only. **No content validation anywhere**: no checksum,
   no signature re-verify of patch *values* after application.
5. Callback context released (`+0x28` on `+0xc8`), then `str xzr` clears
   `+0xc8` (`0xfffffe000a908390`).

### 4.1 — Patchbay entry format (iterator `0xfffffe000a908580`)

Typed entries: `type 4` and `type 5` are the consumed classes (dispatch at
`0xfffffe000a9085e8–0xfffffe000a9085f4`; other types → return 0, end).
Entry layout in the table: `{u32 type; u32 off; u32 size; u32 value…}` —
the iterator reads `off` and `size` per type (4/8-byte classes), computes
`addr = segmentTable(+0xa8) + off`, returns `(addr, size)` and aligns both
(`and #3` / `and #~3` — 4-byte alignment, `0xfffffe000a90865c–0xfffffe000a908678`).
Two permission/validation helpers gate each entry (`0xfffffe000a9086c0`,
`0xfffffe000a8f1a84`) — these check the *entry's position against the
table*, not its value.

**SmartIO.dec ground truth**: `_rtk_patchbay` section at VA `0x44000`,
file `0x45000`, size `0x211` (`sio_macho.py` receipt) — 0x211 bytes = a
small fixed table of these entries. The values it patches are the
loader-baked slots (page-table base, dispatch tables) — the same
K1/loader-baked-slot family as F41's `__rtk_patch_*` stubs. **The patchbay
is the AP-side writer of exactly the slots F41 identified as the RTK seam's
open question.**

### 4.2 — Why this is the injection seam

The staging buffer (`+0x88`) is an **ordinary kernel-mapped IOKit buffer**
holding the raw firmware image between read-from-disk and copy-to-target.
`writeBackPatchBay` reads its patch *recipe* from the same staged image's
`_rtk_patchbay` section and applies it to the staged bytes before
`copyToTarget`. Therefore:

**Corrupt the `_rtk_patchbay` entries (or their target bytes) inside the
staging buffer while it is kernel-resident → the loader itself writes our
patch values into the firmware image → `copyToTarget` carries the modified
image into coprocessor-private memory → the ASC boots our modified
firmware.** No write into coproc-private memory is needed; no SPTM-protected
page is touched; the entire write path is IOKit kernel code acting on a
kernel buffer.

Bounds asserts check only that `patchbay_virt` lands inside the staging
map — patchbay *entries* whose `off` is in-bounds pass trivially. The
size-mismatch asserts compare read/write widths against the entry's
declared `size` — self-consistent corruption passes.

## 5. Load orchestration

`RTBuddy::_attemptFirmwareLoad` / `loadFirmware` / `_foundFirmwareService`
assert-name cold blocks at `0xfffffe000a91dec4/0xfffffe000a91df40/0xfffffe000a91dfbc`
receipt the flow; `RTBuddy(%s): Loaded firmware: %s - %s` success line and
the "Bypassing firmware validation" warning (`0xb6153f`, fn
`0xfffffe000a8fd0a4`) receipt the validation stage. `reconfig-firmware` /
`reboot-firmware` properties (string `0xb56348`, `0xb581b2`) receipt the
reset-channel handles for queue item **#3**. The `copyToTarget` order in
the load: staging map exists → patchbay applied (`writeBackPatchBay`) →
`copyToTarget` → handoff. (Cold-block sequence receipted;
`_attemptFirmwareLoad`'s hot path is its caller in the RTBuddy::start
family — the order of patchbay-vs-copy is fixed by
`writeBackPatchBay`'s writes landing in the `+0x88` staging map, which
`copyToTarget` consumes.)

## 6. Attack-side runtime locator (for the KRW stage, queue #4/#5)

From any kernel read primitive (our chain's KRW):
1. Find the AppleSmartIO instance (IORegistry walk or vtable-signature
   scan in `__DATA` — AppleSmartIO2 metaclass vtables in
   `__DATA_CONST+0x1af0/0x2460` cluster).
2. `+0x90` → IOSlaveProcessor; follow to its RTBuddyFirmware (per-load
   instance; field in IOSlaveProcessor, small kext — 0x706 bytes,
   low-hanging follow-up).
3. `+0x88` → staging IOMemoryMap → `getBytesPointer`-equivalent offset in
   the map object → **kernel VA of the staged image**. `_rtk_patchbay`
   lands at `staged_va + 0x44000` (VA within the image), file-confirmed
   `0x45000`/`0x211`.

**[OPEN — device-gated]** whether the staging buffer survives after load
completes (it should be released after `copyToTarget`; the reset-channel
re-load is the corruption window), and whether `reconfig-firmware` /
`reboot-firmware` re-stage from disk (they should — the disk image is
immutable; the window is between stage and copy on every re-load).

## 7. What this closes / what's next

- **Q1 (staging-address discovery): CLOSED statically.** The staging
  buffer is a kernel-mapped IOKit buffer at RTBuddyFirmware `+0x88`, the
  patchbay is applied to it AP-side pre-copy with location-only bounds
  checks, and `_rtk_patchbay` sits at image VA `0x44000` in the staged
  copy. The injection mechanism is loader self-service: corrupt the
  staged patchbay recipe, let the loader apply it.
- **Next (Q2)**: SmartIO-firmware-side RE — the DMA engine's
  `_getDARTMapping` consumers in `SmartIO.dec`, the descriptor-building
  code, and what patch turns an existing DMA op into arbitrary-physical-
  write. The patchbay is now the *delivery* mechanism for that patch.
- **Q3 (reset channel)**: `reconfig-firmware`/`reboot-firmware` handles
  receipted at the string level; the endpoint-message path
  (`callPatchbayCallback` caller `0xfffffe000a900bcc`) decodes as a
  name-formatter adjacent — the real callback dispatch needs one more pass.
- **Q4 (KRW inventory)**: unchanged — Terminus KRW STAT ready=1 receipted
  in p437; exact/max-write verification still pending device time.

## Receipt index

- Kext locators: `/tmp/opencode/kc_rtbuddy_plist.py`, `kc_sio_loadaddr.py`
- SmartIO firmware Mach-O: `/tmp/opencode/sio_macho.py` (patchbay section)
- RTBuddy function map (1570 fns): `/tmp/opencode/rtb_fnmap.py` → `rtb_fnmap.txt`
- Key-function location: `/tmp/opencode/rtb_keyfns.py`
- Cold-block xref correction: `/tmp/opencode/rtb_xref.py` → `rtb_xref2.py`
- Bodies: `/tmp/opencode/rtb_bodies.py` (copyToTarget, patchbay apply,
  callback caller), `/tmp/opencode/rtb_helpers.py` (iterator, copy helper),
  `/tmp/opencode/rtb_load.py` (attemptFirmwareLoad)
- AppleSmartIO2 method surface: `/tmp/opencode/sio_fnmap.py` →
  `sio_fnmap.out`, `sio_methods.py` (UserClient externalMethod
  `0xfffffe0009746c8c`, DMAController/DMANub/DMA-channel family,
  `map-range`/`dmashim` platform functions)
