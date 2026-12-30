# SmartIO Q4 progress — KRW inventory (static pass complete, device-gated items queued)

**Date:** 2026-12-31 early AM · **Status:** static pass closed, device items
queued · **Tag:** INTEGRATION
**Q4 definition** (staging-geometry §7 / Q2-correction §6.3-4): can the KRW
chain reach (a) the AppleSmartIO instance → IOSlaveProcessor →
RTBuddyFirmware `+0x88` staging map post-boot, (b) the AP-posted request
ring whose `req->addr` F49 decoded, and (c) does the staging buffer survive
after load. Plus the §6 low-hanging follow-up: the RTBuddyFirmware field
offset inside IOSlaveProcessor.

## 1. Static receipts (this session, 27.0.1-24A446 corpus)

### 1.1 Kext inventory, pinned via `_PrelinkExecutableLoadAddr`

| Kext | Load addr | Size | Role in the chain |
|---|---|---|---|
| `com.apple.driver.AppleSmartIO2` | `0xfffffe0007787a70` | `0x4e00` | The SmartIO driver; `_slaveProcessor` `+0x90`, `_rtbuddyEndpoint` `+0x98` (F42) |
| `com.apple.driver.IOSlaveProcessor` | `0xfffffe0007150c50` | `0xacc` | The ASC wrap; **its __TEXT strings reveal it is the `AppleASCWrapV6` family** (source `AppleA7IO`: `AppleASCWrapV6`, `AppleASCWrapV6SISP`, `AppleASCWrapV6SEP`) |
| `com.apple.driver.RTBuddy` | `0xfffffe000711e140` | `0xffa` | Firmware load orchestration (F42's `writeBackPatchBay`/`copyToTarget` receipts) |

Scripts: `q4_ioslave.py` (prelink-info extraction), `q4_sio_macho.py`
(root segment map + kext parse).

### 1.2 AppleSmartIO2 `__DATA`: no instance global exists

The kext's full `__DATA` (0x998 bytes) is kmod-info + relative method
lists (`q4_sio_data.py`): zero singleton/instance-pointer globals. This
receipts **negatively** that the locator cannot be a static global read —
the instance must be found at runtime via the **metaclass-vtable route**
(staging-geometry §6 step 1: IORegistry walk or vtable-signature scan).
That route is KRW-runnable (the p428 TTBAT walk pattern applies), but it
is a device-session item.

### 1.3 IOSlaveProcessor decoded: 67 functions, AppleASCWrapV6 family

Full adrp-dataflow decode of ISP `__TEXT_EXEC` (`0x20b4` bytes, 67 fns,
`q4_isp_flow.py` → `q4_isp_flow.txt`). Key receipts:

- ISP is **not** a generic "slave processor" wrapper: it is
  `AppleASCWrapV6` (+ SISP/SEP variants) from the `AppleA7IO` source
  tree — the ASC mailbox/register wrap (`getMailboxBulk`,
  `_sispRegisterMap`, `_nmi_ext_irq_mapped`, `idle-ctrl-check`,
  device_memory property).
- **"ASC firmware must be loaded by iBoot"** assert string at
  `0xfffffe000715157e` — the AppleASCWrapV6 initialize path *expects*
  iBoot-preloaded firmware on some variants; the RTBuddy load path is
  the dynamic one (F42's flow).
- All cross-kext calls go through PAC'd `__auth_got` slots
  (`__DATA_CONST+0x7f0..`, entries like `0x8011000003dad7b8`) —
  **statically unresolvable** (runtime-signed), receipting that symbol
  resolution for this chain is device-gated by construction.

### 1.4 RTBuddyFirmware field offset: still open, but bounded

The §6 follow-up (which ISP field holds the per-load RTBuddyFirmware)
remains undecoded: ISP's 67 fns are dominated by register/mailbox
methods, and the firmware-object handoff sits behind the auth-GOT
indirection (1.3). The candidates are now bounded to ISP's
initialization family (the two `AppleASCWrapV6SISP`-metaclass-adjacent
init fns at `0xfffffe00085e8bdc`/`0xfffffe00085e8d20` and the
`AppleASCWrapV6` pair at `0xfffffe00085e9288`/`0xfffffe00085e93f4`).
One more decode pass with the runtime GOT values (device session)
closes it — the static pass has extracted everything the image alone
offers.

### 1.5 The AP-side poster of the request ring (F49 seam)

The F49 primitive's kernel-side target is the **AP-posted request**
(`req->addr` at `[req+0x0]`, descriptor layout receipted in
Q2-correction §1: `+0x0 Owner / +0x8 Style / +0x10 DataVA / +0x18 DataPA /
+0x20 Offset / +0x24 Length / +0x28 CompTime`). The poster is the
AppleSmartIO2 driver family on the AP side (the same shared-buffer
machinery as the staging map). Corrupting `req->addr` in AP memory
before the ASC's request pump (`fn 0x3b90`) pops it = the arbitrary-PA
read. **Where the ring lives in kernel memory is device-gated** — it is
allocated per-channel at runtime (the firmware's `+0x8d0[i]` ring is the
ASC-side mirror of an AP-side IOKit buffer).

## 2. Device-gated queue (for the next KRW session)

**Precondition: REMOVE the `Documents/chain-skip` marker** — it is still
staged from the p438 session and suppresses the chain on plain launch
(p438-run-log "Device state after round 1").

1. **Instance locator walk** (KRW): metaclass-vtable scan / IORegistry
   walk → AppleSmartIO instance → `+0x90` → RTBuddyFirmware `+0x88` →
   staging map kernel VA. Emits: the staged-image VA, whether it is
   still resident post-boot.
2. **Staging-buffer lifetime** (KRW): read `+0x88` and the map length
   after boot completes; then trigger `reconfig-firmware`/`reboot-firmware`
   (Q3's receipted handles) and watch for re-stage-from-disk.
3. **Request-ring reachability** (KRW): locate the AP-side ring buffer
   (per-channel IOKit allocation), verify KRW read/write covers
   `req->addr` while the channel is live.
4. **ISP GOT values**: read the runtime `__auth_got` slots to resolve
   ISP's external calls, closing the RTBuddyFirmware field-offset
   question (§1.4).

All four are single-session items; 1+2 are prerequisites for the F42
patchbay endgame, 3 is the F49 primitive's delivery check, 4 is the
staging-geometry §6 follow-up.

## 3. Status

Q4 static inventory: **CLOSED** (no instance global exists — the locator
is necessarily runtime; ISP is AppleASCWrapV6; all cross-kext binds are
runtime-PAC'd). Q4 device items: **QUEUED** behind p439 (the cursed-race
retype-site spec is the higher-priority device session; both can share
one session if time allows — p439 is userspace-only + pressure, Q4 needs
the chain, so sequence: p439 first, then chain-skip removal + Q4).
