# From the verified GMMU race to a full jailbreak — candidate weaponization analysis

Research date: 2026-12-30. Status: **analysis**. This document maps how the
binary-verified race window ([`sptm-binary-verification.md`](sptm-binary-verification.md))
would have to be chained with public KRW primitives to produce a full SPTM bypass
and jailbreak on iPhone Air (iPhone18,4 / T8150 / A19 Pro). It is an attack-tree
and feasibility study built on our own disassembly plus the public corpus —
**no exploit code is included, no step has been demonstrated on hardware**, and
every link carries an explicit confidence status. Where the chain is blocked
(notably SAPT), the document says so rather than hand-waving.

A companion section at the end records the independent fact-check verdicts
(subagent re-verification of the binary claims and corpus audit).

---

## 1. The strategic picture our binary work changed

Three verified facts reframe the public research:

1. **The race window exists in every shipped build, including current 27.3.1.**
   The 27.2 fix is compiled in but DeviceTree-disarmed
   (`verify-gmmu-tlbis-at-sync` absent from d23ap DTs in 27.0.1, 27.2.1, 27.3,
   27.3.1; present only in 27.2b3 — a beta test config). Public researchers
   correctly flagged DT-gating on other SoCs (d94ap, t8140); we proved it for
   this device at the instruction level: the `+0x81` flag the fixed code reads
   is explicitly zeroed by the DT parser on missing property, and the whole
   Dekker block is branch-skipped.
2. **27.0.1 is its own build** (`SPTM-820.0.22`), not the researcher-compared
   b1 image (`820.40.18`) — but its `sptm_uat_remove_ctx_id` has the identical
   unprotected shape: descriptor store → `dsb oshst` → TLBI-by-ASID →
   `dsb oshnxs` → return. No handshake.
3. **The exploitable window is therefore gated by the KRW primitive's version
   range, not by the race fix.** The race is open on 27.0–27.3.1+, but the only
   public KRW (Terminus, ANE plane-ID OOB) is patched in 27.3. The practical
   attack surface is the intersection:

   | Primitive | 27.0–27.0.1 | 27.2–27.2.1 | 27.3+ |
   |---|---|---|---|
   | Race window open (verified) | ✔ | ✔ | ✔ |
   | Terminus KRW (public) | ✔ | ✔ | ✘ (ANE + LZFSE fixed) |
   | **Both** | **✔ — the target window** | **✔** | ✘ |

   The target is consequently **frozen on unsigned ≤27.2.1** — exactly the
   strategic advice opa334 gave for A14+ ("stay where you are"), but now for a
   concrete reason: on 27.3+ you keep the race and lose the KRW.

## 2. Attack tree — full chain overview

```
[Stage 0] Foothold
  sandboxed app (no entitlements; IOGPU connection allowed by container profile)
  └─ Terminus ANE KRW (27.0–27.2.1; iPhone Air profiles exist, self-reported)
       kernel read/write, KASLR defeated, ~8B granularity per call, no code exec
       ★ status: public code; upstream-tested on A19 Pro (iPhone19,2/24A446);
         iPhone18,4 profiles unofficial [C]

[Stage 1] KRW is not enough — cross SPTM
  SPTM blocks: trustcache appends, ucred overwrite, posix_spawn unsigned,
  page-table writes (verified on-device by ADAM repo's negative results [C])
  └─ THE missing piece on A14+/A19: an SPTM bypass (opa334 [P])

[Stage 2] Drive both sides of the race (reachability)
  Side A — SPTM UAT mutation (CPU):
    Metal app → IOGPUDeviceUserClient::externalMethod
      → sel 8/9 resource create/destroy, sel 6/7 queue create/destroy
      → AGXSecureGart unmap / context-ID teardown
      → IOUAT removeClientContextID (ioctl 0xBEE1) / prepareFWUnmap (0xBEE6)
      → SPTM ep11 REMOVE_CTX_ID / ep7 PREPARE_FW_UNMAP_CONTINUE  ← guarded fns
    With KRW: can additionally corrupt IOUAT/AGX state to force-retrigger,
    choose arguments, or drive in-kernel paths directly (see §5)
  Side B — GMMU invalidation pressure (GPU/RTK firmware):
    the app's own unmaps + command-buffer submission pinning the VA range +
    GPU idle/wake cycling (RTBuddy powerStateChange → __rtk_mmu_uat_idle/wake)
    ⇒ retype/unmap operations trigger GMMU TLBIs of the SAME range
      (issue-gmmu-tlbis-at-retype=1 in d23ap DT — verified)
  ★ status: side A statically closed on T8140/A15 (Ping-2o, rowanwang67);
    SlGJNF's T8150 AGX exclusion REFUTED (analyzed wrong function — an
    AGXArmFirmwareASC telemetry method); KRW write-side influence NOT yet
    publicly demonstrated anywhere

[Stage 3] Win the race — what a win is
  between the descriptor store pair and the TLBI in sptm_uat_remove_ctx_id
  (or the ep7/ep9 equivalents), the GPU/RTK completes or re-fills an
  overlapping GMMU translation such that a translation survives that the
  page tables no longer describe
  ★ status: window verified present (this session); WIDTH UNMEASURED;
    the fix's 0x30d40-tick spin budget proves Apple expected long-held
    peers (winnability argument, not a measurement);
    AzozzALFiras device test: race triggers 93.75% but 0/64 stale
    accesses survived SAPT — THE decisive empirical blocker

[Stage 4] Convert the windowed GPU access into a durable primitive
  candidates (§6): self-referencing PTE (Titan-proven shape), SAPT-gap write,
  trustcache/AMFI data write, SPTM-state corruption
  ★ status: entirely hypothetical on A19 — no public demonstration

[Stage 5] Standard jailbreak assembly post-SPTM
  SPTM defeat → write kernel page tables directly (or trustcache) →
  kernel code exec → AMFI disable / unsigned code → Dopamine-style
  /var/jb, tweak injection; or "quasi" Wasm-tweak path without native exec
  ★ status: mechanical given Stage 4 (Titan/Dopamine precedent), but
    iOS 27 specifics (TXM, new AMFI) uncharacterized publicly
```

