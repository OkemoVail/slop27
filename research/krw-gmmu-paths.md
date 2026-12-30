# GPU-side GMMU TLB-Invalidation Submission Paths on iOS 27.0.1 (iPhone18,4 / T8150) — Public-Source Survey for KRW Attack-Surface Analysis

**Scope:** read-only literature research on public repositories and papers. No exploit development, no firmware downloads, no device access. Characterizes, per public sources: how GMMU invalidations are submitted, what controls their timing/ranges, whether a CPU-side (or KRW-assisted) attacker can influence them, and what the second-party SPTM↔GMMU coordination looks like.

**Date of research:** 2026-12-30. **Method:** websearch + webfetch of public GitHub repositories and arXiv. Every claim below carries a provenance label:

- **[FETCHED]** — the containing document was fetched in full via webfetch during this session and the claim was read directly in it.
- **[SEARCH-EXCERPT]** — the claim appeared in a websearch result snippet; the containing document was *not* fetched in full. Treat as lower confidence.
- **[INFERRED]** — a source's own inference/hypothesis, reproduced as such (not established fact).

A note on source reliability: all primary repos are independent third-party reverse-engineering efforts, several self-labeled as AI-generated (the Ping-2o/duper-cves swarm docs; the sptm-dart-diff repo description says "analysis by Claude Opus 5.5"). None of this is Apple-verified. Where sources disagree, the disagreement is recorded rather than resolved.

---

## 0. Executive summary

1. **The second party in the race is the GPU's GMMU TLBI engine, driven by GFX/RTK firmware** — not another CPU. Multiple independent repos converge on this from independent string/disassembly evidence on different SoCs (T8150, T8130, T8140, T8110, d94ap).
2. **GMMU invalidations are software-issued, asynchronous, and never waited on in 27.0.1.** SPTM's *own* PE TLBI sequence is architecturally correct (`DSB OSHST → TLBI …OSNXS → DSB OSHNXS`); the GMMU is outside that shareability domain, is not covered by any PE TLBI on these SoCs, and completion is only observable via a DT-described register/bit pair the pre-fix code never reads.
3. **Retype operations do trigger GMMU TLBIs of the retyped range** (`perform_gmmu_tlbi_if_needed`, `issue-gmmu-tlbis-at-retype=1`) — the structural same-range collision hypothesis is supported by strings present in *both* pre-fix and post-fix builds; what 27.2 adds is (gated) *verification*, not issuance.
4. **The 27.2 "fix" is DeviceTree-gated off on every device whose tree public researchers have parsed** (`verify-gmmu-tlbis-at-sync` absent on d94ap and t8140 across 27.0.x/27.2/27.3), so the Dekker gate/verify path is inert there.
5. **CPU-side influence is well-supported statically**: a normal Metal app (and a fortiori a GL1/KRW attacker) can drive both sides — SPTM UAT mutations via unmap/re-back selectors, and GMMU invalidation pressure via its own unmaps and command-buffer submission. On-device testing (one public report) shows the race triggers at 93.75% but **SAPT hardware blocks every stale access** (AccessRevoked, 0/64 stale samples), making the stale-translation path a SAPT question, not a TLBI question, on that hardware.

---

## 1. SlGJNF/iOS27.0.1-SPTM-Research (T8150 / iPhone18,4 — the exact target device)

**Provenance: [FETCHED]** — full README fetched from `github.com/SlGJNF/iOS27.0.1-SPTM-Research` (4 commits, 95 stars; repo also mirrored as `IvanIVGrozny/iOS27.0.1-SPTM-Research` with identical content seen in search results, **[SEARCH-EXCERPT]** for the mirror).

### 1.1 Corpus

- Compares SPTM `Firmware/sptm.t8150.release.im4p` across 27.0.1 (`24A446`, SPTM-820.40.18), 27.2b1 (`24B5084k`, SPTM-820.40.18), 27.2b3 (`24B5099f`, SPTM-820.40.23).
- **Key observation:** 27.0.1 and 27.2b1 ship a *byte-identical* SPTM image on T8150 [**CORRECTED 2026-12-30: FALSE — 27.0.1 is `SPTM-820.0.22`, b1 is `820.40.18`; independently decoded. The b1→b3 delta described below (+3,320 B `__text`; `dmb ish` 3→27, i.e. +24 full barriers) remains accurate for the fix.]**; the whole delta is b1→b3 (+3,320 B `__text`; `dmb ish` 3→27, i.e. +24 full barriers).

### 1.2 The GMMU TLBI engine and the new string surface

21 strings added in b3, including the full GMMU cluster:

