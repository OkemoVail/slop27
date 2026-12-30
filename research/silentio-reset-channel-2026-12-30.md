# silentIO Q3 — reset channel / re-load geometry (2026-12-30, night session)

**Tag: INTEGRATION** — integration of a public technique (silentIO/SmartIO as published,
per the 2026-12-30 public confirmation and the qualification doc). The RTBuddy/SmartIO
reset-channel decode below is our original instruction-level RE on our own corpus.

Target: iPhone18,4 / T8150, 27.0.1 (24A446). Kernelcache / DT receipts per section.
Companion docs: Q1 [silentio-staging-geometry-2026-12-30.md](silentio-staging-geometry-2026-12-30.md),
Q2 [silentio-dma-gadget-2026-12-30.md](silentio-dma-gadget-2026-12-30.md).

Q3 asks: how do we get the ASC to (re)boot the modified firmware without panicking the
system?

- (a) Does patchbay corruption alone get applied on a *natural* re-init — does anything
  trigger RTBuddy re-bootstrap of SmartIO at runtime, or is bring-up strictly
  boot-time-once?
- (b) If re-bootstrap is needed, what's the trigger surface from kernel context (RTBuddy
  API for restarting a coprocessor) and what are the side effects?
- (c) What does the ASC do on boot with a corrupted patchbay recipe — does the coproc
  verify its image after handoff (the AP-side validation logger is dead per F43, but the
  coproc-side story was open)?

## 1. RTBuddy power-control surface (kernelcache receipts)

### 1.1 Force power off / power on APIs exist and are driver-callable

- `RTBuddy::_forcePowerOff` style fn at `0xfffffe000a8fa2f8`: logs
  `"RTBuddy force power off initiated by client driver"` (string `0xb578a1`), asserts
  `powerOn()/powerOff() == kIOReturnSuccess` via `_changePowerState`
  (`0xfffffe000a91e3e8`, `RTBuddy.cpp` lines 0x2ef/0x305 — symbols recovered from the
  assert thunks), sets power state to **3** at `RTBuddy+0xc8` (halt messaging) and
  `+0x158` (runtime state), then drives PMIC power-off via the object at `+0xb0`
  (vtable `+0x5e0` call).
- Zero `bl` callers in-kext for the force-power-off fn — it is **vtable-dispatched**
  (IOKit method table), reachable from client drivers / user clients, not from plain
  kext code.
- Power-on entry at `0xfffffe000a903d70` (`reboot-firmware` consumer B): guarded by the
  workloop gate (`+0x378` vtable call = `getWorkLoop()->inGate` style check), reads
  `+0x4d8` slot — when the coproc is not running it invokes the **load** path: it calls
  the `+0x4d8` method with state 3, then if a firmware handle exists at `+0x21e8` **and
  `reboot-firmware` (`+0x113`) is set**, releases the handle (`0xa8f6618` nulls
  `+0x21e8`) and proceeds to the `+0x5e8` vtable call (the re-load / power-up entry,
  per the `setPowerState`/`setPowerPolicy` assert-thunk cluster at `0xa91e2f0+`).

### 1.2 `reconfig-firmware` / `reboot-firmware` semantics (both consumers decoded)

Flag reads (DT-config parser `0xfffffe000a8fc558`, full decode):