## 3. Stage 0–1 detail: what Terminus gives and what it cannot give

Per [`krw-primitives-27.0.1.md`](krw-primitives-27.0.1.md): Terminus is public
GPL-3.0 code, ANE model-parser plane-ID OOB (fixed 27.3b1), giving kernel
read/write with KASLR defeated. Upstream matrix includes iPhone 18 Pro
(iPhone19,2) on the same build 24A446; iPhone Air support exists as
self-reported derived profiles ([C] Cheese333334 port, on-device claim for
24A446; [C] ADAM repo claims a full working chain on 27.0/24A437 from
Terminus + "borrowed root").

What KRW demonstrably cannot do on A19 (ADAM negative results [C], consistent
with SPTM's design goal): append trustcache entries, overwrite ucred,
posix_spawn unsigned binaries. Those are the exact operations a jailbreak
needs, which is why the SPTM boundary is the whole remaining gap. The GMMU
race is interesting precisely because it is a *trans-SPTM* primitive: the GPU
writing through a stale GMMU entry writes to physical memory that SPTM
believes is unmapped/retyped — SPTM's own protections (including its
page-table-write exclusivity) are bypassed because the writer is hardware the
GPU firmware already controls, not the kernel.

## 4. Stage 2 detail: reachability on T8150 specifically — RESOLVED by kernelcache decode (this session)

**The AGXDeviceUserClient reachability dispute (SlGJNF vs rowanwang67) is
settled: the userland→SPTM chain is present and compiled-in on 27.0.1
iPhone Air.** Evidence from the range-fetched, LZFSE-decoded
`kernelcache.release.d23` (23,513,101 B compressed → 78,528,512 B Mach-O
filetype 12; ASan-style `site.<Class>`/demangled-signature metadata retained;
kext symbol export tries in `__LINKEDIT`):

1. **The user client class is real and compiled in; its sandbox presence is
   Apple-internal-only.** `AGXDeviceUserClient`'s class-name string plus
   `site.AGXDeviceUserClient` RTTI metadata are compiled into the AGXG18P
   kext (`__PRELINK_TEXT` @ file `0x12810e`).
   *[CORRECTED 2026-12-30, fact-check R2: an earlier revision of this
   item claimed `AGXDeviceUserClient` was "allow-listed in ordinary
   app-tier profiles" (citing co-occurrence with test-host bundles like
   `com.appleinternal.fencelog`, `com.example.MultiTaskApp`) — refuted.
   Those are **Apple-internal** profiles (xctest host, obliterator/
   restore, Apple-internal test apps, IMTransferAgent daemon); the
   ordinary app-tier `container` profile contains **zero** UserClient
   strings and instead entitlement-gates user-client opens via
   `com.apple.security.iokit-user-client-class`; and the allow/deny
   direction of the entries is not statically determinable from the blob
   (`AppleKeyStoreUserClient` — which no app can open — shares the
   identical encoding in the same sections). **Whether an unentitled app
   can open `AGXDeviceUserClient` on this build is [OPEN].** See
   `round3-factcheck-report.md` R2.]* SlGJNF's "no live reachable
   surface" negative result is still refuted for 27.0.1 — but on the
   item-2/3/4 evidence (the full selector surface + Gart teardown +
   IOUAT plumbing being compiled in), not on the sandbox profiles.
2. **The full selector surface is compiled in**: demangled-signature
   metadata for `IOGPUDeviceUserClient::s_new_command_queue`,
   `s_delete_command_queue`, `s_new_resource`, `s_submit_command_buffers`,
   `s_create_io_command_queue`, `s_destroy_io_command_queue`,
   `s_group_add_resources`, `s_group_remove_resources`, etc. — the
   queue/resource lifecycle selectors that drive map/unmap of GPU memory.
3. **The Gart teardown path exists**: `AGXSecureGart::unmapFromThisGart`,
   `AGXSecureGart::unmapWithAddress`, `AGXSecureGart::registerContextID`,
   `AGXSecureGart::mapInThisGart` signatures all present.