```
uat_sync_outer_tlb_sapt_flush      verify-gmmu-tlbis-at-sync / gmmu-tlbis-at-retype
uat_dekkerlock_lock / uat_dekker_gate_lock
gmmu-tlbi-verification-reg / gmmu-tlbi-verification-bit
"%s: Failed to verify TLBI"  "%s: The GMMU TLBI verification register should be 8B-aligned"
"%s: UAT Dekker {lock,gate} acquisition timed out after %llu ns (spun for %llu cycles)"
```

### 1.3 The 209-string cluster around the gate-release function

The function containing the gate release (`0xfffffff0270cbecc`) references **209 strings**, including: `/arm-io/sgx`, `agx-address-space-mgmt-mode`, `issue-gmmu-tlbis-at-retype`, `verify-gmmu-tlbis-at-sync`, `gfx-shared-region-base`, `gfx-shared-l2-region-base`, `gmmu-tlbi-verification-reg`, `gmmu-tlbi-verification-bit`, `gpu-region-base/size`, `gfx-handoff-base/size`, `/arm-io/sapt`, `uat_bootstrap_parse_dt`. **[FETCHED §6]**

> Repo's conclusion **[INFERRED by source]**: "The gate serialises SPTM against the GPU's GMMU TLBI engine. It is not another CPU in SPTM — b1 contains zero occurrences of `uat_dekker` anywhere."

### 1.4 How GPU-side invalidations are triggered/observed (per this repo)