| property | field | consumer behavior |
|---|---|---|
| `power-managed` | `+0x106` | mutually exclusive with `user-power-managed` (assert `0xb57eea`) |
| `user-power-managed` | `+0x107` | runtime power control by user activity |
| `automatic-rail-gating-enabled` | `+0x108` | used by power-state fn `0xa8fa4c0` |
| `dont-power-on` | `+0x109` | skips power-on at start |
| `watchdog-enable` | `+0x10c` | watchdog config |
| `reconfig-firmware` | `+0x10d` | consumer A `0xa8f62c8`: **gate only** — when set, skips the post-load `+0x4d8` state-set; consumer B `0xa8f7bc4`: when set, tail-calls vtable `+0x6a0` (reconfig dispatch) instead of normal state settle |
| `shutdown-sleep` | `+0x10f` | sleep behavior |
| `reboot-firmware` | `+0x113` | consumer A `0xa8f80ec`: after load, if set, releases the fw handle (`+0x21e8→0`) via `0xa8f6618` and skips endpoint teardown path; consumer B `0xa903ddc`: in the power-on entry, if a fw handle is retained and the flag is set, force release + re-load |
| `ap-recoverable-panics` | `+0x114` | in power-state fn `0xa8fa4c0`: when set, after the state change the AP sleeps 1000 ms (`mov w0,#0x3e8; bl` at `0xa8fa680`) and takes an early return — coproc death is *absorbed* rather than propagated to a panic |

### 1.3 The re-load fork

Power-on (`0xa903d70`) semantics, receipted:

- Firmware handle at `RTBuddy+0x21e8` retained across power-off when
  `reboot-firmware` is absent → power-on reuses the **already-copied image**; no
  `writeBackPatchBay`, no `copyToTarget` rerun.
- `reboot-firmware` set → handle released at power-off, so power-on re-runs the full
  load: `_attemptFirmwareLoad` (assert xref `0xa91df34`, fn `0xa91dec4`) →
  `loadFirmware` → `_loadFirmwareGated` (`0xa91e1ac` — decodes as
  "Selected firmware does not match the target IOP" assert + `callPatchbayCallback`
  chain) → `writeBackPatchBay` → `copyToTarget`.
- `writeBackPatchBay` (`0xfffffe000a9081cc`) itself has **zero `bl` callers** — it is
  reached only via the vtable-dispatched load chain, i.e. only from
  `_loadFirmwareGated`'s dispatch. The chain is strictly: kext start (or a
  `reboot-firmware`-gated runtime re-load) → patchbay apply → copy.

## 2. DeviceTree receipts (dt.dec, iop-sio-nub node)

SmartIO's nub (`iop-sio-nub`, `@` `0x26ffc` region):

- `no-firmware-service` (present)
- `user-power-managed` (present)
- `power-managed` **absent**, `dont-power-on` absent, `reconfig-firmware` absent,
  `reboot-firmware` **absent** (only the ISP nub `iop-isp-nub` carries it), 
  `ap-recoverable-panics` only on ISP.

Consequences for SmartIO:

1. **No-firmware-service + user-power-managed** → the SIO coproc power-cycles at
   runtime with user-client activity, but **the staged image is copied once** — power-on
   reuses the retained handle. Patchbay corruption after boot is *not* re-applied on
   SIO power cycles.
2. No `reboot-firmware` on the SIO nub → the runtime re-load fork (the one that would
   re-run `writeBackPatchBay`) is **not DT-enabled for SmartIO** in this build. The
   KRW-relevant reset channel is therefore *not* the SIO power cycle.

## 2.1 The b3-division receipt (identity check for the cursed-race queue)

For completeness in the same register: `reboot-firmware` exists on **iop-isp-nub only**
(DT `0x3878c` region); `ap-recoverable-panics` likewise ISP-only. The RTBuddy
power/re-load machinery receipted here is shared by all rtbuddy-v2 nubs, and the same
`user-power-managed` + `no-firmware-service` combination appears on `iop-dcp-nub` and
others. Any cursed-race plan that needs a coproc hard reset without full-AP panic can
use this receipt as the reset-channel baseline.

## 3. Q3(c) — coproc-side image verification: NONE

`SmartIO.dec` full-image verification census (27,168 insns, 154 symbols):

- **Zero image-verification primitives**: no CRC, no hash, no checksum, no
  self-measure over the running image. The only "valid" hits are runtime argument
  validation strings ("Fifo size request not valid", "ShimType %lu is not valid",
  "MMU invalid page size", etc.).
- `_rtk_data_uuid` exists (`0x650`) but is size-0 / informational, consistent with the
  F43 finding that the AP-side logger is dead.