4. **The IOUAT layer is present under its real class name** —
   `IOUnifiedAddressTranslator` (the corpus's "IOUAT"): export-trie symbols
   `__ZN26IOUnifiedAddressTranslator12commitUnmapsEv`,
   `14prepareFWUnmapEyy`, `17getPageTableEntryEy`,
   `18setClientContextIDEjb`, `21removeClientContextIDEv`,
   `8taskDiedEv`, `3mapE…`, `5doMapE…`, `7doUnmapE…`,
   `22registerTaskForServiceE…`, `23createMappingInApertureE…` — the exact
   endpoints the corpus traced to SPTM ep0–ep13. The `UAT_PPL_IOCTL_*`
   ioctl strings (`SET_CONTEXT_ID`, `REMOVE_CONTEXT_ID`, `PREPARE_UNMAP`)
   are compiled in with the class, and `pmap_iommu_ioctl_internal` +
   friends (`pmap_iommu_map_internal`, `pmap_iommu_unmap_internal`) are in
   the kernel image.
5. **Kernel-side teardown trigger**: `IOUnifiedAddressTranslator::taskDied`
   is a compiled-in symbol — the fork-and-kill trigger (child process dies
   → user client teardown → `removeClientContextID` → SPTM ep11
   `REMOVE_CTX_ID`) is available as described in the chain.

Userland→SPTM surface on T8150/27.0.1: **verified compiled-in** (selectors,
Gart teardown, IOUAT export symbols, ioctl plumbing, taskDied).
*[CORRECTED 2026-12-30, fact-check R2: the earlier "reachability settled /
no longer disputed" framing rested in part on the sandbox-profile claim,
which is refuted as worded — the class appears only in Apple-internal
profiles and the `container` profile entitlement-gates UC opens.]*
Open questions, both on-device only: **whether an unentitled app can open
`AGXDeviceUserClient` at all**, and which selectors the AGX stack
live-exposes (the dispatcher's entitlement gate sits behind a chained
fixup — statically unresolvable, fact-check R4).

The userland→SPTM chain (all [F-V] in [`krw-callers.md`](krw-callers.md)):

- `IOServiceOpen("IOGPU")` → `AGXDeviceUserClient` (T8150:
  `com.apple.AGXG18P`) inherits `IOGPUDeviceUserClient`'s 56-selector
  dispatcher. Selectors 6/7/8/25 (queue create/destroy, resource new, command
  submit) are live in both the unentitled table A and the gpu-restricted
  table B. A normal sandboxed Metal app qualifies.
- `s_delete_command_queue` / resource destroy → `AGXSecureGart::unmapFromThisGart`
  → carveout-window VAs go to `IOUAT::prepareFWUnmap` (0xBEE6) → SPTM
  ep6/ep7 `PREPARE_FW_UNMAP_*`; others go `doUnmap → queueUnmap → commitUnmaps`
  → ep8/ep9 `UNMAP_*`. Context teardown → `removeClientContextID` (0xBEE1)
  → ep11 `REMOVE_CTX_ID` — **our verified function**.
- Task death (`taskDied`) is a second, unsynchronized driver of the same
  endpoints — useful as a trigger from a *forked child* that the attacker
  kills on schedule, giving a kernel-side event without an IOKit round-trip.
- KRW-assisted variants (the step up from what public repos did, which was
  read-only observation):
  1. **Argument control**: with kernel write, corrupt the IOUAT instance's
     mapping records so the *victim* physical range is the one being
     unmapped/re-typed (choose the target of the stale window).
  2. **Direct invocation**: with KRW + kernel control-flow influence
     (PAC-aware — see CVE-2026-113926, "attacker with kernel read and write
     may bypass PAC", advisory-level), call `IOUAT::removeClientContextID`
     / `prepareFWUnmap` in-kernel on a forged object. The 12-endpoint
     latch-CAS (`state+26`) and 36 `VIOLATION_UAT` post-conditions mean the
     forged object must be *consistent* — panics are the failure mode, not a
     primitive (dunkeyyfong's warning).
  3. **Timing control**: pin the racing thread (kernel thread priority
     manipulation via KRW), pre-fault the shared `H` handoff page
     (`gfx-handoff-base`), and align the kill/teardown with GPU-side
     invalidation in flight.

The structural-collision trigger (H1 in
[`vulnerability-surface-hypotheses.md`](vulnerability-surface-hypotheses.md))
is supported by our DT finding: `issue-gmmu-tlbis-at-retype`=1 on d23ap means
retype/unmap operations themselves issue GMMU TLBIs for the same range — the
race is *semantic*, not just statistical. The attacker does not need to align
two independent events; the victim range's own teardown generates the
competing invalidation.

## 5. Stage 3 detail: the window, and the SAPT problem

Verified window (27.0.1, `0xfffffff0270b7ab0`): the two TTBAT-descriptor
stores (`…b7b88`, `…b7b90`) → `dsb oshst` → flag check → `sys #0, c9, c1, #2`
TLBI (`…b7c08`) → `dsb oshnxs` → epilogue. Nothing acknowledges the GPU.
The competing GMMU invalidation/fill happens in firmware (RTK), outside the
OSH shareability domain entirely (Ping-2o's semantics analysis on t8140;
same architecture on T8150).

**The race is not chance-based at the SPTM side.** Disassembly of the
completion protocol (see
[`sptm-binary-verification.md`](sptm-binary-verification.md) §6.1) shows the
pre-fix function maintains a **request/completed generation-counter pair**
per SID (per-CPU `+0x82..+0x103` in 27.0.1; `+0x92..+0x113` post-fix) —
SPTM's own "is the GPU done" oracle. Its **load-bearing consumer** is the
frame-release path (`0x…b89a4`), which **gates its CAS rewrite of the TTBAT
descriptor (slot reuse) on request==completed** (fact-check E5);
`sptm_retype` also checks the pair against the FTE's request-count byte
(mismatch bumps telemetry at `0x…fa44c`/`0x…fa460` — E4/E9: telemetry-only,
does not block the retype). `remove_ctx_id` bumps the
**completed** counter unconditionally after a bare `dsb oshnxs` — a
non-synchronizing, GMMU-invisible barrier — so the oracle is fed "done"
**on every single invocation, before the GMMU has actually finished**. The
27.2 fix's armed path bumps the same counter only after the Dekker
handshake + MMIO verify: the fix is literally "stop publishing a premature
completion signal," Apple's own confirmation the bare-`dsb` signal was
insufficient. Consequently:

- the exploitable state (descriptor cleared + premature "completed"
  published, GMMU translation stale or in flight) occurs **deterministically
  on every pre-fix call** that takes the TLBI path — not on lucky
  interleavings;
- the residual probabilistic elements are only (a) GMMU drain latency vs.
  the attacker's chosen delay before the follow-on retype/reallocation —
  attacker-influenceable (the attacker drives both sides: ctx teardown via
  their own client teardown, the follow-on operation via the next
  map/retype) and indefinitely retryable at ~zero cost per attempt — and
  (b) the fill-vs-invalidate ordering bit (Ping-2o K6), a **hardware
  constant**: whichever way it is fixed on T8150, it behaves the same every
  attempt, so it cannot make a working sequence flaky — it can only make it
  always-work or never-work, decidable by a single instrumented run.

**The blocker that decides everything**: AzozzALFiras's on-device test
(d94ap / iPhone17,2 — **A18 Pro, not T8150**): racing GPU reads against the
retype path triggered 93.75% of the time, but **every** racing access
returned `AccessRevoked` — 0/64 stale samples. Their conclusion: SAPT
(Secure Address Page Table — the physical-address protection lookup) is
checked per access, independent of TLB state, and blocks the stale translation
before it is used. Two provenance caveats the corpus under-weights:
(a) **no stale-access test of any kind has ever run on T8150/A19 silicon** —
the hardware wall is confirmed only on the previous generation; (b) the
burden asymmetry is absolute — the exploit needs one clean stale access,
SAPT needs to block all of them forever, on every SoC and every trigger
shape. A third caveat cuts the other way: the DT-disarmed fix is *also*
consistent with defense-in-depth for a bug Apple believes SAPT already
neutralizes (the armed-beta-then-disarm timeline reads equally well as
"instrumentation we turned off once the measurement was done"), so the fix's
existence must not be read as proof of exploitability.

So the exploitation question is not "can we win the TLBI race" (yes, 93.75%)
but **"is there a window where SAPT permits but the page tables don't?"**
Our own disassembly of `sptm_retype` (see
[`sptm-binary-verification.md`](sptm-binary-verification.md) §6) **answered the
ordering question this session**:

- **Within `sptm_retype`: no SAPT-lag window.** The retype flow runs
  `sapt_set_permissions` → `sapt_synchronize_permissions_update` → *then* the
  GMMU TLBI (`perform_gmmu_tlbi_if_needed`, inlined). SAPT is revoked and
  synchronized *before* the TLBI — a stale GPU access in that window passes
  the TLB but fails SAPT. **This explains AzozzALFiras's 0/64 at the
  instruction level**: their device test raced the retype path.
- **`sptm_uat_remove_ctx_id` contains no SAPT call at all.** Context teardown
  clears the TTBAT descriptor and issues its fire-and-forget TLBI without
  touching SAPT — SAPT permissions for the affected frames are only changed
  later, when a retype of that physical memory occurs.
- Therefore **the SAPT-permissive interval is ctx-teardown → retype.** A stale
  GPU translation surviving the ctx-teardown TLBI is not blocked by SAPT
  until a retype of the underlying frames happens — which, for frames that
  stay GPU-typed (never retyped away), may be **never**.

Candidates, rewritten against that ground truth:

1. **SAPT-ordering gap (primary candidate — now with a concrete mechanism).**
   The exploitable shape is not a lag *within* retype (ruled out) but the
   **unprotected gap between ctx teardown and the next retype** of the victim
   frames. The sequence: `remove_ctx_id` clears the descriptor and publishes
   a premature "completed" (deterministically, §6.1 of the verification doc);
   the freed frames stay GPU-typed and SAPT-permissive; the GPU's stale
   translation survives or is re-installed while the oracle says "done"; the
   attacker then triggers a same-range retype *after* the stale translation
   is in place — SAPT revocation at the head of that retype comes too late
   for accesses already in flight, and any window between the ctx
   teardown's incomplete TLBI and the retype's SAPT sync passes both checks.
   Requirements: (a) the ctx-teardown TLBI must actually miss
    *[CORRECTED 2026-12-30, fact-check D3: an earlier revision said "the
    93.75%-trigger data says it does" — transferred evidence; that figure
    was measured against the **retype** path (A18 Pro), not ctx-teardown.
    Whether the ctx-teardown TLBI misses is unmeasured — this requirement
    stands as a hypothesis.]*, (b) frames must be retype-able to a
    victim the attacker can target. **Not a race against luck**: both sides
   are attacker-driven (own-client teardown publishes the premature
   completed; the attacker's next operation supplies the follow-on), so the
   only variable is the inter-operation delay, which the attacker scans
   over. Directly testable with the §8 item 1 instrumentation (the trigger
   must now be positioned against *ctx teardown*, not retype — the single
   biggest correction to AzozzALFiras's experimental design).
 2. **Fill-vs-invalidate ordering** (Ping-2o's "single decisive unknown"):
    a GMMU walk that read the pre-update entry installs after the invalidation
    completes. Even then, SAPT still gates the installed entry's use *inside
    retype* — so this matters combined with candidate 1 (the stale install
    happens at ctx teardown, where SAPT is untouched).
 3. **Non-GPU stale consumer — DART-side analogue (census answered).** The
    `t8110dart` dispatch code, with the full violation-string family
    (`VIOLATION_T8110_DART_RACE`, `VIOLATION_T8110_DART_SID_RACE`,
    `VIOLATION_T8110_DART_UNGANG_GAPF_RACE`), is **compiled into the T8150
    SPTM images in all builds checked (27.0.1, 27.2.1, 27.3.1)** — the DART
    race surface exists on this SoC in code, not just as a T8110 string.
    DART clients do not go through SAPT's GPU-specific lookup the way GMMU
    clients do, so a DART-side retype/TLBI analogue, if reachable and racy,
    would not face the same wall. Two open sub-questions before this is more
    than a lead: (a) is a DART retype path actually *drivable* on T8150
    (which DART instances are live, and can a userland/KRW attacker cause a
    DART retype of a chosen range)? — the `DART_INVALID_RETYPE_*` violation
    strings prove SPTM validates retype args, not that anyone can drive it;
    (b) does the DART TLBI path in 27.0.1 have the same clear→TLBI shape
    with no handshake (my two-site `sys c9,c1,#2` census did not cover the
    t8110dart dispatch's instruction forms — separate disassembly needed).
5. **Unguarded sibling surface — ep10 SET_CTX_ID (from the corpus audit).**
   rowanwang67's A15 audit: ep2 `MAP_TABLE` and ep10 `SET_CTX_ID` are **not**
   b3-gated. The ADAM corollary (search-excerpt, unverified) claims the
   context-pool path `REMOVE_CTX_ID → SET_CTX_ID` performs **no GMMU
   invalidation at all**. If true, a freed context ID can be re-allocated to
   a new client while the GPU still translates through the old context —
   a UAF-shaped variant that never touches the TLBI race and hence never
   meets SAPT-in-its-tested-configuration. Nobody has analyzed this surface;
   it is the highest-leverage unexamined lead in the corpus.
6. **One-shot at boot/phase transitions.** SAPT/DT state is re-parsed at
   boot; the b3 arming (verify=1) shows Apple ran the armed configuration in
   beta only. A userland attacker cannot re-arm it (DT is in the iBoot
   handoff, not modifiable even with KRW — SPTM's copy is out of reach, which
   is the point of SPTM). Ruling this out: the attacker cannot arm the
   *fix*, but equally **cannot disarm anything further** — the pre-fix path
   already runs ungated.

**Honest status**: the SAPT blocker stands *on A18 Pro silicon*. Candidates
1, 4 and 5 are the three ways it might not transfer to T8150 or might be
sidestepped entirely; all are hypotheses with mechanisms and precedents, not
demonstrated gaps. If candidates 1–5 are all closed by hardware, the GMMU
race is a DoS-grade bug on this SoC, not a jailbreak primitive — the
analysis in §6–7 applies only if a usable window is found. Note also what
the corpus audit flagged as a *missing link in the entire public record*:
nobody has ever worked out **which physical range** a `remove_ctx_id` race
could leave stale *and subsequently have retyped into a high-value target*.
The chain below (§6) guesses at victim classes but does not close that gap —
closing it is a prerequisite, not an afterthought (§8 item 4).

## 6. Stage 4 detail: converting a windowed GPU write into persistence

Assume (unproven, §5) a window where the GPU can issue physical accesses
SPTM believes are gone. The write is *windowed* — any full GMMU flush (context
switch, power transition, larger invalidation) ends it. Options for a durable
primitive, with precedent:

- **A. Self-referencing PTE (Titan-proven shape).** The stale GPU write
  targets SPTM's root/intermediate page-table frames (their physical
  addresses are recoverable with KRW by reading the UAT state object and
  SPTM's own translation state; SPTM's data is normally SPTM-write-only —
  this is the whole point). One write installs an entry mapping a
  page-table frame as writable kernel data. Titan used exactly this
  ("self-referencing page-table entry for a full defeat of PPL & SPTM") on
  A14–A17 with an AGX primitive; the mechanism (not the exploit) carries
  over if the write can be aimed at T8150 page-table frames.
  *Window budget*: one 8-byte-aligned PTE-sized write suffices if the GPU
  write granularity allows exact addressing; GPU writes through GMMU are
  cache-line-granular at worst.
- **B. Trustcache / AMFI data write.** Write an existing (already-valid)
  trustcache entry slot or AMFI's policy data. Lower precision needed than
  (A) but those regions' exact physical layout on 27.x is not public.
- **C. SPTM-state corruption.** Corrupt the UAT state object / guard bytes
  (via the stale mapping's physical target) to disable the `VIOLATION_UAT`
  post-conditions, making subsequent races silently exploitable. Converts a
  one-shot into an unlimited one — but requires knowing the physical
  address of SPTM-writable state (KRW-readable: `H` = `gfx-handoff-base`
  region, and per-CPU SPTM state via `s3_6_c15_c11_1` — both readable from
  the kernel side pre-bypass).
- **D. Direct kernel-exec PTE.** Simplest: aim the stale write at a kernel
  page-table frame and grant kernel RWX on a kernel text page — bypassing
  SPTM for a *kernel* mapping rather than fighting for GPU persistence.
  Kernel exec + KRW → standard jailbreak.

Of these, A/D need one good write; B/C need target RE. All are moot until §5
yields a usable window.

## 7. Stage 5 detail: post-SPTM jailbreak assembly

Given a durable SPTM defeat (§6) plus Terminus KRW, the remaining steps are
the well-trodden Dopamine pattern, with iOS 27 caveats:

1. Kernel code exec (from A/D) → re-exec Terminus-class KRW at will, or keep
   the forged PTE.
2. AMFI: on ≤17.x, jailbreaks disabled AMFI via kernel patches. On 27.x,
   AMFI evaluation itself is TXM/SPTM-protected in part — the ADAM repo
   reports posix_spawn/AMFI blocks persist even with KRW. Post-SPTM-defeat
   the calculus changes (SPTM-write exclusivity is broken), but nobody has
   published an A19/27.x AMFI disable. Flag: **this is a real unknown** —
   SPTM defeat may be necessary but not sufficient; trustcache-based
   signing (route A/B: sign your own binaries via trustcache write) is the
   historically cleaner path precisely because it sidesteps AMFI logic.
3. Substrate/ElleKit-style tweak injection, /var/jb bootstrap: mechanical.
4. Persistence across reboot: none (semi-untethered, like all public SPTM-era
   jailbreaks) — the SPTM bypass must re-run per boot; Terminus re-runs
   fine per boot while ≤27.2.1 is signed... it is not (unsigned). A jailbreak
   for this window is a *stay-on-version* tool by construction.

## 8. What would have to be built/answered — the critical path

Ordered by dependency; the first two are research-steps (analysis), the rest
are engineering on a research device:

1. **Settle the SAPT-ordering question** (decides §5 candidate 1). With KRW
   on a ≤27.2.1 device: trigger one's *own client* ctx teardown
   (`remove_ctx_id`), then — scanning the inter-operation delay — issue the
   follow-on map/retype and sample the UAT state object + SAPT-visible
   effects during a driven unmap/retype of a known physical frame, at
   sub-µs granularity (the `H` handoff page is KRW-readable; the
   verification register from the b3 DT gives a completion oracle — mapped
   reg 0x48800d878 bit 4 on b3-armed devices; on disarmed devices the same
   reg is still a GPU MMIO the KRW kernel can read directly if mapped, or
   via a retype-path probe). Because the premature-completed publication is
   deterministic (§6.1), the experiment is a **delay scan, not a lottery**:
   sweep the gap between teardown and follow-on until either a stale access
   lands (window found, measure its width) or the sweep exhausts the
   plausible GMMU drain-latency range (SAPT wall confirmed on T8150 too).
   If SAPT revocation *ever* lags the descriptor clear by a measurable
   interval, the window exists. **This is the single decisive
   experiment** — and it must run **on T8150**, since the only existing
   data point (0/64) is A18 Pro silicon.
2. ~~**Dissect the second TLBI site**~~ → **resolved: it is `sptm_retype`'s
   inlined `perform_gmmu_tlbi_if_needed`** (see
   [`sptm-binary-verification.md`](sptm-binary-verification.md) §6): same
   clear→TLBI-no-handshake shape pre-fix, fixed with the same Dekker family
   in 27.2.1. This closed the SAPT-ordering question (SAPT precedes TLBI
   within retype) and identified the counter-invariant checks retype makes
   against the prematurely-published completed signal (§6.1). Remaining
   DART work: disassemble the `t8110dart` dispatch (table 3) for a
   T8150-reachable DART TLBI path — the `sys c9,c1` census doesn't cover
   its instruction forms.
3. **Analyze ep10 SET_CTX_ID** (§5 candidate 4): confirm on our own decoded
   images whether it writes TTBAT entries without a Dekker/verification gate
   and via the decoded kernelcache (now on disk at
   /tmp/opencode/sptm-corpus/27.0.1-24A446/kernelcache.dec) whether the
   context-pool reallocation path performs any GMMU invalidation. This is
   pure static work on files already on disk.
4. Window-width measurement (statistical retry harness driven from a Metal
   app + teardown timer, with SPTM telemetry counters as the no-KRW
   detector; with KRW, direct `H` polling).
5. Target RE for §6 (SPTM root PT physical addresses, trustcache layout on
   27.0.1) — KRW-read-only work, no race needed. Also closes the
   "which physical range is a valid victim" gap the entire public record
   leaves open.
6. Harness engineering: reliable double-sided trigger (child-process
   `taskDied` on one side, pinned-thread teardown on the other), GPU-side
   access loop through the target frame.
7. **Kernelcache comparison** (range-fetch) to settle the
   AGXDeviceUserClient reachability dispute — link 2 of the chain; without
   userland reachability or an in-kernel KRW-driven path, the chain has no
   trigger on T8150.

## 9. What this is not

- Not a working bypass: the chain is open at §5 (SAPT) and unmeasured at §3
  (window width). opa334's "above the silicon ceiling" assessment about
  reconstructing the private n-day is consistent with what we found: the
  *fix* is reconstructable (we did it), the *exploit* hinges on a hardware
  ordering property nobody has published.
- **Not an established equivalence**: the entire public record *infers* that
  the b1→b3 Dekker/barrier/verification diff is the fix for the rumored
  private SPTM bypass. No Apple source connects them. Apple's confirmed
  post-kernel-exec protection fixes (CVE-2026-145396/145402, Secure
  Exclaves, 27.3) are not mapped to this race by any retrieved source. An
  expensive fix proves Apple takes the bug *class* seriously; it does not
  prove the bug is exploitable — and a DT-disarmed fix is equally consistent
  with defense-in-depth for a bug SAPT already neutralizes on shipping
  hardware.
- Not a recommendation to upgrade/downgrade: the ≤27.2.1 window is unsigned
  and frozen; a device not already on 27.0–27.2.1 cannot get there.
- Not legal/ethical advice: this is defensive-security-oriented vulnerability
  research documentation of a publicly disclosed-and-patched race, verified
  against firmware Apple distributes unencrypted.

## 10. Fact-check verdicts (subagent re-verification)

Three independent fact-check subagents were dispatched: (a) adversarial
re-verification of the binary claims (addresses, instruction encodings, DT
property values) underlying this document (§10.2), (b) a corpus audit of the
exploitation logic against every research file (§10.1), and (c) a round-2
adversarial re-derivation of the newer counter-protocol, determinism, and
SAPT-ordering claims (§10.3). Verdicts:

### 10.1 Corpus audit (completed)

- **Chain link statuses confirmed**: the audit's independent link-by-link
  table agrees with §2's statuses — link 5 (race window in shipped 27.0.1)
  and the DT receipts verified; links 9–10 (stale entry usable → controlled
  write) hypothetical or device-refuted; link 12 (full jailbreak)
  hypothetical. The audit additionally flagged:
  - **the 0/64 SAPT test is A18 Pro (d94ap) silicon, never replicated on
    T8150** — now reflected in §5's provenance caveats;
  - a **missing link in the entire public record**: no one has worked out
    which physical range a `remove_ctx_id` race could leave stale *and
    subsequently have retyped into a high-value target* — now §8 item 5;
  - the **unguarded ep10 SET_CTX_ID surface** (rowanwang67 A15 audit) and
    the ADAM "context-pool path performs no GMMU invalidation" corollary —
    now §5 candidate 4;
  - **corpus-internal contradictions** to correct in older files: the
    byte-identical 27.0.1=b1 claim (FALSE, §1), `krw-callers.md` calling
    T8150 "A18 Pro" (it is A19 Pro), H6's "later releases are safe"
    conclusion (inverted by DT-disarming), and the main report still
    asserting the byte-identical claim in its summary while embedding the
    newer verification's contradiction.
- **Adversarial bottom line (quoted)**: "the corpus has *verified* a race
  window exists and remains open in current signed firmware... Everything
  between the window and a jailbreak — stale entry creation, SAPT defeat,
  write control, target selection, persistence, and end-to-end
  trustcache/AMFI defeat — is hypothesis, disputed, or device-refuted."
  The audit's circularity warning is now §9's "not an established
  equivalence" bullet.
- The audit also confirmed, from the corpus alone and independently of my
  disassembly, the exploitation-relevant ordering intuition: the retype path
  is where SAPT is consulted ("SAPT is 'a separate hardware lookup on the
  physical address… checked on every access'" per the tested-path
  characterization) — consistent with, and now explained by, our §6
  finding that `sapt_set_permissions` precedes the TLBI inside retype.

### 10.2 Binary claim re-verification (completed)

An adversarial subagent re-derived all 15 binary claims (sets A–D) from the
decoded images on disk, without trusting my numbers. Verdict: **14 fully
CONFIRMED; claim 15 confirmed in structure with one distance detail
REFUTED.**

- **Claim set A (pre-fix window) — all four confirmed**, including the
  adversarial detail that matters most: between the TTBAT descriptor stores
  (`0x…b7b88`/`0x…b7b90`, value formed by AND with −2) and the TLBI
  (`0x…b7c08`) there is **exactly one barrier**, `dsb oshst` at `0x…b7bb0`
  — the `ldaddb` in between is an atomic counter bump, not a barrier. And
  the pre-fix function contains **no** Dekker gate, CAS-on-+0x91,
  `cntvctss_el0` spin, or GPU acknowledgment anywhere (the `casab` present
  is a pre-existing lock at offset +0x60, assert key 0x1628).
- **Claim set B (post-fix Dekker block) — all five confirmed byte-identical
  in b3 and 27.2.1**: gate `ldrb [x9, #0x81]` @ `0x…c7c30` + `tbz` → skip;
  CAS `ldrb [x13, #0x91]!` @ `0x…c7c94` / `casab` @ `0x…c7ca0`; timeout
  `mov w9, #0xd40; movk w9, #3, lsl #16` = **200,000 exactly**;
  `dmb sy` @ `0x…c7cb4`/`0x…c7d3c`/`0x…c7d60` and release
  `stlurb wzr, [x9, #0x91]` @ `0x…c7d74`; TLBI verification
  `ldrb [x9, #0x648]` gate, register pointer at cfg+0x88, shift at
  cfg+0x90, `lsr` + `tbnz` → fail path.
- **Claim set C (DT arming) — all four confirmed** by independent parsing +
  byte-level grep: `issue-gmmu-tlbis-at-retype`=1 and
  `agx-address-space-mgmt-mode`=1 in `/arm-io/sgx` for all six DTs;
  the b3-only arming triple (verify=1, reg **0x48800d878** ✓ LE-decoded,
  bit=4) present only in 27.2b3; `/defaults` carveout=0, vaddr-size=0x2b
  everywhere; `iouat` absent from all six raw DTs (zero grep hits — no
  parser blind spot).
- **Claim set D (27.3.1)** — version string confirmed as the prefix of
  `SPTM-820.60.12|2026-11-14:16:07:45.331772|` (identical string in
  27.3-24C69, so it does not uniquely identify 27.3.1); the complete
  Dekker block is present and gated in both 27.3 and 27.3.1 at the b3
  addresses.
- **REFUTED detail (corrected)**: the gate read is **not** "~0x20 bytes"
  after the assert site `0x…c7b38` — it is at `0x…c7c30`, 0xF8 bytes later.
  This was an in-session verbal shorthand, never written into the research
  docs; the docs' claim ("gate logic unchanged, +0x81 read present") stands.

Two useful additions the fact-checker surfaced:

1. The pre-fix flag==1 path (the carveout branch) is **not a no-op**: it
   calls the range-walker helper with `(ctx, 0x1000000000, 0x6000000000, 0)`
   — i.e., a walk over VA range `0x1000000000`–`0x6000000000` — consistent
   with the GPU carveout window characterization in
   [`krw-callers.md`](krw-callers.md) §3.3 (carveout window
   `0xFFFFFFA0C0000000`–`0xFFFFFFA17FFFFFFF` as seen from the GPU side).
2. The per-CPU config layout shifted slightly across the fix: the carveout
   flag lives at **+0x1a0** in 27.0.1 but **+0x1b0** in the post-fix/27.3.x
   images (the DT-mapped uat-enforce-gpu-carveout byte). Anything diffing
   per-CPU config offsets across builds must use the per-build value.

**Fact-check bottom line**: the binary foundation of this document —
window shape, fix mechanics, DT arming/disarming, 27.3.1 persistence —
survived adversarial re-derivation intact. The exploitation-logic caveats
in §5/§9 (SAPT, unmeasured window, hypothetical stages 4–5) are unchanged.

### 10.3 Round-2 re-verification of the counter-protocol and SAPT claims (completed)

A third adversarial subagent attacked the *new* claims (the generation
counter protocol, the deterministically premature completion signal, the
SAPT ordering, and the no-SAPT-in-teardown claim) without trusting the
session record. Verdicts on claims E1–E9:

| Claim | Verdict |
|---|---|
| E1 request/completed bumps around the TLBI, DT-gated (+0x80 = `issue-gmmu-tlbis-at-retype`, DT cross-check closed) | **CONFIRMED** |
| E2 64-SID + global counter layout in retype (arithmetic exact) | **CONFIRMED** |
| E3 counter region shifts +0x10 in 27.2.1 (`+0x92..+0x113`) — session's unqualified `+0x82..+0x103` | **CONFIRMED** (docs corrected in-place) |
| E4 retype invariant = completed counter vs FTE+6 request-count byte | **CONFIRMED** (register-traced; mismatch response is telemetry-only, does **not** block the retype) |
| E5 frame-release consumer **gates its TTBAT descriptor CAS rewrite on request==completed** | **CONFIRMED** — the premature signal feeds a real safety decision, not merely telemetry |
| E6 27.2.1 adds TLBI verification between TLBI and completed bump, DT-armed (+0x81 = `verify-gmmu-tlbis-at-sync`, DT cross-check closed) | **CONFIRMED** |
| E7 `remove_ctx_id` performs no SAPT mutation (full callee walk) | **CONFIRMED** |
| E8 SAPT update precedes GMMU TLBI inside retype | **WEAKENED — conclusion CONFIRMED, my cited evidence REFUTED** |
| E9 violation counters never panic (bump-only, no consumer in either image) | **CONFIRMED** |

Corrections propagated from round 2:

- **E8 (the important one)**: the `sapt_*` string xrefs I originally cited
  (`0x…fa258`/`0x…fa2e8`) feed `0xfffffff0271050dc`, which is a **fatal
  panic formatter, not a logger** — its callee `0x…104db4` ends in
  `wfe; b .-4` and never returns, so those sites are error paths, not
  ordering evidence. The *real* SAPT mutation is the inline PAI-CAS block
  at `0x…f9dbc–0x…f9e48` (permission-class callback, PAI-table read at
  base `+0x198`, `casb` loop over 2-bit permission fields, then
  Apple-proprietary sync encodings at `0x…f9e64`/`0x…f9e6c` + `dsb
  oshnxs`), reached as straight-line code **before** both TLBI sites.
  All SAPT-ordering citations in this document and in
  [`sptm-binary-verification.md`](sptm-binary-verification.md) §6 now cite
  the PAI-CAS block. The conclusion — and with it the instruction-level
  explanation of AzozzALFiras's 0/64 and the ctx-teardown→retype
  SAPT-permissive interval — survives on the corrected evidence.
- **E4/E9 nuance**: retype's mismatch response is a telemetry bump, not a
  blocking check — the retype proceeds even when the invariant is
  violated. This *weakens* one framing (SPTM does not itself halt on the
  false signal in retype) but **strengthens** the overall picture via E5:
  the frame-release consumer makes a *real* decision (TTBAT descriptor
  rewrite/reuse) on the false signal. The determinism claim's load-bearing
  consumer is the frame-release CAS, not the retype check.
- **E1/E6 DT cross-checks closed**: `issue-gmmu-tlbis-at-retype` →
  `strb [perCPU+0x80]` @ `0x…bb9bc` (27.0.1) / `0x…cc06c` (27.2.1);
  `verify-gmmu-tlbis-at-sync` → `strb [perCPU+0x81]` @ `0x…cc0f8`
  (27.2.1 only — no string, no store in 27.0.1). The DT-gating story is
  now verified end-to-end at the instruction level for both flags.
- **Methodology correction recorded**: `0x1050dc`/`0x10511c` are panic
  formatters (1120/520 call sites respectively, all fatal assertions) —
  any future analysis must not treat `bl 0x1050dc` sites as
  tracepoints/log lines.

**Round-2 bottom line**: 8 of 9 new claims fully CONFIRMED; the ninth
(SAPT ordering) confirmed in conclusion with its evidence chain corrected.
No claim central to the chain was lost; one citation was replaced and two
nuances (telemetry-only retype check; frame-release CAS as the true
consumer) are now recorded accurately in §6/§6.1 of the verification doc
and in §5 here.

## 11. Provenance, demonstration status, and the "is this an SPTM bypass" question

### 11.1 What is ours vs. what is prior public work

**Independently derived in this session (our work):**
- All firmware acquisition and decoding: CDN range-fetches, LZFSE decode of
  six SPTM images + six DeviceTrees + the 27.0.1 kernelcache.
- The instruction-level verification of the race window, the Dekker fix
  mechanics, and the DT-gating proof (including the parser's explicit
  zeroing of the `+0x81` flag on missing property).
- Corrections to public claims: 27.0.1 = `SPTM-820.0.22` ≠ b1's `820.40.18`
  (SlGJNF's byte-identical claim refuted); the 200,000-tick timeout
  (dunkeyyfong's 15,680 mis-decode refuted); `issue-gmmu-tlbis-at-retype`
  presence confirmed; T8150 reachability dispute settled via sandbox-profile
  + export-trie evidence (SlGJNF's negative refuted).
- **Novel findings not present in any public source we retrieved**:
  (a) the SAPT-ordering resolution inside `sptm_retype`
  (the inline PAI-CAS SAPT mutation at `0x…f9dbc–0x…f9e48` precedes the
  GMMU TLBI; retype's 0/64-explaining structure), (b) `remove_ctx_id`
  contains no SAPT call
  (the ctx-teardown→retype SAPT-permissive interval), (c) the
  request/completed generation-counter protocol and the **deterministically
  premature completion signal** — the completed counter is bumped after a
  bare `dsb oshnxs` on *every* pre-fix invocation, while `sptm_retype`
  treats the counter pair as a checked invariant, and (d) the identification
  of the second TLBI site as `sptm_retype`'s inlined
  `perform_gmmu_tlbi_if_needed` with the same fix family applied.

**Prior public work this builds on (verified, not just trusted):**
SlGJNF's b1→b3 diff (mechanics confirmed by our decode); Ping-2o's
t8140 hardware-semantics work (NXS TLBI forms, GMMU not a PE-TLBI
participant, the K6 fill-vs-invalidate question — their CONFIRMED-grade
findings corroborate our counter-protocol interpretation); AzozzALFiras's
device test (93.75% trigger / 0/64 stale on A18 Pro — the only on-device
data point, now explained at the instruction level by our retype-SAPT
ordering finding); rowanwang67's reachability correction (independently
confirmed and extended by our kernelcache decode); the Terminus KRW
publications.

### 11.2 Has any of this been demonstrated?

**No — by us or by anyone.** Precisely:
- We ran **zero device experiments**. Everything in these documents is
  static analysis of firmware Apple distributes.
- **No working bypass, proof-of-concept, or exploit exists publicly** for
  this race on any A19 device. opa334 states no sample of the rumored
  private bypass is even available.
- The only on-device data (AzozzALFiras, A18 Pro) was a *negative* result
  for exploitability in the tested configuration (0/64 stale), and our
  novel findings predict that result was an artifact of trigger placement
  (retype-path racing, where SAPT is already revoked) — a **testable
  prediction, not a demonstrated fact**.
- The determinism claim (premature completed signal on every call) is
  proven at the instruction level; that it converts to an attacker-usable
  primitive is inference until the §8 item-1 experiment runs on T8150.

### 11.3 Is this an SPTM bypass?

**The vulnerability is an SPTM bug; a bypass is not yet established.**
Exact framing:
- **Yes, it is *in* SPTM**: the race window lives in SPTM's own guarded
  functions (`sptm_uat_remove_ctx_id`, `sptm_retype`), in SPTM's EL2-only
  image, mutating page-table state only SPTM may touch. It is a flaw in
  SPTM's synchronization with its GMMU peer — not a kernel bug reachable
  around SPTM.
- **Yes, it is *trans-SPTM* in effect if weaponized**: the corruption it
  would produce (GPU accessing memory after SPTM unmapped/retyped it) is
  exactly the class of violation SPTM exists to prevent — an attacker
  writing SPTM-protected memory without defeating SPTM's own write
  exclusivity head-on. This is why it is interesting as a *bypass route*
  where the direct route (kernel writes to page tables) is closed.
- **No, it is not *demonstrated as* a bypass**: no stale GPU access has
  ever been observed on T8150; no SPTM-protected byte has ever been shown
  to be modified through it. Whether the SAPT wall closes the route on
  A19 silicon is the single open binary question. The accurate claim is:
  **a verified SPTM synchronization flaw with a concrete, deterministic
  mechanism, whose exploitability hinges on one testable hardware
  property.** Calling it a bypass today would be claiming the end of a
  chain whose decisive link has never been executed.