- `verify-gmmu-tlbis-at-sync` and `gmmu-tlbis-at-retype` are **device-tree/boot properties**; a third string — `verify-gmmu-tlbis-at-sync is enabled but gmmu-tlbi-verification-reg is not set` — makes the dependency explicit. **[FETCHED §7]**
- **Verification is opt-in** (DT-gated); `Failed to verify TLBI` is a debug/engineering panic, "consistent with a researcher observing it on a device provisioned with the boot property set." **[FETCHED §7]**
- The gate: one byte at per-CPU state +0x91, bit 0; exactly five test sites (the five guarded functions: `sptm_uat_remove_ctx_id`, `sapt_update_permissions_uat_unmap_sync`, `sptm_uat_prepare_fw_unmap_continue`, `uat_state_get_root_table_paddr` + one more) and one clear site. Spin deadline `now + 0x30d40` = 200,000 ticks ≈ **8.33 ms** at 24 MHz — a millisecond-scale budget the repo reads as evidence the guarded section can be held for genuinely long periods. **[FETCHED §5]**
- The bug shape (repo's model, **[INFERRED by source]**): in b1 the guarded region was `write PTE` → *GPU GMMU TLBI can complete here* → `issue TLBI (uat_sync_outer_tlb_sapt_flush)`; the PTE write is unordered against the TLBI issue and neither is serialised against the GPU's concurrent invalidation engine. "If the GMMU completes an invalidation for an overlapping range between the two, the GPU retains a translation the page table no longer describes." **[FETCHED §8]**

### 1.5 Reachability (negative result relevant to KRW planning)

- `AGXDeviceUserClient` in `com.apple.AGXG18P` is the only user client class in the GPU kext; its `externalMethod` (17 selectors) resolves to thin stubs around a shared body passing `#0x20` buffer sizes and `pre_sample_idx` — "statistical sampling / power telemetry, not mapping." **"On this build the AGX user client does not reach UAT mutation."** **[FETCHED §11]** (See §4.3: the *IOGPUFamily* user client on other SoCs does reach it — a different kext.)
- Open questions table: "Is verification enabled on production devices? — likely no (boot-property gated)"; "How wide is the b1 window on silicon? — device question." **[FETCHED §10]**

---

## 2. dunkeyyfong/ios27-sptm-agx-uat-race (A17 Pro / T8130 / iPhone16,2)

**Provenance: [FETCHED]** — full README fetched from `github.com/dunkeyyfong/ios27-sptm-agx-uat-race`. Static analysis only; the repo explicitly states no on-device PoC and no reliable primitive. (A ~30-line mojibake section near the end of the fetched README appears to be a paste-artifact draft of §8–11; content around it was coherent.)

### 2.1 The second party in the race

- **The second party is the AGX RTK (GFX coprocessor) firmware**, `armfw_g16p.im4p`, which already in 27.0.1 serialises its own UAT idle/wake/flush paths with a **Dekker lock** (`_dekkerlock_lock` @ `0xfffffc000005C8B0`, peer ID `w1=1`, lock at `state_object+0x10`: flag0 u8 / flag1 u8 / pad / turn u32). **[FETCHED §3.2]**
- SPTM's `sptm_uat_remove_ctx_id` in 27.0.1 takes only its internal `ttbat_lock` (`H+0x60`, CAS) and does **not** participate in the AGX Dekker protocol. "Because the two domains use different (non-overlapping) mutual exclusion, writes to shared UAT state (slot, context_id, enabled flags) are not mutually excluded by construction." **[FETCHED §1, §4]**
- 27.2 adds the missing half: `uat_dekkerlock_lock`, `uat_dekker_gate_lock`, `uat_sync_outer_tlb_sapt_flush` in six SPTM UAT functions + the DT property `verify-gmmu-tlbis-at-sync`. **[FETCHED §1, §3.1]**

### 2.2 Shared-state aliasing on A17 Pro

- RTK-mutated state: `state+0x638` (idle/wake flag), `+0x11`, `+0x14`. The repo flags as its **single most important open question** whether the 27.2 gate flag at `H+0x648` is the same word RTK writes at `state+0x638` ("decides whether the race touches genuinely shared memory"), and states the alias is **inferred from matching roles and RTK patchbay symbols (`__rtk_patch_uat_ppl_shared_base`, `__rtk_patch_uat_ppl_shared_l2_phys`), not proven by pointer tracking**. **[FETCHED §3.1, §4.2, §7]**

### 2.3 How invalidations could be induced (UAT race timing)

- **Userland trigger paths** (repo's race table, **[FETCHED §5]**): Thread 1 (SPTM path) — create/destroy a GPU command queue or context via `IOGPUDeviceUserClient`/Metal, or kill a GPU client task → `AGXGartG16` (`sub_fffffff0083B6A4C`, mode flag byte at `0xfffffff00B3F5DE8` bit 0 selects IOUAT vs AGX-internal path) → `removeClientContextID` (`0xAFAB72C`) → **ioctl `0xBEE1` (`UAT_PPL_IOCTL_REMOVE_CONTEXT_ID`)** → SPTM `sptm_uat_remove_ctx_id`. Thread 2 (RTK path) — submit GPU work, let it idle past DT-configured timers (`gpu-idle-off-delay-ms`, `gpu-fender-idle-off-delay-ms`, `gpu-fw-early-wake-timeout-ms`), then wake → `AGXFirmwareKextRTBuddy::powerStateChange` (`0xfffffff0083132BC`) → RTBuddy message → `__rtk_mmu_uat_idle`/`wake` (Dekker peer 1).
- **Observability without KRW**: SPTM telemetry counters via AGXG16P — `kern.sptm.event_counters.UAT_UNMAP_PROCESSED`, `...UAT_UNMAP_MARKED`, `...UAT_UNMAP_UNMARKED` — "useful as race detectors"; drift under concurrent queue-teardown + GPU idle/wake "says where to point the KRW observer." **[FETCHED §3.3, §4.10]**
- **KRW role** (repo's staged plan, **[FETCHED §6]**): Terminus KRW (ANE-based KRW on iOS 27/A17 Pro, credited to "The Revealer Project") used read-only to baseline the mode flag, `H` pointer, slot array, `context_id`; later as an observer polling shared state during the controlled race. "A panic caused by racing is *not* a bypass… The only useful outcome is a clean primitive without a panic." **[FETCHED §1, §4.11]**
- Dekker timeout on this SoC/build recorded as `0x3D40` = 15,680 ticks — **differs from SlGJNF's 0x30d40** (different SoC image or mis-decoded `movz/movk` chain; SlGJNF documents that exact pitfall in its corrections log). Neither value is independently verified here.
- Repo's own open-question list includes whether the 27.2 Dekker path fails open or closed on timeout, and notes "if it proceeds anyway, the fix narrows the window rather than closing it." **[FETCHED §4.12, §7]**

---

## 3. reyyanbereka2010-dotcom/sptm-dart-diff (T8110 / A15)

**Provenance: [FETCHED]** — README and EVIDENCE.md both fetched from raw.githubusercontent.com. Repo self-describes as "a analysis by Claude Opus 5.5". Companion automation repo `sptm-dart-diffs` seen via **[SEARCH-EXCERPT]** only.

### 3.1 The claimed DART/retyping TOCTOU

- Target: `t8110dart_verify_bypass` (`sub_fffffff0270bfb0c`, 360 B / 90 insns in 27.0.1) → `sub_fffffff0270c058c` (1,088 B / 272 insns in 27.2, +202%). **[FETCHED EVIDENCE §2]**
- Claimed root causes in 27.0.1: (1) no mutual exclusion; (2) only combined `read_refcnt` checked, no IOMMU-specific counter; (3) **"issue asynchronous GMMU TLBI; returns immediately without waiting for hardware acknowledgment / drain"** — during this drain latency, "peripheral DMA engines holding cached translations could execute physical read/write operations against the retyped memory." **[FETCHED README §3]**
- Claimed 27.2 remediation: `mrs x9, currentg` world check; `casab` atomic Dekker acquire; independent `iommu_read_refcnt` (FTE+0x42) must be 0 and ≤ `read_refcnt`; then "Hardware GMMU TLBI Drain Wait": poll loop reading `gmmu-tlbi-verification-reg`, spin until the verification bit is acknowledged; release gate lock. **[FETCHED EVIDENCE §3]**
- String diff (50 added) includes the same GMMU TLBI verification family (`verify-gmmu-tlbis-at-sync`, `gmmu-tlbi-verification-reg/bit`, "Failed to verify TLBI", 8B-alignment check, "verify-gmmu-tlbis-at-sync is enabled but gmmu-tlbi-verification-reg is not set"). **[FETCHED EVIDENCE §4]**

### 3.2 Invalidation timing on T8110/A15

The repo's position: baseline 27.0.1 issues the DART-path TLBI **fire-and-forget** (`bl dart_invalidate_tlb` with no drain wait); 27.2 makes it synchronous via the verification register. **[FETCHED README/EVIDENCE]** — i.e., on T8110 the same async-completion window is claimed for the DART/IOMMU side that other repos claim for the GMMU side.

### 3.3 Caveats and contradictions (recorded, not resolved)

- **Terminology drift:** this repo calls the DART TLBI a "GMMU TLBI" throughout; on T8110 the subsystem in question is DART (dispatch table 3 / `IOMMU_ID_DART_T8110`), while "GMMU" elsewhere denotes the AGX GPU MMU via UAT. The shared `gmmu-tlbi-verification-*` string family suggests SPTM uses one verification mechanism for IOMMU-family TLBIs, but the repos do not agree on naming.
- **Contradiction with AzozzALFiras/iOS-Research (fetched, §4.4 below):** its re-verified finding F2 states the `iommu_read_refcnt` field (FTE+5) and its invariant are **new in 27.2** (string count 0 in 27.0.1, 2 in 27.2; byte `ldaddb` on FTE+5 only exists in 27.2), i.e. "a new accounting field plus a guard on it — defense-in-depth, not a fix for a 27.0.1 bug," because the field does not exist in 27.0.1. The sptm-dart-diff repo's framing of the missing counter as a 27.0.1 *flaw* is therefore contested by a second independently-fetched source.
- The related `sptm-lab` repo **[SEARCH-EXCERPT]** frames the same window cautiously: "If a physical page is marked protected while a previously issued DART mapping is still usable, a non-secure DMA client may have a one-shot access window before the stale mapping is drained" — a *suspected timing property* to audit, "not evidence by itself that the attached firmware is exploitable on hardware."

---

## 4. AGX command buffers, GMMU management from the CPU side, and SPTM↔GPU stage-2 coordination

### 4.1 arXiv 2510.09272 — "Modern iOS Security Features — A Deep Dive into SPTM, TXM, and Exclaves" (Steffin & Classen, Oct 2025)

**Provenance: [FETCHED]** — full HTML fetched; key UAT/IOMMU tables read directly from the saved full text.

What it establishes (iOS 18-era, T8110-heavy, pre-27.x):

- XNU reaches IOMMUs through SPTM dispatch **table ID 7 = UAT** (13 endpoints, base `0x700000000`; `_uat_ioctl`, `_uat_get_ptep`, `_uat_init`); table 3 = T8110dart; the "subsystems" of prior research are in fact dispatch-table IDs. **[FETCHED]**
- `IOMMU_ID_UAT = 3`; the IOMMU bootstrap function is called for SART, NVMe, UAT, DART_T8020; `register_iommu` for UAT uses permissions 0x2, registered for XNU_DOMAIN. **[FETCHED]**
- SPTM is the sole authority for frame retyping; the kernel cannot write a PTE itself — every mapping change is a request SPTM validates against policy.

What it does **not** cover: the GMMU TLBI race, Dekker locking, `verify-gmmu-tlbis-*`, or any 27.x-era GPU coordination. The paper predates those changes entirely; it supplies the dispatch architecture (how the CPU side *submits* UAT work to SPTM) but nothing on GPU-side invalidation semantics. Any claim that this paper covers UAT/SAPT/GFX TLBI coordination would be false.

### 4.2 The UAT kernel interface (Snapintosh docs, macOS 27 / T8140 kernelcache)

**Provenance: [FETCHED]** — `Snapintosh/Snapintosh/docs/AGX.md`.

- "XNU reaches the GPU MMU through SPTM domain 0, table 7: 14 endpoints" — `INIT_STATE`, `DESTROY_STATE`, `MAP_TABLE`, `UNMAP_TABLE`, `MAP_BEGIN`/`_CONTINUE`, **`PREP_FW_UNMAP_BEGIN`/`_CONTINUE`**, `UNMAP_BEGIN`/`_CONTINUE`, `SET_CTX_ID`, `REMOVE_CTX_ID`, `GET_INFO`. **[FETCHED]**
- GPU tables: 16 KiB granule, three levels of 11 index bits; "unlike the CPU side there is nothing to shadow: the CPU's MMU never walks them." **[FETCHED]**
- The `sgx` DT node "carries policy, for example `issue-gmmu-tlbis-at-retype`, which ties the GPU MMU to SPTM's frame retype path." **[FETCHED]**

### 4.3 The Metal → kernel → SPTM submission chain (Ping-2o/duper-cves swarm docs, T8140)

**Provenance: [FETCHED]** — `51_sptm_reachability.md` and `52_sptm_hw_semantics.md` fetched in full. Both self-label as **AI-generated security research** with claim grades (PROVEN / CONFIRMED / SHAPE / REFUTED); grades below are the source's own.

`51_sptm_reachability.md`:

- Full selector-level chain closed statically: sandboxed Metal app → `AGXMetalG17P.bundle` → IOGPU.framework → `IOGPUDeviceUserClient::externalMethod` (56-entry dispatch table) → sel 0x08 `s_new_resource`, 0x19 `s_submit_command_buffers`, **0x25 `resource_detach_backing`, 0x26/0x27 `resource_replace_backing_{bytes,ranges}`** → `IOGPUMemory::detach` → driver unmap → `IOUAT prepareFWUnmap` (PPL ioctl `UAT_PPL_IOCTL_PREPARE_UNMAP`) → "GFX firmware completes the unmap and issues the GMM TLBI." **[FETCHED §2]**
- Sandbox `container` profile allows the IOGPU connection; the only entitlement on the path (`com.apple.private.gpu-restricted`) *removes* selectors rather than granting any. "A normal sandboxed Metal app qualifies." **[FETCHED §3]**
- **The two parties, answered:** (1) "the SPTM side (PTE composition + TLBI) runs in the app's own syscall/IOKit context; the GMMU invalidation is performed by the **GFX firmware**, which the app also drives through its own unmaps… the app is one process but the race is between two engines (SPTM on the CPU, GMMU in firmware)". (2) The app only has to keep GPU work resident on the VA range while tearing the resource down / re-backing it. "No second process, no privileged peer is needed." **[FETCHED §4]**
- Window: last stage-2 PTE store → TLBI = 30 instructions statically; widened by per-page PTE loops, unmap batching (`fUnmapListCount < IOUAT_UNMAP_LIST_MAX_SIZE`), and the IOGPU mapping thread as a second CPU thread. The repo reads Apple's 8.33 ms spin budget as "Apple's own estimate that the peer can hold the window for a long time, which argues the race is routinely winnable, not exotic." **[FETCHED §5]**
- AGX-side async unmap evidence: string `AGXSecureGart::unmap "Timed out waiting for FW to process secure unmap after %llu ns"`. **[FETCHED §4]**

### 4.4 Hardware semantics: what does and does not invalidate the GMMU (Ping-2o `52_sptm_hw_semantics.md`, T8140)

**Provenance: [FETCHED]** — fetched in full. The most rigorous single document found on the actual invalidation semantics.

- **SPTM's own TLBI is correct:** the guarded window contains the canonical `DSB OSHST → TLBI ASIDE1OSNXS → DSB OSHNXS`; the local TLBI *is* waited on. "Fire-and-forget" is true of the **GMMU peer**, not SPTM's own TLBI. **[FETCHED §2.1]**
- **No implicit GMMU invalidation exists:** DT declares `tlbi-flushes-smmu` only on display DARTs (`dart-disp0`, `dart-dispgrt`), **never on `sgx`**; SPTM's TLBI forms are the NXS (non-XS-domain) variants in every build; "the GMMU TLB is not a TLBI participant on t8140." No IOMMU snoops page tables for mutations. **[FETCHED §3, §4.1]**
- **GMMU TLBI completion is a software-visible register bit:** `gmmu-tlbi-verification-reg` (8-byte-aligned DT value, mapped VA stored at `[uat+0x88]`), `gmmu-tlbi-verification-bit` (range-checked [0,63], stored at `[uat+0x90]`), `verify-gmmu-tlbis-at-sync` (boolean at `[uat+0x81]`, enables the whole gate). The fixed function dereferences the register, shifts by the bit, panics "Failed to verify TLBI" if set — "a completion oracle for the GMMU invalidation, and the pre-fix build has no equivalent." **[FETCHED §4.2]**
- **Kernel side has no alternative synchronization:** `pmap_iommu_unmap_internal` (37 insns) and the IOUAT unmap entry (266 insns) contain **zero barriers** and no TLBI; contrast the DART driver, which does poll (`"flush timed out waiting for…"`). **[FETCHED §5]**
- **Fix gating on t8140:** `verify-gmmu-tlbis-at-sync` absent from the main DeviceTrees of 27.0 (24A435), 27.2 (24B115), and 27.3 (24C65) ⇒ `[uat+0x81]=0` ⇒ gate skipped. Caveat recorded by the source: only the main DeviceTree is inspectable; SPTM receives a DT in the iBoot handoff region, though the parsimonious reading (SPTM reads `issue-gmmu-tlbis-at-retype` from the main tree) says it sees this tree. **[FETCHED §4.4]**
- **The single decisive unknown:** the GMMU's fill-vs-invalidate ordering for the same translation — whether a GMMU walk that read the pre-update entry can still install its result after the GMMU invalidation completes. "Nothing in the statically available artifacts settles it." Runner-up: whether the firmware's invalidation is complete for the whole UAT context or leaf-scoped/ganged (a "ganged invalidation that misses the victim entry would leave a stale translation with no race at all"). **[FETCHED §6, §7]**

### 4.5 AzozzALFiras/iOS-Research (d94ap / iPhone17,2; corroborating, independently diffed)

**Provenance: [FETCHED]** — `27.0.1/sptm/reports/findings.md`, `27.0.1/sptm-bypass/reports/gmmu-tlbi-device-test.md` fetched in full; `three-version-diff.md`, `evidence/gmmu-tlbi-devicetree-gating.md`, `27.3/sptm/README.md`, `diffs/README.md` seen via **[SEARCH-EXCERPT]**.

- **F1 mechanism (retype path, d94ap):** retype uses a per-GPU-context generation scheme (`reqGen`/`completedGen` per asid). 27.0.1 bumps `reqGen`, issues `SysOp_W(0,9,1,2, asid<<0x30)` (GPU-MMU TLBI), `dsb`, then bumps `completedGen` — "marking completion after a bare `dsb`." 27.2 additionally reads the GPU status register and panics if the TLBI is not actually complete (⇒ completion is **async**; `dsb` is insufficient), under the Dekker lock, IRQs masked. **[FETCHED]** "GMMU" = the GPU MMU (AGX/SGX via UAT) is *proven by strings* there too: `/arm-io/sgx`, `gpu-iouat`, `IOMMU_ID_UAT`, `perform_gmmu_tlbi_if_needed`, `retype_paddr_will_be_uat_page_table`. **[FETCHED]**
- **DeviceTree gating gap (their headline):** `verify-gmmu-tlbis-at-sync` count=0 on d94ap in 27.0.1, 27.2, and 27.3, while `issue-gmmu-tlbis-at-retype=1` in all three — the TLBI is issued but the verify block never runs; "27.2/27.3 behave like 27.0.1 here." **[FETCHED from findings.md; the evidence file itself SEARCH-EXCERPT with consistent numbers]**
- **On-device test (the only dynamic result in this survey):** race between GPU reads and kernel retype hits **93.75%** (30/32), but every hit returns `AccessRevoked` with **0/64 stale samples** — "the GPU's access is blocked at a level below the TLB." SAPT is "a separate hardware lookup on the physical address… checked on every access, independent of TLB state"; TLB warmup had zero effect. Their conclusion: the race is real (Apple's fix complexity proves it) but "SAPT prevents exploitation on current hardware" unless an SPTM retype path skips the SAPT update (listed as speculative, untested). **[FETCHED]**
- Counterpoint on stale vs deferred teardown, T8140, **[SEARCH-EXCERPT]** (`55_sptm_stale_discrimination.md`): magic reads persisting ~1 s post-release were best explained by **deferred teardown** (PTE still live, teardown completes ~1–2 s later), and "stale TLB entry after a completed invalidation" was **REFUTED for that trigger/session (not observed)**.
- lqvp/cider27_fixed `docs/SPTM-MIE-27.2.md` **[SEARCH-EXCERPT]**: on iPhone19,7 the GMMU TLBI completion window "is not closed by 27.2" (gate absent on that image too); frames the residual risk as a fix-gating gap, not a new memory-safety bug.

---

## 5. The structural same-range collision hypothesis (retype ⇒ GMMU invalidation of the same range)

Directly supported by two independent fetched sources:

1. **Ping-2o `52_sptm_hw_semantics.md` §2.5 [FETCHED]:** in the retype path (twin 5), the string `perform_gmmu_tlbi_if_needed` is inlined **in both builds**, together with `"Only CPU pages may need a GMMU TLBI on retype"` and the DT property `issue-gmmu-tlbis-at-retype` (=1 on `sgx` in every DT parsed). Source's grade: "SPTM already issues GMMU TLBIs at retype **pre-fix** (SHAPE→CONFIRMED by inference: the inlined function name and the DT knob are receipted, but the actual GMMU register write was not located in this session); what the fix adds is the *verification* that they completed."
2. **SlGJNF §8 [FETCHED]:** the collision model itself — "if the GMMU completes an invalidation for an overlapping range between the two [PTE write and SPTM's own TLBI issue], the GPU retains a translation the page table no longer describes."

Corroborating **[SEARCH-EXCERPT]**: Snapintosh — "`issue-gmmu-tlbis-at-retype` ties the GPU MMU to SPTM's frame retype path."

**So: yes, per public sources, retype operations trigger GMMU invalidations touching the same physical range (DT-enabled on every device tree parsed), and the 27.2 change verifies rather than initiates them.** What remains unsettled (per §4.4): whether a GMMU fill that read the pre-retype PTE can install after the invalidation completes (fill-vs-invalidate ordering), and whether SAPT independently kills any stale entry that does survive — the one public on-device test says SAPT does exactly that, on A18 Pro.

---

## 6. KRW-attacker relevance: what a CPU-side attacker can and cannot influence (per public sources)

**Can influence (statically established on at least one SoC each):**

- **Both sides of the race from one unprivileged process** on T8140: drive SPTM UAT mutations (detach/replace-backing selectors 0x25–0x27, teardown → `prepareFWUnmap` → `REMOVE_CTX_ID`) *and* GMMU invalidation pressure (its own unmaps; continuous command-buffer submission pinning work on the VA range; idle/wake cycling via DT-timer-influenced GPU power transitions). **[FETCHED: Ping-2o 51 §4–5; dunkeyyfong §5]**
- **GL1 reachability**: "GL1 can reach both retype and GPU workload submit." **[FETCHED: AzozzALFiras F1]**
- **Timing/range controls observed**: unmap batching (`IOUAT_UNMAP_LIST_MAX_SIZE`), per-page PTE loops, the IOGPU mapping thread, DT idle timers (`gpu-idle-off-delay-ms` etc.), RTBuddy power-state messages, per-asid generation counters (`reqGen`/`completedGen`), and the DT property set itself (`issue-gmmu-tlbis-at-retype`, `verify-gmmu-tlbis-at-sync`, `gmmu-tlbi-verification-reg/bit`).
- **Observability**: SPTM telemetry counters (`UAT_UNMAP_MARKED/PROCESSED/UNMARKED`) readable without KRW; with KRW, read-only polling of the UAT state object, the mode flag, and — in principle — the mapped verification register at `[uat+0x88]` bit `[uat+0x90]` (the completion oracle) and the SAPT state. **[FETCHED: dunkeyyfong §3.3/§4.10; Ping-2o 52 §4.2]**

**Cannot (per current public evidence):**

- **Cannot make the stale translation usable on the one device publicly tested** — SAPT re-checks per access and revokes it (93.75% trigger rate, 0 stale samples, A18 Pro). **[FETCHED: gmmu-tlbi-device-test.md]**
- **Cannot reach UAT mutation via `AGXDeviceUserClient` on T8150** — that surface is telemetry-only there (the reachability gap is unexplained on that build; the T8140 analysis implicates IOGPUFamily's user client instead, a different kext). **[FETCHED: SlGJNF §11 vs Ping-2o 51 §2]**
- **Cannot turn a panic into a primitive by racing alone** — "a panic is a positive timing result and a negative exploitation result"; SPTM's 36 `VIOLATION_UAT` post-condition checks fire on corrupting interleavings. **[FETCHED: dunkeyyfong §4.11]**
- **The KRW write side is not shown to reach any of this**: no public source demonstrates KRW write influence over GMMU submission, ranges, or SAPT state; KRW appears in public repos only as a read-only observer/baseline (Terminus).

---

## 7. Search queries used

1. `SlGJNF iOS27.0.1-SPTM-Research GitHub GMMU TLB invalidation`
2. `dunkeyyfong ios27-sptm-agx-uat-race GitHub AGX UAT race GMMU`
3. `reyyanbereka2010-dotcom sptm-dart-diff GitHub DART retyping TOCTOU`
4. `arXiv 2510.09272 SPTM TXM Exclaves UAT GPU stage-2 translation`
5. `SPTM UAT subsystem 7 GPU "gmmu" retype invalidation "same range" collision stale translation iOS 27`

Fetched directly (webfetch): SlGJNF repo README; dunkeyyfong repo README; sptm-dart-diff README + EVIDENCE.md (raw); AzozzALFiras findings.md + gmmu-tlbi-device-test.md (raw); Ping-2o 51_sptm_reachability.md + 52_sptm_hw_semantics.md (raw); Snapintosh docs/AGX.md (raw); arxiv.org/html/2510.09272 (full, 458 KB saved locally).

## 8. Coverage limits

- **Not fetched** (claims from these appear only as [SEARCH-EXCERPT]): AzozzALFiras `three-version-diff.md`, `evidence/gmmu-tlbi-devicetree-gating.md` (full text), `27.3/sptm/README.md`, `diffs/README.md`, `architecture.md`; Ping-2o `55_sptm_stale_discrimination.md`, `sptm_ppl_bypass_static_proof.md`, `sptm_uat_gmmu_race.md`, `uat_reachability_t8140.md`; lqvp/cider27_fixed `docs/SPTM-MIE-27.2.md`; iMaxTomas/ios27-jb-tracker `astrasaw-audit.md`; reyyanbereka2010-dotcom `sptm-dart-diffs` and `sptm-lab` repos; dunkeyyfong `analysis/` and `poc/` subdirectories.
- **No firmware was downloaded and no binary was re-analyzed**; every address, string, and offset here is as reported by the cited repos and was not independently verified against an image. Several repos self-document prior mis-decodes (SlGJNF's corrections log: gate offset, spin-bound, status-register role; dunkeyyfong's ❓ markers on the `H+0x78→+0x148` slot-array shift and the `state+0x638`/`H+0x648` aliasing question).
- **Unreconciled discrepancies recorded above**: Dekker timeout 15,680 vs 200,000 ticks; "fire-and-forget TLBI" (sptm-dart-diff) vs "SPTM's own TLBI is properly drained, the GMMU peer is the async one" (Ping-2o 52); `iommu_read_refcnt` as patched flaw (sptm-dart-diff) vs new-in-27.2 defense-in-depth (AzozzALFiras F2); "GMMU" naming applied to DART (T8110) vs AGX MMU (elsewhere).
- **Nothing Apple-official**: Apple's public docs describe SPTM policy at a high level only; no Apple source describes the GMMU TLBI submission path, the Dekker protocol, or SAPT-vs-TLB layering.
- **No source resolves the decisive hardware questions**: GMMU fill-vs-invalidate ordering, GMMU pipeline depth / per-attempt win rate, SPTM-handoff DeviceTree contents, and (outside the single A18 Pro test) SAPT's per-access behavior vs cached SAPT on other SoCs. All are explicitly listed as open by the sources themselves.

## 9. Source index

| Source | Type | Provenance |
|---|---|---|
| SlGJNF/iOS27.0.1-SPTM-Research (README, T8150) | RE diff study | FETCHED |
| dunkeyyfong/ios27-sptm-agx-uat-race (README, T8130) | static RE + PoC skeletons | FETCHED |
| reyyanbereka2010-dotcom/sptm-dart-diff (README, EVIDENCE.md, T8110) | RE diff study (self-labeled AI) | FETCHED |
| AzozzALFiras/iOS-Research (findings.md; gmmu-tlbi-device-test.md, d94ap) | RE diff + on-device test | FETCHED |
| Ping-2o/duper-cves SWARM 51, 52 (T8140) | static RE (self-labeled AI, graded claims) | FETCHED |
| Snapintosh docs/AGX.md (T8140/macOS 27 kernelcache) | driver/virtualization RE | FETCHED |
| arXiv 2510.09272 (Steffin & Classen) | peer-style paper (iOS 18-era) | FETCHED |
| Ping-2o 55; AzozzALFiras three-version-diff, DT-gating evidence, 27.3 README, diffs/README; lqvp/cider27_fixed; iMaxTomas astrasaw-audit; sptm-dart-diffs; sptm-lab | — | SEARCH-EXCERPT only |
