# Trigger-placement census — the vulnerable ep11/retype interleaving on T8150 (27.0.1)

**Date:** 2026-12-31 · **Status:** static census complete `[VERIFIED-disasm]`
(addresses from our own kernelcache decode) · **Tag:**
RECONSTRUCTION-FROM-PUBLIC-PATCH
**Answers:** F46 §8's third open — *which in-kernel path drives the
vulnerable interleaving with attacker-controlled timing* — for the
ctx-pool (ep11→ep10) family; the retype-site placement follows from the
F50/F52 closure (both device geometries negative; the remaining live
surface is the seam).

## 1. The chain, receipted end-to-end on T8150 this session

```
userland Metal app (no entitlements)
  └─ MTLDevice/queue lifecycle (receipted on-device: p429/p430 — app-level
      Metal drives ep10 SET at device-create, ~40 ms bracket; ep11 at
      task death, masked clear)
      └─ AGXDeviceUserClient → IOGPUDeviceUserClient selectors 0..55
          (rowanwang67-corrected table; SlGJNF's exclusion was the
          wrong function — AGXArmFirmwareASC telemetry, +0x203DC shift)
          └─ AGXG18P: AGXSecureGart::registerContextID
              (entry 0xfffffe000857e94c; decode this session)
              ├─ mode flag (0xfffffe000b902e0) bit0 SET →
              │    auth-GOT stubs 0xfffffe00085a0c3c (set) /
              │    0xfffffe00085a0c4c (remove) → braa GOT
              │    0xfffffe0007f39b0 / 0xfffffe0007f39b8 →
              │    XNU IOUAT::setClientContextID /
              │    removeClientContextID (runtime-PAC-resolved)
              │    → pmap_iommu_ioctl 0xBEE0/0xBEE1 → SPTM ep10/ep11
              └─ mode bit0 CLEAR → legacy AGX-internal vtable path
                  (this+0xd0/0xd8 virtuals; no SPTM involvement)
```

## 2. New static receipts (this session's decode)

1. **Kernel-side CTXID census: ZERO direct BL callers.** A full
   `__TEXT_EXEC` BL scan (kernel `0xfffffe000aba4000`, 0x8fc000) over
   `setClientContextID` (0x…b425440), `removeClientContextID`
   (0x…b425580), and `commitUnmaps` (0x…b424554) finds the CTXID pair
   called by **no kernel function directly** — only the six
   `commitUnmaps` sites receipted in ep10 §6a (taskDied `0x…b4243dc`,
   set `0x…b42548c`, remove `0x…b4255c8`, +3 queue-machinery). The
   pair is reached exclusively through the vtable wrapper dispatch
   (`ldr x8,[obj]; ldr x8,[x8,#0x48]; blraa x8, x17=0x5070`) —
   confirming the Q4 §1.3 receipt that kext→kernel binds are
   runtime-PAC'd auth-GOT entries, statically unresolvable.
2. **The AGX-side router is `AGXSecureGart::registerContextID`**
   (entry `0xfffffe000857e94c`, assert-string anchored): a
   register/unregister driver — `this+0x230` holds the current ctx id;
   new id `== -1` fires the remove path, new id `>= 0` fires the set
   path (id stored first, then the call — so the SET is issued with the
   new id, and the REMOVE with the old id read from the field). Both
   paths branch on the global mode byte at `0xfffffe000b902e0`:
   bit0 → IOUAT (SPTM path), bit0 clear → legacy AGX-internal virtuals.
3. **The mode byte is init-time-derived from the accelerator object:**
   the single initializer site (`0xfffffe000854de70`, inside an
   `AGXAccelerator`-family init, entry `0xfffffe000854de1c`) computes
   `mode = (accel + 0x19b58) & 1` — a device/DT property — and stores
   it once at bring-up. Runtime route selection is therefore
   boot-fixed; an attacker cannot flip it (it lives in kernel
   `__DATA`, KRW-writable in principle, but flipping it mid-flight
   would break every subsequent context registration).
4. **The IOUAT-path GOT slots are KRW-readable statics:**
   `0xfffffe0007f39b0` (set) / `0xfffffe0007f39b8` (remove) — the
   auth-GOT stubs `braa` through them. Post-boot they hold
   PAC-signed kernel-text pointers into the IOUAT functions. Two uses:
   (a) a same-boot route-confirmation read (mode=1 receipted iff the
   slots are resolved; unresolved/zero would indicate the legacy
   path — F53-class statics reads, never wedged in 8/8 census runs);
   (b) *timing-witness candidates only* — the slots themselves are
   boot-constant, so they witness route selection, not call times.
   Call-time observation needs the H-region channel (see §4).
5. **The trigger inventory (kernel-side glue, receipted shapes):**
   both CTXID ioctls call `commitUnmaps()` **first** (ep10 §6a),
   then take the per-instance lock, then issue the ioctl — so every
   SET/REMOVE is preceded by a full deferred-unmap drain on the same
   IOUAT instance. This is the ep7/ep9 batch-unmap machinery the
   retype site serializes against.

## 3. Trigger-placement verdict (the answer to F46 §8-3)

