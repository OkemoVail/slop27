# Cross-reference: dunkeyyfong/ios27-sptm-agx-uat-race (2026-12-31)

**Repo:** `github.com/dunkeyyfong/ios27-sptm-agx-uat-race`
**Commits:** `c57acc6` (initial) + `19dd3f5` ("up poc sptm"), both Dec 29 2026
**SoC:** A17 Pro / T8130 (`sptm.t8122`), iPhone16,2 / 24A446
**Status:** static analysis only; no on-device receipts; PoC skeleton with
placeholder IOKit selectors

All raw sources fetched and read this session. This doc is a comparison
against our T8150 corpus and a list of actionable pulls.

---

## 1. Architecture alignment — independently confirmed

The same structural findings, different SoC, different analyst:

| Finding | Their T8130 address | Our T8150 address | Match? |
|---|---|---|---|
| AGX mode-flag byte (bit0 = IOUAT path) | `0xfffffff00B3F5DE8` | `0xfffffe000b902e0` | Same pattern, different base (T8130 static base `0xfffffff000000000` vs T8150 fileset base `0xfffffe000700c000`) |
| removeClientContextID | `0xfffffff00AFAB72C` | `0xfffffe000b425580` | Same function shape (ioctl 0xBEE1, commitUnmaps first) |
| setClientContextID | `0xfffffff00AFAB5EC` | `0xfffffe000b425440` | Same |
| AGX context-ID router | `AGXGartG16::setContextID` vtable+0x80, `0xfffffff0083B6A4C` | `AGXSecureGart::registerContextID`, `0xfffffe000857e94c` | Same role; class name differs (G16P vs G18P) but identical two-branch pattern |
| `H` global pointer | `0xfffffff0270921B8` | T8150 not yet mapped (SPTM VA base differs) | Same pattern |
| `ttbat_lock` offset in `H` | `+0x60` | Same offset expected (structurally identical) | Consistent |
| `context_id = 0xFFFF` dead-slot marker | Confirmed | Confirmed (ep10 §6a) | Identical |

**Verdict:** Two independent static analyses on two different SoCs (A17/T8130
and A19/T8150) reach the same structural conclusion — the SPTM UAT path has
exactly one lock (`ttbat_lock` at `H+0x60`) that does not participate in the
AGX RTK Dekker protocol, and 27.2 adds the missing half. This is strong
corroboration that the pattern is SoC-independent within the family.

---

## 2. What they have that we don't

### 2.1 AGX RTK firmware analysis (Dekker lock)

Their `armfw_g16p.im4p` decode:
- `__rtk_mmu_uat_idle` / `wake` / `flush_request` in `__gxf_code`
- Dekker lock at `state_object + 0x10`: `flag[0]` (u8), `flag[1]` (u8),
  `turn` (u32) — peer 1 is the RTK side, peer 0 is the vacant seat
- `state_object` loaded from `__gxf_data + 0x1F0`
- RTK mutates `state + 0x638`, `+0x11`, `+0x14` under the Dekker lock

We have not done RTK-side analysis on T8150 at all. The `armfw_g18p.im4p`
(or whatever the G18P RTK blob is called) is a gap in our corpus.

**Action:** The p440 H3 channel (firmware-side flush-state writes) goes
through exactly this path — the `__rtk_mmu_uat_idle`/`wake` pair writes the
flush completion state to `H+24` and the per-slot flush slots at
`H+32+24*ctx`. Knowing the T8150 Dekker lock addresses confirms whether our
C3 observer sees the firmware-side writes or only the SPTM-side ones.

### 2.2 27.2 diff (binary level)

Their diff is more granular than our "Apple added Dekker locks in 27.2":
- Three new strings confirmed: `uat_dekkerlock_lock`,
  `uat_dekker_gate_lock`, `uat_sync_outer_tlb_sapt_flush`
- Six mutated UAT functions: ep11 (remove_ctx_id), ep7
  (prepare_fw_unmap_continue), ep9 (get_root_table_paddr), +3
- Dekker timeout constant: `0x3D40` = 15,680 ticks
- Three distinct insertion deltas (`+0x964`, `+0xA90`, `+0xBC4`) →
  code inserted in three places, not one contiguous blob
