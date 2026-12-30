# KRW-based attack-surface analysis — what in-kernel code drives the guarded SPTM UAT stage-2 mutation functions

**Target**: iOS 27.0.1 (`24A446`), iPhone18,4 / T8150 (A19 Pro), kernelcache + `sptm.t8150.release.im4p` (SPTM-820.0.22 — note: earlier notes here said 820.40.18 via the since-corrected byte-identical claim)
**Scope of this document**: read-only public research report. Characterizes the in-kernel (XNU/kext) callers of the SPTM UAT stage-2 mutation endpoints that iOS 27.2 beta 3 (SPTM-820.40.23) put behind the new Dekker gate + GMMU TLBI verification, plus what is known about their arguments and triggering events, and what public sources claim about KRW-attacker influenceability. No exploit development, no actionable bypass steps, no firmware downloads performed for this report (only public web/GitHub content was fetched).

---

## 0. Provenance and verification labels

Every claim below carries one of:

- **[F-V]** *fetched and verified*: content fetched directly from a public repo (GitHub web UI, GitHub API, or `raw.githubusercontent.com`) and read in full or in substantial part by the author of this report.
- **[F-X]** *fetched, excerpt only*: seen via search-index excerpt or truncated fetch of a page whose full content was not retrieved (treat as unverified detail).
- **[SI]** *search-index only*: seen only in `websearch` result snippets; the underlying document was not fetched. Treat as a lead, not a finding.
- **[X-REF]** *cross-repo claim*: a claim by one public source about another public source (e.g., a correction of another repo's analysis). Not independently re-derived here.

Build identity notes [F-V, SlGJNF README §1]: 27.0.1 and 27.2b1 ship a **byte-identical SPTM image** (`SPTM-820.40.18`). **[CORRECTED 2026-12-30 by independent decode: FALSE — 27.0.1 ships `SPTM-820.0.22`, a different (older-branch) build from b1's `820.40.18`; see [`sptm-binary-verification.md`](sptm-binary-verification.md) §1. The race-window function has the same unprotected shape in both, so the guarded-surface analysis below remains applicable.]** The entire SPTM delta of this period is 27.2b1 → 27.2b3 (`SPTM-820.40.23`). All SPTM/kext images are symbol-stripped; all function identifications are by structure, string anchors, and call-graph shape, per the source repos.

### Reproduction / evidence files

Working copies of all fetched artifacts are stored in `/tmp/opencode/krw-research/` (this session's temp dir; not part of the repo): `kernel_path_offsets.md`, `sptm_diff_summary.md`, `call80_summary.txt`, `agx_rtk_gxf_code_excerpt.txt`, `sptm_poc.h`, `krw_baseline.c`, `poc_README.md`, `issue2_comments.json`.

---

## 1. Sources consulted

### 1.1 SlGJNF/iOS27.0.1-SPTM-Research [F-V]

- Repo: https://github.com/SlGJNF/iOS27.0.1-SPTM-Research (95 stars, 4 commits, 1 issue). Mirrored under at least two other accounts (`IvanIVGrozny/iOS27.0.1-SPTM-Research`, seen in search results).
- Fetched: full README ("Anatomy of an SPTM TLB-Invalidation Race Fix", 2026-12-24), full file tree via GitHub API, and issue #2 with its one comment.
- File tree (via GitHub API, `truncated:false`): `README.md`, `dec.py`, `disasm_sptm.py`, `fdiff.py`, `fixups.py`, `ida_load.py`, `kc.py`, `rebase_blob.py`, `scan148.py`, `scan_flag.py`, `sptm.py`. **The `kc/24A446__iPhone18,4/` directory referenced in README Appendix A.6 does not exist in the public tree** — the kernelcache-side tools (`xref.py`, `disasm.py`) and the `24A446__iPhone18,1/analysis/` copies of `kc.py`/`fixups.py`/`rebase_blob.py`/`ida_load.py` are named in the README but not published. The published root-level `kc.py` (10,445 B) and `fixups.py` (3,143 B) are the MH_FILESET parser and arm64e chained-fixup decoder [F-V tree metadata].
- Issue #2 (R316N-BD, 2026-12-19, open): proposes an A14/T810x SPTM section; its comment (2026-12-19) reports that the Dekker-gate protocol survives 27.2.1 → 27.3 final unchanged on A14, that A14's SPTM has **zero** reads of the `S3_3_C14_C0_6` tick counter (41 reads in the T8150 b3 corpus) — i.e., per-SoC variation — and that a `sptm_uat_map_continue`-unguarded / `sptm_uat_unmap_continue`-guarded asymmetry exists on 27.3 A14 [F-V].

### 1.2 dunkeyyfong/ios27-sptm-agx-uat-race [F-V]

- Repo: https://github.com/dunkeyyfong/ios27-sptm-agx-uat-race (7 stars, 2 commits). **Note: this repo targets A17 Pro / iPhone16,2 (T8130, `sptm.t8122`), not T8150.** Its SPTM offsets are therefore for the t8122 image; its kernel-side call-chain reconstruction is same-family evidence, not T8150-verified.
- Fetched: full README, full file tree, and raw contents of `analysis/kernel_path_offsets.md`, `analysis/sptm_diff_summary.md`, `analysis/call80_summary.txt`, `analysis/agx_rtk_gxf_code_excerpt.txt`, `poc/sptm_poc.h`, `poc/krw_baseline.c`, `poc/README.md`.

### 1.3 rowanwang67/sptm-uat-tlbi-race-analysis [F-V]

- Repo: https://github.com/rowanwang67/sptm-uat-tlbi-race-analysis (found via websearch; not in the task's original list but it is the most detailed public XNU-side caller analysis).
- Fetched: root README, `static_model/UAT_STATIC_MODEL_COMPLETE_27_0.md` (2026-12-26, ~518 lines), `reachability/AGX_UserClient_UAT_Reachability.md`. Primary corpus is A15 (`d27ap`/T8110) 27.0 (`24A437`) plus explicit cross-checks against **the exact T8150/G18P 27.0.1 binary** in the reachability document. Chinese-language main text; each document carries an English executive summary. The repo carries self-contained Python verifiers with published pass counts (9/9, 20/20, 50/50, etc.).

### 1.4 Other public sources [SI/X-REF]

- `lqvp/cider27_fixed` `docs/SPTM-MIE-27.2.md` [SI]: SPTM/MIE deep-dive 27.2 vs 27.0.1; claims the kernel DART and IOGPU kexts are unchanged in 27.2 (IOGPU only gained a `systemPagingOff()` timeout diagnostic) and that the user-reachable map/unmap path is the same on both builds; "the fix lives in SPTM". Also proposes a GMMU-TLBI-completion-race verification plan (hardware-only). Not fetched in full — search-index excerpts only.
- `Zichao-xu/ADAM` `docs/SPTM_SESSION15_GMMU_INVALIDATION_MAP_2026-12-29.zh-CN.md` [SI]: enumerates all 7 GMMU-invalidation points in T8150 SPTM `__TEXT` and attributes them to specific UAT endpoints; claims the context-pool path (`REMOVE_CTX_ID` → `SET_CTX_ID`) performs no GMMU invalidation. Search-index excerpt only.
- Telegram `r_jailbreak` channel excerpt [SI]: mentions an SPTM UAT race write-up targeting `sapt_update_permissions_uat_unmap_sync` / `map_sync` via GENTER, and an opa334-era statement that a found SPTM vulnerability "isn't usable yet as it needs kernel Read write access" — consistent with the KRW-precondition framing of the parent task. Search-index only.
- Prior/foundational references cited by all repos: 8kSec "SPTM and TXM Explained", Steffin & Classen iOS 18 SPTM/TXM architecture study, Terminus (ANE-based KRW on iOS 27/A17 Pro, "Revealer Project"), `usbliter8-sptm-patchfinder` (Leeksov), opa334's 2026-10-17 post on the 27.2b3 SPTM bypass fix [X-REF within F-V documents].

### 1.5 Coverage limits

- **No primary Apple source** (XNU opensource, security advisories) was consulted for the UAT/IOUAT layer; XNU's Darwin source does not yet include the `IOUnifiedAddressTranslator`/`uat` code, so all XNU-side knowledge here is reverse-engineered from kernelcaches by third parties.
- The T8150-specific kernel-side addresses (IOUAT methods, AGXG18P vtable slots) are published only by the rowanwang67 repo's cross-checks and the SlGJNF §11 analysis; nobody has published a full T8150 kernel-side call-chain reconstruction comparable to what rowanwang67 did for A15/G14P. Where A15/G14P addresses are given below, they are **A15 addresses, not T8150**.
- The `SlGJNF` repo's `kc/` tooling and `24A446__iPhone18,1/analysis/` directories are referenced in its README but **not present** in the public tree, so its kernelcache xref claims cannot be re-verified from published artifacts alone.
- All repos disclaim a working PoC/bypass; several explicitly document negative results (panics, no silent corruption).
- Chinese-language documents were read via their English executive summaries plus machine-reading of the fetched text; nuance may be lost. None of the fetched claims were independently re-derived against binaries (no firmware was downloaded for this report, per task constraints).

---

## 2. The guarded functions and where they sit

Per SlGJNF [F-V], the five b3 functions referencing `uat_sync_outer_tlb_sapt_flush` on T8150 (SPTM VAs, b3 = 27.2b3):

| Function | b1 VA | b3 VA | b1→b3 size | Guard |
|---|---|---|---|---|
| `sptm_uat_remove_ctx_id` | `0x…0b7acc` | `0x…0c7acc` | 0x420 → 0x5c4 | Dekker lock + gate + GMMU verify |
| `sapt_update_permissions_uat_unmap_sync` | `0x…0b847c` | `0x…0c8620` | 0x34c → 0x4f4 | Dekker lock + gate + GMMU verify |
| `sptm_uat_prepare_fw_unmap_continue` | `0x…0b95b0` | `0x…0c98fc` | 0x34c → 0x4f0 | Dekker lock + gate + GMMU verify |
| `uat_state_get_root_table_paddr` | `0x…0b8100` | `0x…0c82a4` | 0x37c → 0x37c (unchanged) | gate only (read-only accessor) |
| (fifth reference, `0x…0cad88` / `0x…10a354` clusters) | — | — | — | — |

The peer the gate serializes against is the **GPU's GMMU TLBI engine / AGX RTK firmware** (string cluster: `/arm-io/sgx`, `agx-address-space-mgmt-mode`, `gmmu-tlbi-verification-reg`, `gfx-handoff-base`, `/arm-io/sapt`) [F-V, SlGJNF §6]. The gate byte is one byte at per-CPU SPTM state `+0x91`, five test sites, one clear site; bounded spin 200,000 ticks (~8.33 ms) [F-V, §5].

**Naming discrepancy across repos** [X-REF]: rowanwang67's 2026-12-26 static-model audit corrected an earlier endpoint-table misread and states that on A15 the four b3-gated **UAT endpoints** are `ep3 UNMAP_TABLE`, `ep7 PREPARE_FW_UNMAP_CONTINUE`, `ep9 UNMAP_CONTINUE`, `ep11 REMOVE_CTX_ID` (plus non-UAT `SPTM_FUNCTIONID_RETYPE`); `ep2 MAP_TABLE`, `ep6`, `ep8`, `ep10 SET_CTX_ID` were **not** gated. SlGJNF's T8150 list contains `sptm_uat_prepare_fw_unmap_continue` and `sptm_uat_remove_ctx_id` under those names but pairs `sapt_update_permissions_uat_unmap_sync` (a SAPT-string-anchored function) where rowanwang67 (A15) names `sptm_uat_unmap_continue`; these may be the same function reached by different string anchors or genuinely different neighbors on the two SoC images. The dunkeyyfong repo (t8122) lists `sub_fffffff0083b6a4c`-era kernel addresses and six SPTM functions gaining locks (including two "lock only"/"gate only" entries), consistent with a slightly different function set per SoC [F-V]. Per-SoC caution: A14 has zero `S3_3_C14_C0_6` reads [F-V, issue #2 comment], and A17/T8130 vs A18/T8150 SPTM builds differ (`t8122` vs `t8150` naming quirk) [F-V, dunkeyyfong §2].

---

## 3. The kernel-side callers: who drives UAT stage-2 mutations

### 3.1 The canonical userland → SPTM chain (per public sources)

The best-public full chain is rowanwang67's A15/G14P reconstruction [F-V], cross-annotated with dunkeyyfong's t8122 offsets [F-V] where applicable:

```
Metal / IOKit client (sandboxed app, no private entitlements needed)
  └─ IOServiceOpen("IOGPU", task, clientType=1) → AGXDeviceUserClient (inherits IOGPUDeviceUserClient)
      └─ externalMethod selector tables A/B (0..55):
           sel 6  s_new_command_queue
           sel 7  s_delete_command_queue
           sel 8  s_new_resource
           sel 9  (resource delete by ID)
           sel 25 s_submit_command_buffers
      └─ IOGPUResource / IOGPUSysMemory / IOGPUMemoryMap → AGXSecureMemoryMap (map vt+216, unmap vt+232)
          └─ AGXGart/AGXSecureGart map/unmap wrappers (GART vtable slots +408/+416)
              → AGXSecureGart::mapInThisGart / unmapFromThisGart
                  → XNU IOUAT C bridges (com.apple.kernel):
                      doMap / doUnmap (queueUnmap) / commitUnmaps / prepareFWUnmap
                      setClientContextID / removeClientContextID / taskDied
                  → pmap_iommu_map_internal / pmap_iommu_unmap_internal / pmap_iommu_ioctl
                      (ops table magic 0xBEE5000000010004; ioctl numbers 0xBEE1.. 48864/48865 style)
                  → SPTM UAT GENTER endpoints (ep0..ep13)
```

### 3.2 XNU-side (IOUAT, in `com.apple.kernel`) — the direct SPTM callers

From dunkeyyfong `analysis/kernel_path_offsets.md` (t8122/iPhone16,2 addresses) [F-V]:

| XNU function | VA (t8122 27.0.1) | SPTM endpoint driven |
|---|---|---|
| `IOUAT::removeClientContextID` | `sub_fffffff00afab72c` | ioctl `UAT_PPL_IOCTL_REMOVE_CONTEXT_ID` (`w1=0xBEE1`) → ep11 `REMOVE_CTX_ID` |
| `IOUAT::setClientContextID` | `sub_fffffff00afab5ec` | ioctl `UAT_PPL_IOCTL_SET_CONTEXT_ID` → ep10 `SET_CTX_ID` |
| `IOUAT::taskDied` | `sub_fffffff00afaa538` | drives `commitUnmaps` → ep8/ep9 chain |
| `IOUAT::commitUnmaps` | `sub_fffffff00afaa700` | drains 32-slot deferred-unmap queue → `pmap_iommu_unmap_internal` → ep8/ep9 |
| `IOUAT::prepareFWUnmap` | (A15: `0xfffffff00a9ae574`) [F-V rowanwang67] | ioctl 48870/0xBEE6 → ep6+ep7 `PREPARE_FW_UNMAP_*` |
| `IOUAT::doMap` | (A15: `0xfffffff00a9adc84`) [F-V rowanwang67] | `pmap_iommu_map_internal` → ep4/ep5 `MAP_*` |
| `IOUAT::doUnmap` | (A15: `0xfffffff00a9ae1c0`) [F-V rowanwang67] | only queues (40-byte entries, 32-slot ring at IOUAT+64); not an immediate PTE clear |

The A15 equivalents from rowanwang67 [F-V]: `IOUAT::init` `0xfffffff00a9ab79c`, `setClientContextID` `0xfffffff00a9ada3c`, `removeClientContextID` `0xfffffff00a9adb7c`, `commitUnmaps` `0xfffffff00a9acb50`, `prepareFWUnmap` `0xfffffff00a9ae574`, `uat_get_root_table_paddr` stub in XNU at `0xfffffff00aa04f74 + ep*0x40` pattern (`x16 = 0x700000000 | ep`).

**Key structural facts** [F-V, rowanwang67 static model §3]:
- 12 of the 14 UAT endpoints CAS-acquire a per-state-object latch `state+26` (`expected_state → 1`); a failed CAS is an immediate SPTM panic (`UAT_STATE_LOCKED`). So two endpoints cannot silently run concurrently on the *same* `state_object`.
- `pmap_iommu_ioctl` takes a global lock (`qword_AD84E98`) only for ioctls 48864 (`SET_CTX_ID`) and 48865 (`REMOVE_CTX_ID`); `prepareFWUnmap` (48870) and `pmap_iommu_map/unmap` do **not** take that global lock — cross-`IOUAT`-instance concurrency against the shared `H` global fields is structurally possible there.
- `IOUAT::setClientContextID` and `prepareFWUnmap` both call `commitUnmaps()` **before** acquiring the per-instance IOUAT lock (`this+40`) — so the unmap-drain can precede the context-ID ioctl on the same object.

### 3.3 Kext-side (AGXG18P / AGXG16P / AGXG14P) — what triggers the XNU calls

From dunkeyyfong (t8122/G16P) [F-V], rowanwang67 (A15/G14P) [F-V], and the T8150-relevant reachability doc [F-V]:

- **`AGXGartG16::setContextID`** (vtable slot `+0x80`, t8122 VA `sub_fffffff0083b6a4c`): reads a global mode flag byte at `0xfffffff00b3f5de8`; bit0=1 → routes to XNU `IOUAT::removeClientContextID`/`setClientContextID` (SPTM path); bit0=0 → AGX-internal path (`0xfffffff0083c9c40`/`0xfffffff0083c9e20`). Current context ID kept at `this+0x1E8`; IOUAT/PPL struct pointer at `this+0x2C8`.
- On A15/G14P the analogous mode selector is `byte_FFFFFFF00ADE5928 = (AGXAccelerator+67920)&1` with a single machine-code store writing 1 → AGX **defaults to the XNU IOUAT path** on these builds [F-V, rowanwang67].
- **`AGXSecureGart::unmapFromThisGart`** (A15 VA `0xfffffff0081efeac` [F-V rowanwang67]): calls `IOUAT::prepareFWUnmap` **only** for GPU VAs in the carveout window `[0xFFFFFFA0C0000000, 0xFFFFFFA17FFFFFFF]` and only when map flag `byte+88 bit3 == 0`; then inserts a 24-byte entry into the `AGXArmFirmwareASC` 256×24B firmware ring (slot `+552`) and spins in `blockForRingEmpty` (slot `+568`) until the firmware consumes it. Window-external unmaps go `doUnmap → queueUnmap` instead. On timeout: XNU panic `"AGXk: ... AGXSecureGart::unmap Timed out waiting for FW to process secure unmap after %llu"` (`agxk_fwc_arm.cpp:5703`).
- **Context-ID allocator** (A15: `sub_FFFFFFF0081909FC` at `accel+73192`) drives `SET_CTX_ID`/`REMOVE_CTX_ID` via 6 direct callers: `AGX3DCommandDescriptor`, `AGXRemoteNodeCommandDescriptor`, `AGXIOSurfaceSharedEventCommandDescriptor`, `AGXPerfCtrSamplerGen11`, plus two unnamed — via `registerContextID` (GART slot 296 / `AGXSecureGart 0x1f1440`) [F-V, rowanwang67 §9.1].
- **RTBuddy power management**: `AGXFirmwareKextRTBuddy::powerStateChange` (`0xfffffff0083132bc` t8122) / `powerStateChangeGated` (`0xfffffff0083136cc`) send asynchronous RTBuddy messages that drive the **firmware-side** `__rtk_mmu_uat_idle`/`wake`/`flush_request` — the other half of the cross-domain race. DT tunables: `gpu-idle-off-delay-ms`, `gpu-fender-idle-off-delay-ms`, `gpu-fw-early-wake-timeout-ms` [F-V, dunkeyyfong].
- **IOGPUMemory::createGPUMappingInTaskAtAddressLengthAlignment** (`0xfffffff0099068e4`, A15): the one PAC-salted external call site reaching the secure `createMemoryMap` path across AGX kext / IOGPUFamily / kernel [F-V, rowanwang67 PTE-handoff doc via search excerpt; marked F-X here because the full doc was only partially fetched — see §6.2 of `UAT_UNMAP_PTE_HANDOFF_AND_OPTIONS.md` excerpt].

### 3.4 Arguments of the guarded SPTM endpoints

From rowanwang67's A15 static model [F-V], endpoint-by-endpoint (SPTM VAs are A15 27.0; semantics claimed identical for the G16/G18 family unless noted):

- **ep11 `REMOVE_CTX_ID`** (`0x…0abc74`, +420B in b3): latch CAS (expected=2) → verify `ctx < 0x40` → check `H->flush[ctx].flush_state == 0` (else panic `uat.c:3623`) → CAS `ttbat_lock` (fail = panic, no spin) → clear TTBAT slot valid bits → ASID TLBI (`sub_AC080` dispatcher or inline `TLBI ASIDE1OS` per `uat-enforce-gpu-carveout`) → `dsb` → check `H+24` (firmware-active context) != ctx (else panic `uat.c:3705`) → write `context_id = 0xFFFF` → release. **b3 inserts the gate block between the `dsb` and the `H+24` check** [F-V].
- **ep10 `SET_CTX_ID`** (unguarded): verify `ctx_id < 0x40`, current `context_id == 0xFFFF`, write `state->context_id`, TTBAT entries `(paddr & 0x3FFFFFFC000) | ((ctx&0x7FFF)<<48) | 1`.
- **ep7 `PREPARE_FW_UNMAP_CONTINUE`** (+420B in b3): iterates PTEs from `state+40` (cursor) to `state+48` (count), VA = `state+32` start + cursor*0x4000; for valid PTEs with AttrIndx==0 writes `pte |= 8` and sets `state[56]=1`; batches of `G+440` (`uat-mapping-limit`, DT default **256** pages); on completion with `state[56]&1`: CPU TLBI → then, **without any lock**, reads `ctx_id`, asserts `H->flush[ctx].flush_state == 0` (panic `uat.c:2729`), writes `flush->start/size`, and sets `flush_state = 1` (return 2 to XNU → `prepareFWUnmap` returns true) or `= 2` with a `0xDEAD…` marker when `powered_off` or context mismatch (return 0) [F-V].
- **ep9 `UNMAP_CONTINUE`** (+424B in b3): 4-phase state machine (invalidate PTE low bits → per-segment CPU TLBI + `dsb` (**b3 gate goes right after this `dsb`**) → firmware-flush slot check (`powered_off==0 && flush_state==1` → panic `uat.c:3460`; else SPTM clears the slot) → `iommu_unregister_mapping` + frame refcount release) [F-V].
- **ep3 `UNMAP_TABLE`** (+420B in b3): clears `*ttep = 0`, `dsb`, TLBI, `dsb`, drops page-table refcounts; b3 inserts the gate after the TLBI [F-V].
- **`sapt_update_permissions_uat_unmap_sync`** (SlGJNF's T8150 name [F-V]): a SAPT-permission mutation with the same post-TLBI gate; SlGJNF census shows `S3_3_C4_C2_1` reads concentrated in the translation-mutation cluster including this function, `sptm_broadcast_tlbi`, `frame_release`, `release_shared_root_pt` [F-V].
- **`uat_state_get_root_table_paddr`** (ep9 in dunkeyyfong's t8122 numbering; read-only accessor): grew by exactly 0 bytes b1→b3 — the guard is placed where translations change, not where they are inspected [F-V, SlGJNF §4].

Batch sizes: `uat-mapping-limit` default 256 pages/batch; page size constant `0x4000` (16 KB); context IDs limited to `0..0x3F` (ep7/ep9 tolerate `0x40`=64 for the shared/firmware slot; ep11 rejects `>= 0x40`) [F-V, rowanwang67].

---

## 4. The firmware-side peer (shared-state aliasing)

From dunkeyyfong's fetched `agx_rtk_gxf_code_excerpt.txt` (t8122, `armfw_g16p.im4p` blob1 `__TEXT.__gxf_code`) [F-V] and rowanwang67's H-offset map [F-V]:

- RTK functions `__rtk_mmu_uat_flush_request` (`0xfffffc000005c65c`), `__rtk_mmu_uat_idle` (`0x…5c7a4`), `__rtk_mmu_uat_wake` (`0x…5c86c`) all funnel through a wrapper at `0x…5c7f4` that takes a **Dekker lock at `state_object+0x10` with peer ID 1** (`_dekkerlock_lock` at `0x…5c8b0`: flag bytes +0/+1, `turn` u32 at +4). Full disassembly of the lock/unlock pair is in the fetched excerpt.
- Firmware writes: `state+0x638` (idle writes 1 / wake writes 0 — the `powered_off` byte), clears `state+0x14` and `state+0x11` on unlock — matching SPTM-side `H+20` (turn) and `H+17` (peer flag) when the two state objects alias [F-V, both repos].
- rowanwang67 resolves the aliasing question: `H` is the DT `gfx-handoff-base` physical shared region; `H+16/+17` are the two Dekker flag bytes, `H+20` the turn word, `H+24` the firmware-active context id, `H+32+24*ctx` the 65 flush slots, `H+1592 (0x638)` `powered_off` [F-V]. In 27.0 the **firmware participates in the Dekker protocol but SPTM does not** (SPTM's `H+16` stays 0; only firmware `H+17` toggles, ~1,200/s under load per their µs-scale sampling on A15); b3 adds SPTM as a Dekker peer and bumps the handoff magic `0x4B1D…0002 → …0003` [F-V].
- **Runtime enablement**: `uat_is_enabled()` requires `/arm-io/sgx` present and `/chosen` `gpu-iouat` (4-byte); **missing property ⇒ enabled**; iBoot writes `gpu-iouat=0` only if a fuse-gated feature check (id 0xa) returns 0. On M3 the feature function is literally `mov w0,#1; ret` (always enabled); on A15 it reads a fuse word — DT evidence (A15-specific UAT verification keys) strongly suggests retail A15 UAT is active. SPTM-side subsystem table (`"uat"` at index 3, ops `+8` → `uat_is_enabled`) gates initialization [F-V, rowanwang67 README §一.4].

---

## 5. Userland reachability — contested and settled claims

- **SlGJNF §11 negative result** [F-V]: analyzed `AGXDeviceUserClient` in `com.apple.AGXG18P` (T8150 27.0.1) as the only user-client class in the GPU kext; its `externalMethod` at `0xfffffe00085553b0` bounds-checks selector ≤ 17, 12 live handlers of 18, all thin stubs into a sampling/telemetry body (`pre_sample_idx`, 32-byte buffers) — concluded "the AGX user client does not reach UAT mutation" and that reachability remains unexplained by this surface.
- **rowanwang67 correction** [F-V, 20/20-pass verifier]: the function SlGJNF analyzed is **not `AGXDeviceUserClient::externalMethod`** but a power/statistics method (vtable slot `+0x358`) of **`AGXArmFirmwareASC`** (proven by `getMetaClass()` slot → `AGXArmFirmwareASC` metaclass global), and SlGJNF's VAs all carry a fixed `+0x203DC` mis-mapping (jump-table fingerprint matches offset-for-offset at the corrected base `0xfffffe0008534fd0`). The **real** `AGXDeviceUserClient::externalMethod` (G18: `0xfffffe0008509fb4`) only special-cases selector `0x107` and tail-calls `IOGPUDeviceUserClient`'s dispatcher, which owns selectors 0–55 across two 24-byte-stride tables — including `s_new_command_queue` (6), `s_delete_command_queue` (7), `s_new_resource` (8), `s_submit_command_buffers` (25). No private entitlement is needed for the default table A; table B (clients with `com.apple.private.gpu-restricted` / `com.apple.developer.gpu-restricted`) still leaves 6/7/8/25 live [F-V, rowanwang67 §8].
- Net status: **SlGJNF's exclusion of `AGXDeviceUserClient` is disputed by a fetched, scripted verification on the same T8150 binary**; the inherited `IOGPUDeviceUserClient` dispatch table is the credible userland entry surface to the mapping/context lifecycle. Both repos agree this is static reachability only — no source demonstrates a won race or a silent primitive. SlGJNF's negative result remains accurate for the function it actually analyzed (the `AGXArmFirmwareASC` telemetry method): nothing in that 0–17 surface issues UAT mutations.
- On-device activity proof (A15, retail 27.0): a sandboxed, self-signed app with no private entitlements drove `clientType=1` connections; kernel-side `IOUAT` debug logging measured in one 26.6 s stress phase: `prepareFWUnmap` 56,183; `doMap` 114,086; `doUnmap` 226,701; `commitUnmaps` 392,419 calls — with **zero SPTM assertions, zero panics, zero failed UAT PPL ioctls** [F-V, rowanwang67 runtime validation]. This is a negative boundary for naive concurrent hammering, not a bypass.

---

## 6. KRW influenceability — what public sources claim

The parent task's premise (KRW already held) maps to how the repos themselves use KRW:

1. **Observation/oracle role (all repos)**: KRW is used **read-only** to sample the shared `H` page — `H+24` (firmware active ctx), `H+1592` (`powered_off`), `H+32+24*ctx` (`flush_state` distribution), the AGX mode-flag byte, `ttbat_lock` — as a race detector. dunkeyyfong's `poc/krw_baseline.c` (fetched [F-V]) is exactly this: weak-stubbed `krw_read_u8/u32/u64` dumps of `H`, slot array, ctx pointer, verify flag. rowanwang67 additionally ORs bits into XNU's `IOUAT` debug-log mask byte (`0xfffffff00ad97610`-family, build-specific) to count kernel-side calls — a **write**, but only to a diagnostic byte [F-V].
2. **"Needs KRW" claim**: the Telegram-indexed opa334-era statement [SI] that the found SPTM vulnerability "isn't usable yet as it needs kernel read/write access" is consistent with the structural picture: the race window is between two firmware domains, and a userland-only attacker cannot sample/restore state fast enough to convert a losing interleaving into a clean one. dunkeyyfong stages it explicitly: "Getting further requires either much tighter timing or a KRW-assisted restore of the state SPTM expects to find, so the interleaving survives validation" [F-V, §5 "Pitfall"]. This is the repos' framing, not an independently verified fact.
3. **SPTM telemetry sysctls**: `kern.sptm.event_counters.UAT_UNMAP_{MARKED,PROCESSED,UNMARKED}` are named by AGXG16P and usable as a no-KRW race detector [F-V, dunkeyyfong]; rowanwang67 reports that on retail 27.0 A15 these sysctls are **not registered** (all six absent) [F-V, runtime validation follow-up].
4. **Panic ≠ bypass**: every fetched source stresses that a race that trips a `VIOLATION_UAT` assertion (36 strings, unchanged b1→b3 [F-V]) is SPTM working; the research goal is a slot/PTE state change that passes the post-condition check. No public source claims that achieved state.

---

## 7. Key findings (summary)

1. **The guarded SPTM functions are driven from the kernel by XNU's `IOUAT` (IOUnifiedAddressTranslator) layer** — `doMap`/`doUnmap`/`queueUnmap`/`commitUnmaps`/`prepareFWUnmap`/`setClientContextID`/`removeClientContextID`/`taskDied` — reached via `pmap_iommu_{map,unmap,ioctl}`, with ioctl numbers `0xBEE1` (REMOVE_CONTEXT_ID) and the 48864/48865/48870 family [F-V, multiple repos, per-SoC addresses differ].
2. **The kext-side drivers are the AGX GART/context classes**: `AGXGartG16/14::setContextID` (vtable +0x80), unmap (+0x88), `AGXSecureGart::mapInThisGart`/`unmapFromThisGart`, the context-ID allocator with its 6 descriptor-class callers, and the RTBuddy power-state path for the firmware peer [F-V].
3. **Triggering events** (public-claim inventory): command-queue create/destroy (`s_new/s_delete_command_queue`), resource create/destroy (`s_new_resource`, sel 9), command-buffer submit (sel 25), mapping/unmapping of resources (esp. VAs in the GPU carveout window `0xFFFFFFA0C0000000–0xFFFFFFA17FFFFFFF`), task death (`taskDied`), and GPU idle/wake power transitions (firmware side, via DT-tunable timers) [F-V].
4. **Locking topology in 27.0.1**: SPTM holds `ttbat_lock` + per-state latch `state+26`; XNU holds `IOUAT+40` per instance and a global lock only for SET/REMOVE context ioctls; the AGX firmware holds its own Dekker lock at `H+16` — **no common lock between SPTM and the firmware in 27.0.1**; b3 makes SPTM a Dekker peer and adds post-TLBI GMMU verification gated by the `verify-gmmu-tlbis-at-sync` DT property [F-V].
5. **Userland reachability**: SlGJNF's "AGX user client excluded" is disputed by a fetched 20/20-verified correction on the same T8150 binary (wrong function analyzed — an `AGXArmFirmwareASC` telemetry method, with a `+0x203DC` VA shift); the real `AGXDeviceUserClient` inherits `IOGPUDeviceUserClient`'s 56-selector table with the queue/resource/submit selectors live in both table A (unentitled) and table B (restricted) [F-V].
6. **Per-SoC variance is material**: `t8150` vs `t8122` vs `t8110` images differ in offsets, function sets, and even which system register the gate's bounded-wait math uses (A14 has zero `S3_3_C14_C0_6` reads). Any T8150 attack-surface analysis must use T8150 addresses; A15/A17 numbers are directional only [F-V, issue #2 + both repos].
7. **No public source claims a working SPTM bypass or a race win**; the strongest public results are (a) a 27.0-negative boundary (56k+ `prepareFWUnmap` calls, zero panics), (b) µs-scale observation that only the firmware half of the Dekker protocol is exercised on 27.0, and (c) a claimed port of Terminus-KRW-based borrowed-`uid=0` on A15 which the porters explicitly label **not** an SPTM bypass [F-V, rowanwang67 README].

## 8. Open questions (per public sources)

- Whether `sapt_update_permissions_uat_unmap_sync` (SlGJNF's T8150 anchor) and `sptm_uat_unmap_continue` (rowanwang67's A15 ep9) are the same function across SoC images — string anchors differ and no public source reconciles them on T8150.
- The b3 gate's behavior on timeout (proceed vs abort) — dunkeyyfong marks it unresolved for t8122 [F-V §7].
- Whether `H+24` (firmware-active context id) actually changes at runtime: the only firmware-side setter has no static callers; needs read-only device observation [F-V, rowanwang67 §7.3/I3].
- T8150-specific kernel-side address tables (IOUAT/AGXG18P) are only partially published; the full A15-quality call-chain reconstruction for G18P is not public.
- Whether the 27.4 betas move the guarded surface again (820.60.12 → 820.80.2 per blacktop shard watch [F-V, issue #2 comment; SI for the shard]).

---

## Search queries used (for the record)

Websearch: `IOUAT UAT_PPL_IOCTL_REMOVE_CONTEXT_ID XNU kernel SPTM`; `sapt_update_permissions_uat_unmap_sync SPTM kernel caller analysis`. Webfetch: SlGJNF repo page + GitHub API tree/issues; dunkeyyfong repo page + GitHub API tree + 8 raw files; rowanwang67 raw README, `static_model/UAT_STATIC_MODEL_COMPLETE_27_0.md`, `reachability/AGX_UserClient_UAT_Reachability.md`. The rowanwang67 `runtime_validation/` and remaining `static_model/` documents were seen via search excerpts only (F-X/SI) except where explicitly fetched.

*Report date: 2026-12-30. Author: research subagent. All fetched artifacts cached under `/tmp/opencode/krw-research/`.*