**The ctx-pool interleaving (ep11 remove → ep10 set on one ctx slot)
is driven exclusively by AGXSecureGart context register/unregister,
which on this device is routed (boot-fixed) through XNU IOUAT to SPTM.
The attacker-controlled timing paths are:**

| Trigger | Driver | Attacker timing control |
|---|---|---|
| **Ctx create (ep10 SET)** | `MTLCreateSystemDefaultDevice` / Metal device+context bring-up → `registerContextID(id ≥ 0)` | **High** — p429 receipted the SET at device-create in a ~40 ms bracket; an app launches/creates devices at will |
| **Ctx free (ep11 REMOVE)** | Context teardown: device close, process death (taskDied→ep11 per p430's residue + dp30-2), `registerContextID(-1)` | **High at death** (SIGKILL external, p438 receipted); **medium at close** (order is driver-lifecycle-bound) |
| **Interleaving window** | remove → (pool idle) → set: the slot re-claim (find-first-free, §10.8) | **The compressed-claim geometry of p440** — the resident-claim relay drives exactly this path with Mac-side kill→create timing |

**What is NOT attacker-timed on this path:** the ep7/ep9 unmap
batching inside `commitUnmaps` (drains driver-internal queues at
ioctl time — influenced only indirectly via map/unmap churn), and the
GMMU-side schedule entries (system-ctx round-robin — p440's H3
consumption channel, not a trigger we drive).

**Consequence for p440:** the spec's resident-claim relay is
mechanism-correct — its kill→claim sequence drives
`taskDied→ep11` then `device-create→ep10` through exactly the decoded
path, with the route live (mode=1 on this device, per the on-device
p429/p430 receipts of app-driven ep10/ep11). The retype-site
interleaving (F46 §6) has **no app-drivable trigger path** beyond what
F50/F52 already closed: the retype TLBI site fires on
pressure-reclaim, which the app drives only stochastically via
allocation churn — consistent with the F52 negative.

## 4. Observability map (what KRW can see, and when)

- **Route confirmation:** GOT slots `0xfffffe0007f39b0`/`b8` (one
  same-boot read; statics — the transport class that never wedged).
- **ep10/ep11 firing witness:** the F21-decoded side channel — the
  TTBAT slot contents themselves (p428 ttbatmap census) and the
  perCPU `+0x138` ctx-registration table — bracket the relay
  out-of-band (p440 §3 already specs both).
- **The `H` gfx-handoff region** (`H+24` firmware-active ctx,
  `H+32+24*ctx` flush slots, rowanwang67's A15 map — T8150 base
  receipted at `0xfffffe7511120000` in p428) is the *call-time*
  channel: ep7's completion writes `flush_state=1` into `H+32+24*ctx`,
  and the premature-completed bump (F4) is observable as a flush slot
  whose state flips before the firmware's MMIO confirmation. This is
  the only in-window timing witness for the interleaving — and it is
  an SPTM-region static read, same transport class as the TTBAT
  census.
- **AGX debug-log mask OR (rowanwang67's A15 receipt)**: the IOUAT
  debug byte gates per-call log lines on this family; on T8150 the
  mask global is the same `0xfffffe000b8b2a80`-family static —
  a one-qword KRW write would enable per-call kernel logging of every
  SET/REMOVE ioctl. **[HYPOTHESIS] on T8150 — needs the exact T8150
  mask address before use; rowanwang67's receipt is A15.** Flagged as
  a p440 round-2 candidate witness, not a dependency.

## 5. Open items handed to the device queue

1. **GOT route read** (one read, same boot as any p440 census): if
   slots resolved → mode=1 confirmed statically on-hardware; if zero →
   the legacy path is live and the p429/p430 ep10/ep11 receipts would
   need re-adjudication (unlikely — the on-device brackets already
   receipted app-driven SET/REMOVE).
2. **H-region flush-slot census** (add to p440 census sessions):
   `H+24` (active ctx) + the 65 flush slots around the relay — the
   in-window witness for H3 and the F4 premature-completed oracle on
   this device.
3. **T8150 IOUAT debug-mask address** (static): one adrp xref session
   from the kernel-side debug-gate byte (`0xfffffe000b8b2a88`,
   receipted in the set/remove disasm heads: `ldrb w8,[x8,#0xa88]` —
   the exact mask byte is the `+0xa88` target family). The set/remove
   prologues both read it (`tbz w8,#1` → skip the debug log call), so
   **bit1 of the byte at `0xfffffe000b8b2a88` gates the per-call
   IOUAT log on T8150** — a KRW OR-write would light up every
   SET/REMOVE with a kernel log line, the cheapest call-time witness
   on the table. Same class as the rowanwang67 A15 receipt; the
   address is now T8150-receipted from this session's disasm.

## 6. Method note

All addresses this session from our own decode of the 24A446
kernelcache (fileset-entry walk: `com.apple.kernel` at container
`0x8000`, AGXG18P at `0x11f140`; string anchors + adrp/add xref +
`pacibsp` walk-back per repo convention). The rowanwang67 A15
reconstruction was used only as a *naming* cross-check for
`AGXSecureGart::registerContextID`; every T8150 address above is
ours. Scripts: `/tmp/opencode/tp_ctxid*.py`.
