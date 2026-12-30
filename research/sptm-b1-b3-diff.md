# Source-reported SPTM diff: iOS 27.0.1 / 27.2 Beta 1 → 27.2 Beta 3 (iPhone18,4)

Research date: 2026-12-30. Scope: consolidation of the public repository analysis at [SlGJNF/iOS27.0.1-SPTM-Research](https://github.com/SlGJNF/iOS27.0.1-SPTM-Research) (README fetched in full this session), plus independently verified acquisition metadata. **Report-only: no firmware downloaded, no binaries decoded, no scripts run, no exploit developed.** All binary-level findings below are researcher-reported and attributed; none were independently reproduced in this workstream.

## Provenance and verification status

- The diff analysis is authored by the repository owner (`SlGJNF`, redirected from `IvanIVGrozny`), credits opa334 for patch-boundary information and Lakr233 for the TLB research idea, and explicitly states: **"This document characterises the fix. It does not present a working exploit."**
- The repository contains **no firmware binaries and no releases**; the README describes extraction from stock IPSWs.
- Acquisition metadata for both beta builds was independently confirmed against Apple's CDN before the report-only clarification (HTTP 200, sizes/SHA-256 via HEAD, BuildManifest build IDs `24B5084k`/`24B5099f`, `iPhone18,4`, board `d23ap`, chip `0x8150`). No IPSW was downloaded.
- The README includes a five-entry corrections log documenting prior analytical errors (dead instrumentation misread, gate offset `0x148`→`0x91`, spin bound 7,488→200,000 ticks, status-register role). This is transparency about method, and also a reason to treat fine-grained numbers as author-reported rather than settled.

## Corpus

| Build | Kernelcache | SPTM image |
|---|---|---|
| 27.0.1 | `24A446` | `SPTM-820.40.18` |
| 27.2 beta 1 | `24B5084k` | `SPTM-820.40.18` |
| 27.2 beta 3 | `24B5099f` | `SPTM-820.40.23` |

**Key researcher observation:** 27.0.1 and 27.2 beta 1 ship a **byte-identical SPTM image**. **[CORRECTED 2026-12-30 by independent decode: FALSE — 27.0.1 ships `SPTM-820.0.22`, not b1's `820.40.18`. The race-window function shape is identical in both, so the fix analysis below stands; see [`sptm-binary-verification.md`](sptm-binary-verification.md) §1–3.]** The entire SPTM delta of this period is beta 1 → beta 3, so a 27.0.1 → beta 3 SPTM diff equals the beta 1 → beta 3 delta. This makes the reported diff directly relevant to the user's requested 27.0.1 comparison, and it warns against attributing two releases' worth of unrelated change to a single fix.

## Scale of the change (researcher-reported)

| Metric | beta 1 | beta 3 | delta |
|---|---|---|---|
| SPTM `__text` size | `0x61340` | `0x62038` | **+3,320 B** |
| `dmb ish` full barriers | 3 | **27** | **+24** |
| `hint #62` | 4 | 10 | +6 |
| reads of `S3_3_C14_C0_6` (tick counter) | 18 | 41 | +23 |
| reads of `S3_3_C14_C0_0` | 7 | 23 | +16 |
| strings | — | — | +21 added, 3 removed |

## Added/removed strings (selected)

```
+ uat_sync_outer_tlb_sapt_flush
+ VIOLATION_T8110_DART_UNGANG_GAPF_RACE
+ uat_dekkerlock_lock / uat_dekker_gate_lock
+ verify-gmmu-tlbis-at-sync / gmmu-tlbis-at-retype
+ gmmu-tlbi-verification-reg / gmmu-tlbi-verification-bit
+ %s: Failed to verify TLBI
+ %s: UAT Dekker {lock,gate} acquisition timed out after %llu ns ...
+ %s: relaxed_rw_protections and allow_pte_remap are not supported together
- wrprot
```

## Guarded functions (researcher-reported, matched by string anchors)

| Function | beta 1 | beta 3 | size b1→b3 |
|---|---|---|---|
| `sptm_uat_remove_ctx_id` | `0x…0b7acc` | `0x…0c7acc` | 0x420 → 0x5c4 |
| `sapt_update_permissions_uat_unmap_sync` | `0x…0b847c` | `0x…0c8620` | 0x34c → 0x4f4 |
| `sptm_uat_prepare_fw_unmap_continue` | `0x…0b95b0` | `0x…0c98fc` | 0x34c → 0x4f0 |
| `uat_state_get_root_table_paddr` | `0x…0b8100` | `0x…0c82a4` | 0x37c → 0x37c (**unchanged**) |

The three translation-**mutation** functions each grew ~0x1A8; the read-only accessor grew by exactly zero — the guard is placed where translations change, not where they are inspected.

## Mechanism characterized by the source

- A **per-CPU mutual-exclusion gate** (single byte at `per-CPU state + 0x91`, bit 0; five test sites, one clear site) implemented as a Dekker-style lock.
- A bounded spin against an SPTM-private tick counter: deadline `0x30d40` = **200,000 ticks ≈ 8.33 ms** at 24 MHz — a millisecond-scale budget suggesting long guarded sections.
- **24 new `dmb ish` full barriers** — the densest structural change, indicating an ordering fix.
- The gate serializes SPTM against the **GPU's GMMU TLBI engine** (the release-site function references 209 strings including `/arm-io/sgx`, `agx-address-space-mgmt-mode`, `gmmu-*`, `/arm-io/sapt`).
- An **opt-in GMMU TLBI verification** path via boot properties (`verify-gmmu-tlbis-at-sync` requires `gmmu-tlbi-verification-reg`), with "Failed to verify TLBI" as an engineering/debug panic rather than a shipping-user crash.
- A new refusal: a PTE that can be remapped may no longer also have relaxed read/write protections.
- An undocumented status register `S3_3_C4_C2_1` is used as a check-then-barrier (16 masked reads, 0 comparisons, 0 poll loops — excluding counter or quiesce-wait semantics).

**Source's interpretation:** the beta-1 window allowed a PTE write and TLBI issue unordered and unserialized against the GPU's concurrent invalidation engine; if the GMMU completed an invalidation for an overlapping range inside the window, the GPU could retain a translation the page table no longer describes. Beta 3 closes this on three axes: ordering (barriers), exclusion (per-CPU gate), and verification (optional TLBI confirmation). The researcher calls this the signature of a **concurrent TLB-invalidation race** being closed.

## Reachability — negative result

The source analyzed `AGXDeviceUserClient` in `com.apple.AGXG18P` (18 selectors, 12 live, 6 error-path) and found only statistical-sampling/power-telemetry stubs: **no live handler issues an unmap, permission change, or stage-2 table access.** On the analyzed build, the AGX user client is excluded as a driver for the guarded UAT mutation. Reachability of the race from an unprivileged context therefore remains unexplained; other in-kernel paths or other kexts are not ruled out.

## What this diff does and does not establish

- **Supports:** a substantial, researcher-observed synchronization hardening of SPTM's translation-mutation paths between 27.2 beta 1 and beta 3, on iPhone18,4/T8150, with 27.0.1 shipping the pre-change SPTM image (820.40.18). This is consistent with — but does not confirm — the rumored 27.2 Beta 3 SPTM-bypass patch.
- **Does not establish:** that the change fixes a bypass usable on 27.0.1; any attacker-reachable path (the most obvious surface is excluded); a CVE mapping; whether beta 2 already contained the change (boundary unresolved); or any working exploit. The source itself presents none.
- **Boundary caveat:** opa334's October 17 statement names "27.2 Beta 3" as the rumored patch and is the README's stated information source, but opa334's wording is explicitly a rumor. No Apple source connects these binary changes to the October claim or to CVE-2026-145396/145402 (which Apple fixed in 27.3 under Secure Exclaves).

## Reproduction pointers (not executed under report-only scope)

The README's Appendix B describes extraction (`Firmware/sptm.t8150.release.im4p` → LZFSE `bvx2` decode → arm64e Mach-O), the expected decoded sizes (**1,261,600 bytes** for 27.0.1/b1, **1,327,136** for b3), and verification scripts (barrier census, gate-byte scan, function pairing, timeout-constant decode, status-register census, AGX jump-table dump). None of these were run in this workstream; they are recorded so the diff's claims can be independently checked later if scope changes.

## Sources

- Repository README (fetched in full): https://raw.githubusercontent.com/SlGJNF/iOS27.0.1-SPTM-Research/main/README.md
- Repository: https://github.com/SlGJNF/iOS27.0.1-SPTM-Research
- opa334 patch-boundary statement (rumor-framed): https://infosec.exchange/@opa334/117456791363298956
- Verified beta acquisition metadata: `research/corrected-comparison-sources.md`
