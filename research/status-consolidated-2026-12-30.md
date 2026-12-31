# Campaign status — consolidated catch-up note

**2026-12-30, night · one-read status after the cursed-race reprioritization**
Companion to the register in
[`sptm-master-findings-and-exploitation.md`](sptm-master-findings-and-exploitation.md)
(F-rows) and
[`sptm-bypass-meeting-notes-2026-12-30.md`](sptm-bypass-meeting-notes-2026-12-30.md)
(§11–§12 queue history).

---

## Where the campaign stands

The working bypass is the **cursed UAT/GMMU TLBI race** Apple patched in
27.2b3 — reprioritized above silentIO/SmartIO (§12). Both cursed-race
queue items are now closed statically:

- **F45 — SAPT re-audit**
  ([`sapt-reaudit-2026-12-30.md`](sapt-reaudit-2026-12-30.md)).
  SAPT is PA-only keyed (2-bit perms, 16KB granularity, no ctx/SID
  dimension); the ep paths (`set_ctx_id`/`remove_ctx_id`) call **zero**
  `sapt_*` functions in 27.0.1 **and** 27.2.1 — the SAPT wall cannot
  interpose on the ctx-pool cycle (F7/F29c binary-confirmed, survives
  the fix); the revoke endpoint's violation guards are telemetry-soft;
  no per-mapping SAPT refcount exists (the FTE pair is the only guard).