- `verify-gmmu-tlbis-at-sync` DeviceTree property added
- Payload size **unchanged** (1,212,448 bytes) — new code fits in
  existing padding

We have the 24B119 SPTM blob on disk (the corpus includes both 24A446 and
27.2 builds) but haven't run our own diff. The T8150 diff would confirm the
same three deltas and the same insertion sites on our SoC.

**Action:** Run our own T8150 24A446 vs 24B119 diff for the SPTM blob
(low-priority — the pattern is confirmed by the T8130 diff; we'd only need
it if the T8150 diff shows a *different* insertion pattern, which would
indicate SoC-specific SPTM builds).

### 2.3 Telemetry counters as a read-only race detector

Three sysctl counters, read-only, no KRW needed:
- `kern.sptm.event_counters.UAT_UNMAP_MARKED` — unmap requested
- `kern.sptm.event_counters.UAT_UNMAP_PROCESSED` — SPTM validated & applied
- `kern.sptm.event_counters.UAT_UNMAP_UNMARKED` — request withdrawn/task died

A drift (`MARKED - PROCESSED - UNMARKED > 0`) means slots left in flight —
the cheapest possible race signal, no transport dependency.

**Action:** Add to p440 witness list as W4 (sysctl race detector).
Pre-KRW signal; works even on sessions where the carriage degrades.

### 2.4 PoC harness structure

Their `sptm_race_poc.c` is a 3-thread skeleton:
- Thread A: GPU queue churn (create/delete via IOKit, placeholder selectors)
- Thread B: GPU idle/wake cycle (Metal no-op command buffers)
- Thread C: KRW observer polling `ttbat_lock` + `ctx_id`
- Checkpoint-based panic detection (writes magic file before racing,
  removes on clean exit; leftover = previous run panicked)
- Post-flight anomaly checks (enabled byte, ttbat drift, ctx_id
  consistency)
- IOKit selectors are `0x0000..0x0005` **placeholders** — the
  IOGPUFamily `IOExternalMethodDispatch` table enumeration is listed as
  an open community question

The observer structure (poll two words, count events, compare baseline) is
directly adaptable to our p440 census — our observer would poll the TTBAT
slots or the H-region flush slots instead of `ttbat_lock`/`ctx_id`, but
the checkpoint/panic-detection pattern is the same.

**Action:** Adapt the checkpoint and observer structure for p440 round 1.
The panic-detection checkpoint is especially relevant because p440's K3
kill criterion is "three consecutive panics" — the checkpoint file
surviving across reboots (since it lives on the data partition) makes this
automatic.

### 2.5 Their open questions that we've already answered

| Their question | Our answer |
|---|---|
| Exact `IOGPUDeviceUserClient` selectors | Not needed for p440 — we use Metal.app lifecycle (p429/p430 receipted), not raw IOKit calls |
| Reliable userland trigger for GPU idle/wake | Metal no-op command buffers → `waitUntilCompleted` is the p429-tested path |
| How to keep SPTM assertions satisfied during winning interleaving | p440's H3 consumption channel: observe the flush-slot state, not drive the race to completion |
| Whether `state_object` and `H` alias | Not yet checked on T8150 — RTK firmware analysis gap (§2.1) |

---

## 3. What we have that they don't

1. **On-device receipts** — p429 (app-driven ep10 SET, ~40 ms bracket),
   p430 (task-death ep11 residue), F38/F40/F53 (transport characterisation),
   the full Q4 SmartIO census with 12 wedge receipts. dunkeyyfong is
   static-only.

2. **T8150-specific addresses** from our own kernelcache decode:
   the AGXG18P mode flag at `0xfffffe000b902e0`, the `registerContextID`
   entry at `0xfffffe000857e94c`, the IOUAT debug-mask byte at
   `0xfffffe000b8b2a88`, and the GOT witness slots at
   `0xfffffe0007f39b0`/`b8`.

3. **The Terminus KRW binding** — our `krw.m` / `probe_plan.m` is the
   working transport; theirs is `__attribute__((weak))` stubs.