- The MMU init ("MMU invalid page size" at `0x1c7e4`) is standard RTKit bring-up — it
  configures translation, it does not verify image content.

**Verdict (c):** the coproc boots whatever bytes the AP copied, with no content
verification on either side of the handoff. The F42 patchbay seam + F43 gadget has no
post-boot validation barrier.

## 4. Q3 verdict

**Reset channel receipted; SIO power cycle is NOT the injection window.**

- (a) **No natural re-init on the SIO nub.** `writeBackPatchBay` is only reached via the
  vtable-dispatched load chain (kext start, or the `reboot-firmware`-gated re-load
  fork). SIO has no `reboot-firmware` DT prop → its power cycles reuse the
  already-copied image. Bring-up is boot-time-once for SIO on this build.
- (b) **The reset channel exists and is driver-callable**, but the useful knob is not
  the SIO power cycle: `reboot-firmware`-gated re-load (release handle at power-off →
  full load chain at power-on) re-runs `writeBackPatchBay` → `copyToTarget`. From
  kernel context, the trigger surface is the RTBuddy vtable methods
  (`_forcePowerOff` via vtable, power-on entry `0xa903d70`) plus the `reboot-firmware`
  flag (a KRW-writable bool at `RTBuddy+0x113` if the RTBuddy object is located).
  Side effects: coproc outage for the load duration (~ms); with
  `ap-recoverable-penics` semantics as reference, a failing boot is absorbed on
  ISP-like nubs — but SIO lacks the prop, so a corrupted-image boot failure on SIO
  would need the failure to be survivable (see open question below).
- (c) **No coproc-side image verification** — zero verification code in `SmartIO.dec`.

**For the integration endgame (rank-lowered per the 2026-12-30 reprioritization):**
the injection window is the staged-image recipe corruption *before the one load that
matters*. Since SIO bring-up is boot-time-once, a post-boot KRW write into the staged
patchbay is only consumed at the next full re-load — which SIO won't do naturally. The
practical seam from a post-boot KRW position is therefore either (i) flip
`reboot-firmware` at `RTBuddy+0x113` on the SIO nub (KRW bool write) and force a power
cycle, re-running the load chain with our recipe; or (ii) target a nub that naturally
re-loads. Route (i) needs the RTBuddy object address (KRW-reachable via IOKit registry
walk) — deferred to the Q4 KRW-inventory check, along with whether the post-boot
staged buffer even persists until a re-load is triggered (staging-lifetime question,
device-gated).

**Open (device-gated):** staging-buffer lifetime after the boot-time load; whether a
SIO boot failure with a corrupted recipe is system-survivable (SIO lacks
`ap-recoverable-panics`); patch-apply vs first-DMA-op timing.

## Receipt index

- RTBuddy kext load-command/segment geometry: `/tmp/opencode/q3_powerfns.py` output
- Force-power-off decode: `q3_decode.py` (fn `0xfffffe000a8fa2f8`)
- DT-config parser decode: `q3_parser.py`/`q3_parser2.py`/`q3_parser3.py`
  (fn `0xfffffe000a8fc558`; flags → fields `+0x100..+0x148`)
- Consumer decodes: `q3_cons_decode.py` (A `0xa8f62c8`, B `0xa8f7bc4`+leaf `0xa8f7bc4`,
  A `0xa8f80ec`, B `0xa903d70`), `q3_final.py` (leaf, assert-thunk cluster
  `0xa91e3e8+`, arp power-state fn `0xa8fa4c0`), `q3_more.py` (`0xa8f6618`)
- writeBackPatchBay caller census: `q3_calltree.py` (zero bl callers)
- Load-chain assert-naming: `q3_chain.py` (`_loadFirmwareGated` `0xa91e1ac`,
  `_attemptFirmwareLoad` fn `0xa91dec4`)
- DT property census: `q3_dt_props.py` (iop-sio-nub: user-power-managed +
  no-firmware-service; reboot-firmware ISP-only)
- SmartIO firmware verification census: `q3_fwverify.py` (zero verify primitives)