- **F46 — the reconstruction**
  ([`sptm-cursed-race-reconstruction-2026-12-30.md`](sptm-cursed-race-reconstruction-2026-12-30.md)).
  The bug end to end: ep11's descriptor-clear → TLBI-by-ASID →
  unconditional completed-counter bump (premature on every invocation);
  the frame-release consumer that trusts it for slot reuse; the b3 Dekker
  fix (ordering/exclusion/verification only — zero SAPT mutation added);
  the DT disarm on d23ap through 27.3.1 (**the race stays live on our
  exact device on current builds**); the second site in `sptm_retype`
  (SAPT-before-TLBI — explains AzozzALFiras's 0/64); and the new
  no-shared-lock receipt: ctx teardown and retype hold unrelated locks
  (per-CPU state-guard + ttbat_lock vs per-FTE CAS), so the
  SAPT-permissive interval is unserialized by construction
  (binary-verification §8's last static question, closed).

- **F47 — SlGJNF prior-art cross-check**
  ([`slgjnf-crosscheck-2026-12-30.md`](slgjnf-crosscheck-2026-12-30.md)).
  Their mechanism characterization matches our decode everywhere
  checkable (and we settle two of their open questions: verification is
  DT-disarmed in production on this device; the Dekker peer is the GMMU,
  decode-level). Two corrections to their §4 table, both in our favor:
  their "unchanged read-only accessor" (`0x…b8100`→`0x…c82a4`,
  `0x37c→0x37c`) is actually **ep10 `sptm_uat_set_ctx_id`** — a
  translation *mutator* Apple left unguarded — a `func_start(xrefs[0])`
  walk-back misfire (the accessor string is referenced inside ep10's
  install path). And they dropped two of the five guarded functions:
  `sptm_uat_unmap_table` (`0x…cad88`) and the retype family
  (`0x…10a90c`; their `0x…10a354` is mid-function). Correctly read,
  their own table corroborates F36: **Apple guarded five mutators and
  left ep10 — the sixth — alone.** Attribution receipted: the public
  find is SL4TER (@S14T3R), 0xjohnny confirmed+integrated; technique
  identity remains our §12 inference.

- **F48/F49 — silentIO Q2 corrected twice, final state: the real seam
  is the AP-posted request ring, not the firmware**
  ([`silentio-q2-correction-2026-12-30.md`](silentio-q2-correction-2026-12-30.md)).
  F48: the F43 "addr64" field `+0x28` is **CompTime** (the firmware's own
  dump fn `0x20f8` labels it; the `0x1be8` "callback" is the
  `_RTK_DEV_TIMEBASE` clock getter, 20+ idiom sites) — the
  `mov x0,<addr>; ret` gadget is refuted. F49: the reopened Data-PA
  producer question is decoded — fn `0x2bd8`/`0x3cd0`: **`desc->DataPA =
  req->addr + consumed`, zero DART, zero validation**, then
  `_RTK_mmu_map` maps that raw AP-supplied value into the ASC page
  tables; consumer confirmed inbound (AP buffer → ASC channel FIFO).
  **Corrupting the request's address field from a KRW position =
  arbitrary-PA read, no firmware patches needed.** (Q2c close, same
  session) the TX/write side is settled negative for this shim: the
  opcode handlers are a control state machine, the request pump
  (`0x3b90`) is header lifecycle only — **ingress-only in this image;
  no ASC→AP data movement exists in the SmartIO request path.** The
  write side reverts to a different coprocessor's DMA shim or the F42
  patchbay endgame (patch the ingress copy loop in-image).
  F42 patchbay delivery stays relevant only for firmware-behavior
  modification; Q4's inventory gains the request-ring-reachability item.

## What is receipted vs. open

**Receipted (static, our decode):** everything in F45/F46 above, plus
the F34/F36 ctx-pool pre-flight (no MMIO flush in RTK teardown, fresh
ctxid reuse with lowest-first claim scan, ep10 torn pair through
27.3.1, the confused-deputy ep10 seam).

**Open — the chain's remaining unknowns, ranked:**

1. **One on-device unknown remains** (the other just closed — F50,
   [`p438-run-log.md`](p438-run-log.md)): p438 round 1 receipted a
   **clean H1 negative at the task-death geometry** — the GPU firmware
   aborts the abandoned queue at task death; no GMMU-originated access
   survives the ep11-at-death TLBI on T8150. The GMMU-survival question
   therefore **reopens at the retype-site geometry** (F46 §6: raced TLBI
   inside `sptm_retype` with a live ctx, the queue alive by
   construction) — that's a new spec (p439 candidate). The realloc
   interval is receipted as "> 140 s scan window or zeroing boundary"
   at the task-death shape (zero residue hits at any dispatch value).
   Round-0 note: the first attempt died by a harness wiring gap
   (userspace-only plan did not suppress the chain on plain launch;
   chain raced the arming and panicked — fixed with the receipted
   `chain-skip` marker, driver-side, no app rebuild).
2. **Reachability/trigger placement**: which in-kernel path drives the
   vulnerable ep11/retype interleaving with attacker-controlled timing
   (AGX user-client excluded per SlGJNF's negative result).
3. **F37 resume-seam family**: collapsed onto the single K1/loader-baked
   slot writability question (F41); one on-device read would bound it.
4. **SmartIO (INTEGRATION, fallback)**: Q1/Q2/Q3 closed (F42/F43/F44);
   remaining are device-gated (staging lifetime, reset behavior) —
   lower rank behind the cursed race.

**Gated/parked:** presscarve v2 (positive control + retain-and-reclaim
geometry required); W1c handoff probe; victim-range RE; DART dispatch
disassembly (F10's t8110dart table 3).

## Commit trail (this session)

- `4f833ad` — F45 SAPT re-audit (27.0.1)
- `97160e5` — F45 addendum: 27.2.1 cross-check (ep paths still
  zero-SAPT; Dekker arms inside ep11)
- `5e018e7` — meeting notes §12 (reprioritization + queue state)
- `d85c2ae` — F46 reconstruction + no-shared-lock receipt
- `ac9a403` — consolidated catch-up note (this doc)
- F47 + p438 spec — SlGJNF cross-check, F11 in-place correction, §11
  attribution annotation, p438 device spec (this commit)
- Terminus `5a96046` — p438 v2 harness (stalearm/stalescan
  adjudication, BUILD SUCCEEDED)
- F48/F49 — silentIO Q2 double correction: CompTime refutation, then
  the Data-PA producer decode (`req->addr + consumed`, zero
  validation) — the seam moves to the AP request ring; arbitrary-PA
  read receipted statically, TX side open
- F50 + p438 round 0/1 — task-death-drain closed on-device (H1 clean
  negative, five gates live; queue aborted at death); round-0
  instrument death adjudicated (chain raced the arming → panic;
  chain-skip fix); GMMU survival reopens at the retype-site geometry
  (p439 candidate)
- F51 — SmartIO Q4 static inventory closed: no instance global (the
  locator is necessarily a runtime KRW walk), ISP = AppleASCWrapV6,
  cross-kext binds all PAC'd (static symbol resolution impossible);
  device queue = 4 items, single session, behind p439; chain-skip
  marker removal required first

## p439 CLOSED (2026-12-31 ~03:35 HKT) — both cursed-race geometries negative

- **Gate 1 PASS**: the PT_LANDED band (<~100MB free) is reachable AND
  sustainable on T8150 — bandprobe receipts: baseline 1276–1390MB at rest;
  1536MB churn + 1024MB bait → minFreeMB=69 sustained 60+s (in-app alone).
- **H1-R NEGATIVE at the retype-site geometry** (r4, the adjudicating run):
  ptlure with incompressible churn (arc4random) + external apps held
  freeMB 84–127 for ~3 minutes with a live-GPU-mapped 256MB victim under
  214,528 in-flight marker dispatches — zero foreign words in CPU
  readback. Valid in-band, witness-armed, run to completion.
- With F50 (task-death negative), **both cursed-race on-device geometries
  are adjudicated negative on T8150/27.0.1 in our harness shapes** (F52).
- **Pressure methodology corrected permanently** (F52 instrument receipts):
  1. Compressible churn (memset fill) is defeated by the kernel compressor
     in seconds — all pressure runs now use arc4random_buf (churnraw=1).
  2. memlvl diverges from true pressure (free=69MB reads memlvl 37) —
     freeMB via host_statistics64 is the pressure channel.
  3. Band entry is reservoir-dependent: external apps must eat the
     post-jetsam rebalance before in-app churn can hold the band.
  4. presscarve PHASE0 channel (c) blindness root-caused: the IOUAT walk
     runs before MTLCreateSystemDefaultDevice → ctx_id=0xffff always
     (sharpens F28 with a mechanism).
- **Consequence**: the cursed race at the harness-observable retype-site
  level is closed; the remaining cursed-race unknowns are at the SPTM-
  protocol seam (ep10 SET_CTX_ID torn pair, F36/F47 — on-device interval
  still open). Next device work: SmartIO Q4 items (chain-skip REMOVED —
  done this session via bandprobe unstage receipt).

## Discipline reminders

- Cursed-race work is tagged **RECONSTRUCTION-FROM-PUBLIC-PATCH**;
  silentIO work is tagged **INTEGRATION** (public technique).
- No exploit code in `slop27`; receipt-driven only.
- Newer corrections supersede older entries; status tags preserved.

## SmartIO Q4 device session CLOSED (2026-12-31 ~09:00 HKT) — F53

The Q4 live-chain session completed its adjudication after the ANE-jam
recovery work:

- **Item 4 (ISP auth-GOT): CLOSED, double-receipted.** Census runs 20/25
  (both same-boot-verified via slide cross-check) read the full 0xc8 GOT
  window: 25 PAC-signed kernel-text slots into ISP kext text. The GOT is
  live-resolved at runtime; the staging-geometry §6 field-offset question
  is settled.
- **Items 1–3 (staging lifetime, ring reachability, staged VA): KILLED by
  transport, not target.** The locator walk lands every boot (7/7,
  `stale_reads=0`), but the first op that must deref the AppleSmartIO
  kobject itself dies — carrier relay AND bulk flavor-3 window, 8 census
  attempts, 4 harness designs. Run 34 is the clean kill: fresh session,
  same-boot verified, bulk session ended `rc=0`, first carrier read of
  `kobject+0x0` hung forever with no watchdog receipt, process alive.
- **Consequence:** Q4 items 1–3 are not receiptable through current KRW
  transports on this hardware/build. F42 (patchbay endgame) and F49
  (delivery check) stay blocked pending a surviving transport, a non-KRW
  observability route, or full-offline static resolution. The
  session-split pattern (`silocate` walk + `silocensus` census, ctx file
  with boot-anchor slide cross-check) is receipted for future two-phase
  device work.
- Full run table and adjudication: `research/silentio-q4-inventory-2026-12-31.md`
  §4; F53 in the master findings register.

**Campaign state after Q4:** both cursed-race geometries negative (F50/F52),
SmartIO write-side unreachable through the request-ring seam (Q2c), Q4
runtime items 1–3 transport-killed (F53), Q4 item 4 closed. Remaining open
threads: the ep10 SET_CTX_ID SPTM-protocol seam interval (F36/F47 — the
untested harness-free geometry), F14's stale-access conversion hypothesis,
and the lower-rank static follow-ups (write-side hunt on other DMA shims,
FTE indexing, DART table-3 census, mailbox doorbell decode).

## p440 spec written (2026-12-31, post-Q4) — the ep10 torn-pair interval

Spec committed:
[`p440-ep10-torn-pair-interval-spec.md`](p440-ep10-torn-pair-interval-spec.md).

- **Geometry:** the SPTM-protocol seam itself, harness-free — the last
  untested cursed-race surface. Resident-claim relay (V with a live ctx +
  C ctx-less, both pre-launched; Mac drives the kill→claim), no
  dead-ctx writer by construction so F50 does not transfer as a kill.
- **H1:** compressed ep11→ep10 interval (<500 ms, the meeting §6 #1
  demand p431's 9-second fresh-launch shape never receipted).
  **H2:** on-hardware confirm of find-first-free slot re-claim (§10.8
  static). **H3 (armed, deferred):** GPU-visible anomaly channels — the
  only way the ns-scale torn pair is observable at all is through its
  consumption; direct catch is receipt-hard and out of round-1 scope.
- **Five gates PASS on the whiteboard** (the p438/p439 pattern), with
  two stated restrictions: gate-5 H3 system-side (not ours to
  liveness-receipt) and gate-2 no-residue-channel-in-round-1.
- **Explicit kills K1–K5**, including K3: a census transport wedge
  (F53-class) is instrument death, no verdict, and doubles as a
  wedge-root-cause data point.
- **Queue:** p440 build/run is the next device work, **behind** the
  SmartIO wedge root-cause static work (it decides whether the census
  sessions survive) and the trigger-placement RE (ep11/retype caller
  census), both of which feed the p440 round-2 amendment if round 1
  passes.

## SmartIO wedge root-cause CLOSED statically (2026-12-31) — F54

Write-up: [`smartio-wedge-root-cause-2026-12-31.md`](smartio-wedge-root-cause-2026-12-31.md).
F53's mechanism inference is superseded; the transport *fact* stands.

- **Signature bifurcation:** the 12 census wedges are two mechanisms,
  not one. Signature A (carrier: `kread64 begin` then silence, wedge
  inside ANE `loadModelData`) vs signature B (bulk: `copyout-begin`
  with no end and no watchdog receipt, wedge inside the kernel
  flavor-3 fill).
- **Signature A re-attributed to load-burst sensitivity, not the
  kobject** — run 7's own receipt refutes address-class: 18 clean
  reads of the same kobject page, then the 19th wedged; wedge offset
  run-dependent (+0x90/+0x30/+0x0); same class receipted on
  non-SmartIO reads (fd-chain runs 8/9, F38, F40). The confound: every
  census was the session's first *unspaced* carrier burst; the walk
  (~6s spacing) never wedges. No control was ever run.
- **Signature B stays address-class (zone-class) live:** GOT statics
  fill fine in the same sessions that hang on the kobject; candidate
  = IOKit-instance kmem zone via engine-side fetch stall. Harness
  defect receipted: wedge logs need flushed emits — last-line
  evidence is a lower bound, not a wedge-site receipt.
- **Controls C1/C2/C3 specified** (one session decides both): C1
  same-shape burst census on portObj; C2 bulk window on a different
  tagged zone; C3 walk-spaced kobject census — C3 landing **reopens
  Q4 items 1–3** and conditionally unblocks F42/F49.
- **jinsb public cross-ref** (`github.com/34306/jinsb`, GPL-3.0,
  vendors the same ANE-carrier family): their load contract names
  reject/late-store flakiness as expected states — second-implementation
  receipt for the state-class attribution; our krw.m line-diff shows
  we already have every settle/verify/retry they have (no missing-fix
  explanation); the "+0x90 boundary" claim rejected as relay-vs-target
  offset numerology.

## Trigger-placement census CLOSED statically (2026-12-31) — F55

Write-up:
[`trigger-placement-ctxid-census-2026-12-31.md`](trigger-placement-ctxid-census-2026-12-31.md).

- **The ctx-pool driver chain decoded end-to-end on T8150:** userland
  Metal → `AGXSecureGart::registerContextID` (entry
  `0xfffffe000857e94c`) → mode-flag route (`0xfffffe000b902e0`,
  init-time `(accel+0x19b58)&1`, boot-fixed) → auth-GOT stubs → XNU
  IOUAT CTXID pair → `pmap_iommu_ioctl` 0xBEE0/0xBEE1 → SPTM ep10/ep11.
  Kernel-side BL census: ZERO direct callers of the pair (wrapper
  vtable dispatch only) — the Q4 §1.3 bind receipt, now confirmed from
  the kernel side.
- **Verdict:** the interleaving is driven exclusively by
  registerContextID register/unregister. Ctx-create (~40 ms, p429) and
  ctx-free (external SIGKILL, p438) are the attacker-timed triggers —
  **the p440 resident-claim relay is mechanism-correct against the
  decoded chain.** The retype-site interleaving has no app-drivable
  trigger beyond the F52-closed pressure geometry.
- **New witnesses for p440's census sessions:** (1) GOT route-read
  slots `0xfffffe0007f39b0/b8` (statics, same-boot mode=1
  confirmation); (2) **the IOUAT debug-mask byte
  `0xfffffe000b8b2a88` — both CTXID prologues gate their debug log on
  its bit1; a KRW OR-write lights a kernel log line on every
  SET/REMOVE ioctl** (rowanwang67's A15-class receipt, now
  T8150-addressed) — the cheapest call-time witness; (3) the
  H-region flush slots (`0xfffffe7511120000` base, p428) remain the
  only in-window premature-completed oracle.

**Device queue now:** (1) C1/C2/C3 wedge controls (one session, decides
Q4 items 1–3 reopenability and the census-session protocol for
everything else); (2) p440 round 1 (H1+H2) with the spaced-read census
protocol + the F55 witnesses; (3) Q4 items 1–3 revisited iff C3 lands.
Static queue: T8150 IOUAT debug-mask confirmation is already done
(F55 §5); remaining lower-rank statics (other DMA shims, FTE indexing,
DART table-3, mailbox doorbell) unchanged.

---

## 2026-12-31 — ANE cap fix, pre-cache merge, live chain status

### The ANE budget problem (T8150)

The ANE firmware enforces a **per-process program-instance limit** of ~100.
The Terminus JB chain burns ~60 just to bootstrap KRW. Stage C (RemoteCall
root operations) needs another 25–40 reads, each burning 1–3 ANE programs.
Without intervention, stage C overflows the budget, the ANE daemon returns
code 54 ("transient resource error"), and the chain stalls until a tag-check
panic tears the process down (~26s later).

On T8150 (iPhone18,4 / A19 Pro):

- **Socket carrier reads** are **disabled** — `gSocketT8150` gates them off
  because the mbuf MTE probe panics on tag mismatches.
- **Bulk read sessions** are **skipped** — DMA copyout panics on MTE tags.
- **All reads** route through `cleanReadAtAddress` → ANE model load → DMA
  read → program instance burned (1–3 per read).

### Subagent findings (four parallel agents)

| # | Track | Key finding | File |
|---|-------|------------|------|
| 1 | **Stage C read budget** | 14 reads in stage C setup (thread port, TRO, guard writes, helpers, ctid, mutex). Uncached reads from stage B push this to ~21–24. | `Terminus/research/stage-c-read-budget.md` |
| 2 | **Socket carrier read feasibility** | Path exists at `krw_kreadbuf:360` and `krw.m:8009` but is T8150-gated. Non-rootops duo path (`RCIOWorkerReadSessionBegin`) rejects when carrier is active — a one-line fix converts the rejection. | `Terminus/research/socket-carrier-read-feasibility.md` |
| 3 | **ANE cap fix wiring** | Designed and implemented: driver object → limits pointer (+0x90) → cap field (+0x7c). Six-stage fix: resolve driver, select primitives, read limits, read cap, write 0x7fffffff, verify. Three read paths: socket → bulk → cleanRead fallback. Two write paths: socket exact → ANE bootstrap. | `Terminus/research/ane-cap-fix-design.md` |
| 4 | **Pre-cache optimization** | 39–51 ANE programs saveable via pre-caching selfProc, targetProc, self/target slides, ucred/sandbox/kernelUID. Critical bug: `gRCDuoRootOpsCache` **unconditionally overwritten** at stage-start (`duo_milestone.m:11699`), destroying all `krw_duo_precache_rootops` entries. | `Terminus/research/precache-optimization-pass.md` |

### Implemented fixes (committed to Terminus `main`)

**Commit `2e16d8c` — ANE cap fix + pre-cache merge:**

- **`sources/krw/ane_cap_fix.h` / `ane_cap_fix.m`** (new): `krw_fix_ane_cap()`
  — resolves the ANE kernel driver's per-process limits struct and raises the
  cap field from default 0x80 to 0x7fffffff. Per-profile driver-object table
  with `iphone18,4-24a446` → `0xfffffe000b8b4380`. T8150 fallback: when
  neither socket carrier nor bulk session is active, reads use `cleanRead`
  (~3–9 ANE) and writes use `bootstrapWrite64` (~1–2 ANE). Total investment
  ~4–11 ANE programs to unlock unlimited budget.

- **`sources/krw/krw.m`**: wired `krw_fix_ane_cap()` into `initializeWithError`
  after the socket-carrier/MTE block and before the JB chain. **Non-fatal**
  on T8150 — proceeds with default cap on failure.

- **`sources/remotecall/duo_milestone.m`**: fixed `gRCDuoRootOpsCache` merge.
  Previously, `krw_duo_remotecall_rootops_stage` unconditionally overwrote
  the cache dict, destroying all pre-cached values. Now snaps the existing
  dict **before** overwriting and merges entries not present in the incoming
  `cachedValues`.

- **`Terminus.xcodeproj/project.pbxproj`**: added `ane_cap_fix.h/m` to
  the krw source group and build phases.

**Commit `890cba7` — Device-side improvements:** transport retries,
probe plan expansions, duo worker I/O protocol, sptm_panic integration,
`--no-kaslr-cache` flag gate.

**Commit `4c5abd1` — New source files:** `sptm_panic.h/m` (SPTM FTE
panic trigger), `sandbox_token.h/m` (MTE fix IOKit sandbox escape).

### Live thread status ([Evening. I am back, whats new](t3-thread://v2/e02a2b87-bdf0-4249-be04-44f3dd4157e0/8412632d-7e50-47a5-97c3-b4b4ace7f94f))

The live chain on T8150 is hitting **stale KASLR cache** issues — the
pidhash read returns zero because the cache is from an earlier boot
(r38's derivation). The agent is forcing a fresh derivation. Stage C
reached 21 kreads in the best run before dying (likely app kill/jetsam
rather than clean kernel panic).

**Next steps on-device:**
1. Pull the ANE cap fix + pre-cache merge from this workspace
2. Rebuild Terminus with the new sources
3. Run with fresh KASLR derivation + ANE cap raised + pre-cached values
4. Expected: stage C survives past the ANE budget cliff, completing the
   borrowed-root / RemoteCall chain

### Remaining slop27 statics

- Lower-rank statics (other DMA shims, FTE-indexing RE, DART table-3)
  remain queued behind p440/C3 controls.
- p440 round 1 still queued behind witness validation.
- SmartIO Q4 items 1–3 remain blocked on C3 control reopening.
- G18P RTK firmware has zero SPTM-entry capability (F56) — p440 is
  CPU-only on this SoC.

---

## 2026-12-31 22:30 — ANE cap offset confirmed, cache persistence fixed

### ANE cap field at `driver+0xa8` (F57)

Kernelcache static analysis + live-device scan (r50, T8150) confirmed:

| Offset | Value | Meaning |
|--------|-------|---------|
| `driver+0x90` | `NULL` | Previously assumed limits pointer — not valid |
| `driver+0xa8` | `0x80` (128) | **Per-process program-instance cap** — confirmed |

The old chain (`+0x90 → limits_ptr → +0x7c`) was incorrect for T8150.
The cap is a `uint32_t` embedded directly in the driver object at byte
offset `0xa8`, qword-aligned, occupying the low 32 bits. Write target:
`(driver + 0xa8)` with `0x7fffffff` masked into the low 32 bits of the
containing qword. Receipt: [`ane-driver-struct-layout.md`](Terminus/research/ane-driver-struct-layout.md)
(committed as `feb8a1b`).

### Cache persistence fix (F58)

`gRCDuoRootOpsCache = nil` at `duo_milestone.m:11728` destroyed ALL
cached values between stages. Each subsequent stage re-derived the
full set at ~27-29 ANE reads cost. Removing this nil allows stage A's
resolved values (selfProc, targetProc, targetSnapshot, guardSnapshot)
to survive through stages B/C/D. Combined with the merge fix (`2e16d8c`)
and persistent identity cache (`a2f4528`), stage C's effective read
count drops from ~41-43 to ~14. Committed as `1fdf0aa`.

### IOKit runtime discovery

Fallback for builds where the hardcoded driver static is unknown:
walks IORegistry → IPC port chain → IOService kobject scan →
limits struct probe. Zero hardcoded statics beyond the pidhash
descriptor. Committed as `ane_cap_fix_iokit.h/m` in `a2f4528`.

### Live thread arc (r38→r61)

| Run | Key metric | What changed |
|-----|-----------|-------------|
| r38 | 21 kreads | Baseline, intra-read 8s drain |
| r46 | 23 kreads | Intra-read 5s + post-read 2s |
| r54 | **81 kreads** | 3s intra + 8s every 4th — drain optimization breakthrough |
| r55 | 51 kreads | Lighter cap probe, uid=0 on target |
| r58 | 55 kreads | Cap-fix suppressed, selfPid pre-cache |
| r60 | died mid-snapshot | T8150 zero-phase skip, drain survived 8s |
| r61 | deploying | Runloop-pumping drain (watchdog-safe) |

**Key insight**: ANE firmware reclaims programs on a **timer** — drain
needs ANE operations to trigger processing cycles AND idle time for
the timer to complete reclaim. `quiesceTransportWithTimeout` returns
instantly when idle; hard sleep with runloop pumping is the correct
approach.

### Queue

The live thread is converging on a working chain. The critical pieces:
1. Correct cap offset (`+0xa8`, committed) — unlocks unlimited budget
2. Cache persistence (committed) — eliminates re-derive cost
3. Persistent identity cache (committed) — belt-and-suspenders
4. IOKit fallback (committed) — future-proof for other builds
5. Watchdog-safe drain (committed) — 3×2s runloop pump

p440 and lower-rank statics remain queued behind device convergence.