4. **The p440 resident-claim relay spec** — explicit five gates,
   explicit kill criteria (including the spacing protocol from the F54
   wedge root-cause), H1/H2/H3 channels, and a concrete device-work plan.

5. **The wedge physics** — the F54 signature bifurcation and C1–C3
   controls, which directly determine whether the p440 census sessions
   survive at all.

---

## 4. Actionable pulls into slop27

### Immediate (add to p440 witness list)

- **W4: sysctl telemetry race detector** — `kern.sptm.event_counters.UAT_UNMAP_*`
  polled before/after the relay. A MARKED−PROCESSED−UNMARKED drift is a
  pre-KRW signal that the interleaving hit. No transport dependency. Add
  to p440 spec §3.

### Medium (next device session or static follow-up)

- **T8150 RTK firmware Dekker lock census** — locate `armfw_g18p.im4p`,
  decode `__gxf_code` for `__rtk_mmu_uat_idle`/`wake`/`flush_request`,
  confirm the Dekker lock layout and peer assignment on our SoC.
  Needed for the p440 H3 channel's firmware-side write witness.

- **T8150 SPTM 24A446 vs 24B119 diff** — confirm the three insertion
  deltas and the six mutated functions on our SoC (low-priority; the
  T8130 diff already confirms the pattern; only needed if the T8150
  diff diverges).

### Template (adapt for p440 round 1)

- **Checkpoint-based panic detection** — the `PANIC_CHECKPOINT_MAGIC`
  file survives a panic+reboot on the data partition, so p440's K3
  (three consecutive panics) is automatically counted across runs.
  Adapt the write-on-start/remove-on-clean-exit pattern.

- **Observer thread polling pattern** — replace `ttbat_lock`/`ctx_id`
  with the TTBAT slot contents or H-region flush slots; the
  event-counting and baseline-comparison logic transfers directly.

### Not pulling

- Their placeholder IOKit selectors — we use the Metal.app path
  (p429 receipted), not raw `IOConnectCallScalarMethod`.
- Their T8130 addresses — our T8150 decode is complete for the
  kernel/kext side.
- The `AGXGartG16` class name — ours is `AGXSecureGart` / `AGXG18P`;
  the G16P→G18P class rename is expected across SoC generations.

---

## 5. Risks and caveats

- **The `H+0x648`/`+0x638` alias question** (their §4.2, §7): their T8130
  analysis can't confirm whether the 27.2 gate flag at `H+0x648` is the
  same word RTK writes at `state+0x638` — in 27.0.1 the offset `+0x638`
  falls inside an unrelated context struct. If the alias is real, both
  domains touch the same word under different locks; if it's a
  coincidence, they touch different objects and the lock gap is in the
  *protocol*, not in the *memory*. This is their single most important
  open question. For T8150 we'd need to resolve it independently if
  we ever chase the RTK-side path.

- **Their `slot_array` offset inconsistency** (`+0x78` vs `+0x148`,
  self-flagged ❓) — all other rows shift uniformly by `+0x10`. This is
  likely a transcription error in their notes, not a real layout
  difference. Not actionable for us unless we decode the T8150 `H` object.

- **Their IOKit selectors are placeholders** — the PoC harness won't
  actually drive the race without real selector indexes. Our Metal.app
  path (p429) bypasses this.

- **Their AGX blob split** (two equal `0x129D90` spans, self-flagged ❓)
  — likely a measurement artifact. Their RTK firmware function addresses
  should still be correct (assert-string-anchored).

---

## 6. Method note

All dunkeyyfong content was fetched from
`raw.githubusercontent.com/dunkeyyfong/ios27-sptm-agx-uat-race/main/`
on 2026-12-31. The README was read in full; analysis files
(`sptm_diff_summary.md`, `kernel_path_offsets.md`) and PoC files
(`sptm_race_poc.c`, `sptm_poc.h`, `trigger_gpu_queue.c`,
`krw_baseline.c`, `poc/README.md`) were fetched and read. The scripts
and gitignore were not fetched (non-substantive). No Apple binaries
were downloaded.
