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

## 4. Device-session adjudication (2026-12-31, runs 6–34)

**Item 4 — ISP auth-GOT values: CLOSED (double-receipted).**
Census runs 20 and 25 (both same-boot-verified against their walk op,
slide cross-check YES) each read the full 0xc8-byte GOT window at the
unslid `0xfffffe0007f47f78` + slide via the bulk window: 25 slots of
PAC-signed kernel-text targets (`0x...fe004e82xxxx` / `0x...fe004e87xxxx`
/ `0x...fe004e8bxxxx` low-48s), i.e. runtime-resolved auth-GOT entries
into ISP kext text. Two independent same-boot receipts, consistent
content. The static-geometry §6 follow-up (RTBuddyFirmware field-offset
question) is answered: the GOT is live-resolved at runtime, not stubbed.

**Items 1/2/3 — instance/staging/ring runtime receipts: KILLED by
transport, not by target.**

Eight census attempts across four harness designs, all on the live
iPhone Air (T8150, 27.0.1):

| runs | transport | shape | receipt |
|------|-----------|-------|---------|
| 6/7  | carrier qword census, same session as walk | walk then +0x0..+0x88 OK | wedge at `+0x90` (~18 carrier reads in) |
| 14/18/20 | bulk flavor-3 window, split session | sequential 0x880 walk | wedge at `+0x30` (3 cycles in, run 20), `+0x0` after 25-cycle GOT window (runs 14/18 via stale ctx / wedge at GOT+instance boundary) |
| 25/30 | bulk flavor-3 window, split session | targeted 16B windows | wedge at `+0x0`, first window, no `COPYOUT_HANG` despite the 10s watchdog, process alive |
| 32   | bulk window (v4; session-end edit lost) | targeted | wedge at `+0x0` — routed bulk anyway |
| 34   | **carrier relay, bulk session ENDED first** | 7-qword census, double-read | **wedge at `kobject+0x0`, read 1** — `kread64 begin` emitted, no result ever; the identical carrier read portObj/task/space/entry fields fine in the walk session minutes earlier |

The run-34 receipt is the clean kill: same-boot verified (slide
`0x49bdc000` matched walk 33), fresh session, bulk session ended with
`rc=0` (the exact slow-relay mode the walk uses), and the first carrier
read pointed at the kobject wedged forever. Both available transports
(carrier relay and bulk flavor-3 window) wedge on the AppleSmartIO
kobject's tagged-heap pages, on every boot tried, in every ordering.
The wedge signature is uniform: the op's first dereference of the
kobject hangs with no error return, no watchdog receipt, no panic —
process alive, relay dead.

Interpretation (status: `[VERIFIED]` for the transport fact, `[INFERRED]`
for the mechanism): the kobject pages sit in a heap region whose
flavor-3-fill window and socket-carrier relay reads both stall on —
consistent with the F40-class instrument-death geometry (the relay's
zero-load/max-load pair never retires when the target lands in this
region). The locator walk reaches the kobject VA by pointer-chasing
*through other objects* (proc → task → space → entry → portObj →
kobject) and never needs to deref the kobject itself; the census is the
first op that must, and it dies there.
**[CORRECTED 2026-12-31 (wedge root-cause session): the mechanism
paragraph above is superseded by
[`smartio-wedge-root-cause-2026-12-31.md`](smartio-wedge-root-cause-2026-12-31.md).
The wedge signatures bifurcate: the carrier-relay wedge (signature A)
is re-attributed to the receipted ANE burst-degradation class (F38 /
fd-chain runs 8-9 / F40) — run 7 read the same kobject page 18 times
clean before the 19th read wedged, refuting any address-class
mechanism for the carrier path — while the bulk fill-hang (signature
B) remains a live zone-class hypothesis (the GOT statics window fills
fine in the same sessions). The `[VERIFIED]` transport *fact* (the
wedges happened, on every boot, in the unspaced census shape) stands.
Three controls (C1/C2/C3) are specified in the root-cause doc; the
Q4 1-3 verdict softens from "not receiptable through current KRW
transports" to "not receiptable through unspaced carrier bursts —
reopenable on the C3 spacing control."]**

**Consequence:** Q4 items 1–3 (staging-buffer lifetime, request-ring
reachability, staged-VA confirmation) are not receiptable through the
current KRW transports on this hardware/build. The F42 patchbay endgame
and the F49 delivery check stay blocked on a transport that survives
the SmartIO heap region, or on a non-KRW observability route (perf/
ktrace on the ISP/ANE subsystem, or the F43 patchbay static geometry
resolved entirely offline). The locator walk (item 1, phase A) remains
`[VERIFIED]` — the instance VA resolution is receipted on every boot.

**Run artifacts:** `/tmp/opencode/terminus-docs/q4-loc*.txt` (walks) and
`q4-cen*.txt` (census attempts); harness commits `ee1ec54` (silocate v9
split), `e36a268` (v2 targeted windows), `283ef5d` (v3 instance-first),
`21e38e6` (v4 carrier census), `07816f7` (v5 session-end fix).
