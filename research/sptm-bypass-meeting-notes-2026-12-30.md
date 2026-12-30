# SPTM Bypass Working Meeting — Notes
**Date:** 2026-12-30 (evening session) · **Convened by:** operator directive ("launch 10 subagents to find a sptm, and a suitable one, make sure they can communicate")
**Format:** 10 parallel read-only research seats, structured briefs (surface / candidate / evidence / instrument / kill criteria), cross-shared for rebuttal. No device contact — p436 presscarve smoke was live on the main thread throughout.
**Status:** Round 1 complete (10/10 briefs in). Rebuttal round pending. Steering of the main thread dispatched on the presscarve verdict.

---

## 0. TL;DR

1. **Presscarve (p436) is adjudicated structurally blind by four independent seats** (Attendees 3, 8, 9, 10). Every round it runs produces receipts indistinguishable from noise. The main thread was steered to stop buying rounds and run the positive control first.
2. **The strongest surviving candidate family is the ctx-pool path** (ep11→ep10), converged on by three seats (Attendees 2, 4, 9) with a fully-specced instrument built entirely from existing machinery.
3. **A new family entered the table** (Attendee 5, 7): the *argument seam* — corrupt XNU-side data that SPTM endpoints consume, and let the monitor write attacker-chosen values itself. Two of its cheapest experiments are read-mostly and decisive either way.
4. **Register corrections logged** (§5): the "receipted" PT-landing band is corpus-transferred; F29's pivot recommendation wore an unearned [VERIFIED]; F26 carries a latent F28-class self-mask; F24 overstates ADAM's stale-translation receipt.
5. **New doctrine adopted** (§7): a five-gate checklist every proposal must pass *on the whiteboard* before a single device round, plus a register-hygiene rule: no finding row may carry a recommendation.

---

## 1. Attendance and assignments

| Seat | Assignment |
|---|---|
| 1. PPL entry-surface cartographer | XNU→SPTM call gates, validation seams |
| 2. Ordering-window specialist | Teardown-path SAPT/TLBI ordering census |
| 3. Retype-on-reuse specialist | Presscarve premise chain, grooming, witness→primitive step |
| 4. GPU-adjacent remnant evaluator | What survives F25/F28/F29 |
| 5. SPTM binary static analyst | PPL/SPTM artifact inventory, handler decode |
| 6. Public-knowledge intel analyst | External research sweep through 2026 |
| 7. Alternative write-primitive scout | Non-race writers into PPL memory |
| 8. XNU allocator internals analyst | Free-list mechanics, grooming recipe |
| 9. Devil's advocate | Register audit, kill review, standards |
| 10. Instrumentation standards designer | Doctrine, presscarve adjudication, positive control |

---

## 2. Round-1 brief summaries

### Attendee 6 — Public intelligence sweep
- **Every public SPTM bypass ever documented goes through the AGX**: Rocket (17.0–17.3.1, `_arm_arch_resume_uat` restores TTBRs unvalidated from hibernation context on GPU wake; fixed 17.4b4/CVE-2024-23296), Titan (open reimplementation), dmaFail (pre-16.6, AGX L2 debug regs; AGX runs **DART-less** with a µPPL instead), momentarius (A12/A13 hardware bug, unpatchable, **alive on iOS 27.0.x**).
- The 27.x public race community (sptm-lab, ADAM, rowanwang67, Ping-2o, Blu3Jay74) is **bunched exactly where our register is**: stale translation proven, freed-PA reclaim + in-flight write achieved by no one.
- **New lead 1:** the G18P RTK resume-path census has never been run (our F15 work censused teardown, not resume). Rocket's fix is 4 majors old so the hardened shape is likely — but even hardened, the fix creates a new trust relationship (driver-supplied TTBR constant) nobody has audited on A19.
- **New lead 2 [SPECULATION]:** the "incredibly cursed" 27.2b3-patched bypass opa334 warned about (Oct 17, before any public race research) is plausibly the same UAT/Dekker+GMMU-TLBI fix family our disassembly receipts — and F3 receipts that fix as **DT-disarmed on our exact device through 27.3.1**. If true, the "patched" bypass may still be armed on d23ap.
- Apple 27.3 advisory CVE-2026-145396/402 (Secure Exclaves, credited to Calif) = vendor-confirmed post-kernel protection-boundary bypass alive on ≤27.2.x.

### Attendee 4 — GPU-adjacent remnants
- The kill set (F25/F28/F29) killed the *chase geometry*, not the GPU.
- **Candidate S1 — the ep10/ep11 ctx-pool ASID-reuse write:** A dies → ep11 `remove_ctx_id` (TTBAT slot cleared, racy TLBI, **no SAPT mutation ever** — F7) → B's first Metal use → ep10 `SET_CTX_ID` installs a new root in the **same slot** with `dmb osh` only (no TLBI, no Dekker, no SAPT — F11, verified both 27.0.1 and 27.3.1). Any ctx-tagged GMMU state surviving the TLBI is consumable by B's legitimately-resident work at colliding VAs. Slot collision is receipted live (p429/p430).
- Every kill receipt is provably absent on this path: F25 (nothing of B's pins A's frames), F29a (B's buffers are properly bound), F29c (the SAPT wall structurally absent — no SAPT mutation anywhere in the cycle), F23/F24 (different writer: the *new* ctx's writes), F28 (the 799-round corpus never varied ctx identity).
- Counter-evidence acknowledged: p427's canary negative (19,956 VA reuses, 0 hits) — but it was same-ctx under churn, no ctx identity variation, no VA-collision receipt.
- Instrument: the two-ctx pinned-canary experiment (p431 stalearm/stalescan inverted, victim pages pinned via IOSurface CFRetain past death). First two kill criteria are pure static work (Fender MMIO flush trace; kernel ctxid quarantine census).

### Attendee 2 — Ordering windows
- Full path census P1–P10: only the **ep11→ep10 ctx-pool cycle** carries ordering that differs from the dead SAPT-revoked-first retype family. Queue churn never reaches SPTM at all (97,667 cycles, no slot free). Pageout/jetsam collapse into the retype family or ctx-death family.
- **Candidate P2 — the ep10 descriptor-reinstall window:** self-closing on the attacker's own next action, indefinitely retryable, ~zero cost per attempt. The critical delta: **p431's cross-ctx negative ran with a 9-second claim latency** — a compressed (<500ms) ep11→ep10 cycle has never been receipted, so the existing negative may say nothing about the window.
- Instrument: TTBAT-slot-bracketed realloc sweep (ttbatmap snapshots around kill and claim, claimer sweeps for markers + KRW-reads victim's old PT root PA for the new ctx's descriptor writes). Self-falsifying cleanly — zero with both brackets live is a true negative.
- Kill criteria: GMMU re-walk on ordinary miss; firmware queue-abort; slot-claim latency floor >~1s.

### Attendee 7 — Alternative writers (the seam family)
- **The register's three families all race SPTM head-on; the seam family hands SPTM attacker-chosen arguments and lets the monitor write them itself.**
- Ranked: **W1c** (the `H` gfx-handoff region kernel-alias write probe — one reversible qword decides; firmware-writable by construction, kernel-side alias is the only unknown) → **W5a** (decoder-resumed walk of the F20 `0xf5fffe2416201900` anchor — pure read, feeds W1a) → **W1a/W1b** (ep10 root-source census + ep2 MAP_TABLE static pass — **if ep10's root comes from a kernel-writable source, the ctx-pool family stops being a lottery and becomes a controlled primitive**) → W2 (DART table-3 census — F10's strings prove SPTM validates DART retypes, not that the window is racy) → W5b (readable-PPL cartography) → W3 (speculative, expected negative) → W4 (rowhammer, parked).
- Kill criteria per family specified; W1c dies iff the aperture alias is RO — one probe either way.

### Attendee 9 — Devil's advocate (register + presscarve kill review)
**Register audit — four load-bearing unreceipted premises:**
1. The "receipted PT-landing band free <~100MB" is **corpus-transferred** (16e/ADAM, other researchers' geometries), never receipted on T8150. Our device has only receipted two shallows.
2. **F29's pivot recommendation** ("the live open path is the CPU-side realloc race") is an inference wearing a [VERIFIED] aura — the premise presscarve was built on. sptm-lab's PT_LANDED had an **in-flight GPU writer**; presscarve kept the witness and dropped the writer, and nobody re-derived the chain from the modification point.
3. **F26's ptlure negative carries a latent F28-class self-mask** (scan skips its own markers at probe_plan.m:1384–1386 — the same defect F28(a) flagged in ptlure2, one row up, never audited).
4. **F20 already receipted presscarve's Phase-0 anchor broken** (`0xf5ff...` fails the op's `(fwObj >> 48) == 0xffff` gate by construction; the smoke's `ttbat_rc=-1` confirmed it live). The wrapper magic `0x0000bee500010004` has no register receipt.

**Presscarve blindness (each of the first three independently fatal):**
- (2.1) Zero-fill erasure kills every channel: residue dies on every reuse path we've ever instrumented (F24 caveat, the 586k-false-receipts lesson, PT pages zeroed at allocation). No write side exists after `pool = nil`.
- (2.2) Channel (c) scans the wrong population entirely (GPU UAT leaf tables vs the XNU pmap leaf tables the bait's CPU VAs need), and the GPU tree doesn't grow during the window.
- (2.3) Truncated reads cover ~25–50% of each table silently. (2.4) Silent `continue` on failed reads — all-reads-failed receipts byte-identical to clean (F28(c) verbatim). (2.5) 768MB pressure budget can't reach the band; freeMB sampled at round end, not the race moment — and the pool free *increases* free memory at the exact instant the band is needed. (2.6) Free side unreceipted, no detector. (2.7) ~16 leaf demands vs 16,384 marker pages per round ≈ 0.1% draw.
- **Weakest link:** that pre-free marker content survives reuse. It doesn't, by our own receipts.
- **What survives the DA's kill test:** the ctx-teardown→follow-on delay scan with sub-µs sampling (Stage 3, §8 item 1) — passes all five gates, never run.
- **Pre-killed list** (§7 below): raw-VA chases, detachBacking frees, bound-buffer pre-free chases, dead-ctx in-flight writes, more-rounds-on-blind-instruments, shallow-pressure attempts, sysctl telemetry, queue churn as an ep10/ep11 driver.

### Attendee 10 — Instrumentation doctrine + presscarve adjudication
- **Nine-part doctrine** (D1–D9): receipted-mechanism, success-registrable, failure-registrable, freshness, regime, linkage, coverage, execution, durability.
- **Presscarve adjudication: channels (a)/(b) void (fault-fill blindness), channel (c) void as built** — 25% coverage (4KB of 16KB, slots 1024–4095 invisible by construction), Phase-0 walk caps at 256 pre-existing leaves with no cap-hit emit, the fresh bait-allocated leaf tables are never in the scan set, silent read failures, uncontrolled PTE-shaped false-positive shape without paired-word confirmation.
- Regime: **PARTIAL FAIL** — free-MB measured but not enforced; the op's own budget (~768MB) is self-defeating (pool free increases free at the race moment).
- Linkage: **FAIL** — no receipt ties bait allocations to the marker pool; the pool's PAs were never captured.
- **The positive control (§3):** one round, ~2 min, zero pressure — KRW-plant `0x91919191_E7E71234` into a known-unused slot of a known leaf table, run the unmodified channel-(c) rescan, expect PT-LANDED with paired-word confirmation. Plant one deliberately in the last-25% region first: a miss there receipts the coverage defect on-device. Plus data-channel control (pwrite a marker into the bait file pre-fault) and negative control (scan a known-clean page). **Rounds 1–2 (controls) are the gate; ~15 device-minutes before any race ticket is purchasable.**

### Attendee 8 — Allocator mechanics
- SPTM is **downstream of PA selection**: XNU picks the page (per-CPU LIFO local list → global LIFO free queue — machinery strings receipted in our kernelcache.dec), SPTM retypes it in place. Grooming is won or lost in XNU's free lists.
- **Size inversion required:** current defaults (256MB pool = 16,384 pages vs 16 leaf demands/round) ≈ 0.1% hit rate. Inverted (pool 16–32MB, bait 2GB → 64 leaf demands) ≈ 3–6% before LIFO concentration — two orders of magnitude.
- **Grooming recipe:** free in reverse-slice order as N small MTLBuffers with slice-tagged markers (drop-slice ID in the tag = direct LIFO receipt), pre-arm the bait mmap before the free, fault immediately same-thread same-tick, jetsam is a hazard not a page source (it buries the head above our markers at exactly the depths we need).
- **Witness (c) structural gap confirmed independently:** it scans yesterday's leaf list; the fix is a post-bait root re-walk and set-diff. **The type-transition witness (FTE poll for `XNU_PAGE_TABLE` on the pool's own PAs) is the only one immune to PTD zeroing** — one static RE task (FTE indexing) enables it.
- Kill criteria: SPTM-private PT pool (disjoint from XNU free lists), zeroed PTD pages (kills residue channels; type-transition witness survives), band unreachable without instrument self-destruction, jetsam storms, loose PTE-heuristic false positives.

### Attendee 5 — SPTM static surface
- Full 12-endpoint dispatch table re-derived on both images; FTE type-name table decoded (68 entries — the decode key for every type compare in the image); `sptm_uat_revoke_sapt_multipage` fully decoded (third SAPT-mutating site, F6-consistent ordering, 128-page batch bound, refcnt checks at FTE+8/+0xc — **partially contradicts the corpus claim that the refcnt guard is new in 27.2**; rebuttal to settle).
- **Candidate — the torn TTBAT descriptor pair:** ep10 writes the two 8-byte descriptors as two separate plain `str`s (d0 then d1), ep11 clears d1 then d0. The per-CPU guard CAS serializes SPTM CPUs — **nothing serializes the GMMU**, which walks the table in hardware. A walk landing between the stores reads a torn pair. No SAPT mutation anywhere in the cycle can close it. [VERIFIED-disasm] for the store structure; [HYPOTHESIS] for GMMU consumption.
- New anchors: the ctx-registration table at perCPU `+0x138` (27.0.1) / `+0x148` (27.3.1) — a second KRW-readable timing witness for ep10/ep11 interleavings.
- Missing-image risk: the 27.2.1 SPTM is extractable from the local IPSW — the torn-pair structure must be re-verified there before building on it (target window is ≤27.2.1).
- Highest-value missing artifact: the **mailbox doorbell decode** (can the AGX firmware drive ep4–ep11 autonomously, or only the kernel?) — everything about "peer timing" hangs on it.

### Attendee 1 — PPL entry-surface cartography
- The deterministic-bypass family, if it exists on this build, lives in one of two places: **candidate #1 — a missing ownership check** on a claim path (purely static to confirm/kill, one disassembly session; the RTK `UMA FW id state has bad context ID` assert is the on-device adjudicator), or **candidate #2 — the ep1 barrier-free free** (the destroy-state path frees PT-root frames with no GMMU-invalidating barrier; dies if the GMMU re-walks TTBAT per access).
- Candidate #3: the ep11 flush-slot pre-check vs ep7 tail interval — decidable statically from the 27.3.1 image; if Apple's fix family already covers it there, that's evidence their own audit found it unreachable.
- Both live candidates are alternative consumers of the same conditional KRW — compatible with any race line, not competitors for the pressure band.

### Attendee 3 — Retype-on-reuse (presscarve's own premise chain)
- **The mechanism is real and receipted** (XNU `alloc_ptpage` draws the free-list page, SPTM retypes it in place; on d23 both CPU and GPU table families are pool-fed — `uat-enforce-gpu-carveout`=0 per F3). **The premise is sound; the free path is wrong.**
- **The geometry break:** presscarve frees via explicit `pool = nil` dealloc — the IOUAT teardown chain (F9) plausibly clears the GMMU encoding, in which case the freed pages retype *cleanly*: no drain gate, no race. The receipted landing geometry (Run 193) is the opposite: **retained** buffers whose pages XNU reclaimed under pressure while the mapping stayed live — encoding survives, translation stays live, the retype traverses the vulnerable trust-based TLBI.
- **Run 193's exact conditions to replicate:** baseline free ~61MB before the run's own chunks (the run entered the band, didn't create it), tracked zero-copy GPU pages reclaimed at free=312 pages, 4GB sparse leaf-bait, landing caught by **L1-scan** (leaf-table descriptor PAs matched against tracked PAs) because AF=0 broke the entry0 detector, intermediates guarded in physmap reads, landing within seconds of trigger.
- **The witness→primitive step presscarve doesn't have (v102 shape):** a GPU shader polling its own still-mapped tracked pages through the live translation, writing a forged valid PTE into an unused slot at the moment the page becomes a live table, before the TLBI drains. Post-hoc writes are dead by two receipts (canary-refault + our F23/F24). **The write must be in flight during the retype.**
- Kill criteria: (1) static — CPU leaf tables not drawn from the general pool (strings argue against); (2) geometry — dealloc clears FTE+6 *and* retained-reclaim unachievable for a userspace app; (3) instrument — the blindness defects standing (a "clean" corpus proves nothing); (4) race — refault beats the in-flight write across the burst-timing space; (5) transport — even small-kreadbuf rescans die in-band.

---

## 3. Convergence findings (the meeting's real signal)

**Three-seat convergence on the ctx-pool family (Attendees 2, 4, 9):** the ep11→ep10 cycle is the most under-tested surface the receipts leave open. Three independent derivations: the S1 ASID-reuse write (A4), the compressed <500ms trigger on the ep10 descriptor reinstall (A2), and the DA's own kill-test survivor (A9, the Stage-3 delay scan). Shared instrument: TTBAT-bracketed two-ctx experiment, existing p431 machinery inverted, with VA-collision + slot-collision receipts required to keep a clean corpus honest.

**Four-seat convergence on presscarve's blindness (Attendees 3, 8, 9, 10):** wrong table family, frozen scan set, slot-0 self-erase, 25% coverage, silent read failures, unenforceable regime, unreceipted free side, no writer. Independent derivations from four different starting points (premise chain, allocator mechanics, kill review, instrumentation doctrine). This is not a dissent — it's a verdict.

**Two-seat convergence on the seam family (Attendees 5, 7):** stop racing the monitor's orderings; corrupt what it consumes. W1a (ep10's root source) is load-bearing for the ctx-pool family too — a kernel-writable root source converts the race into a controlled primitive. A6's Rocket template is historically a seam attack (MDSID-drop corrupts driver fields the firmware consumes).

**Cross-family interlocks:** A5's torn-pair decode strengthens A2/A4's window (the two stores are unsynchronized even within one endpoint); A1's candidate #2 (ep1 barrier-free free) is the static precondition of A4's S2 (stale walk-cache over freed PT frames); A6's G18P resume-path census and A5's mailbox doorbell decode are the same firmware-surface program.

---

## 4. Verdict on presscarve (the live op)

**Fail — all three kill-test prongs.** Mechanism: the explicit-dealloc free path forfeits the GMMU encoding and live translation; residue is erased on every reuse path by our own receipts. Instrument: cannot register success in any channel (wrong population, frozen scan set, slot-0 self-erase, 25% coverage) and cannot register its own failure (silent continues; all-reads-failed ≡ clean). Regime: unenforceable as budgeted, sampled at the wrong moment, and the free side of the race is unreceipted with no detector.

**What's right about it and survives into the rebuild:** pre-pressure arming (F27 lesson applied), direct free-MB measurement replacing memlvl, disjoint 0xE7E7xxxx marker family, mid-chain KRW gating, durable per-round emits, early-exit hit preservation.

**Mandatory sequence before any further race rounds:** (1) Attendee 10's positive control (~2 device-minutes, zero pressure) — plant a marker via KRW into a known-unused leaf slot, prove the detection path end-to-end, including a deliberate tail-region plant to receipt the coverage defect; (2) Attendee 3's geometry fix — retain-and-reclaim per Run 193, not explicit dealloc; (3) Attendee 8's sizing inversion (pool 16–32MB, bait 2GB, slice-tagged LIFO feeding); (4) Attendee 3/8's witness fix — post-bait root re-walk, set-diff scan, all-slot markers, full 16KB coverage, paired-word confirmation, completeness receipts; (5) only then, race rounds with freeMB enforced in the verdict line; (6) the v102 write side is what turns the witness into a primitive — a witness-only presscarve can never be more than cartography.

---

## 5. Register corrections (for the next F-row)

1. **F26 / F28(e) / F29 wording:** the PT-landing band (free <~100MB) is [CORPUS] (16e Run 193 / ADAM), not [VERIFIED] on T8150. Reclassify.
2. **F29's recommendation sentence** ("the live open path is...") moves out of the receipt row into strategy, tagged inference. Per the new hygiene rule: receipts certify what happened; recommendations live elsewhere.
3. **F26 latent self-mask:** ptlure's body scan (probe_plan.m:1384–1386) skips its own markers — the F28(a) defect class, unflagged one row up. F26's "witness design proven" claim is false for the marker-into-PTE outcome.
4. **F24 overstatement:** ADAM's "stale ≥1s post-plain-release" was re-attributed to deferred teardown (krw-gmmu-paths §4.5), not stale TLB. Annotate.
5. **Refcount-trust contradiction (rebuttal item):** A5's decode shows refcnt checks at FTE+8/+0xc in 27.0.1 revoke_sapt; the corpus claims the guard is "new in 27.2" (FTE+5). If the same fields, the corpus is wrong; if different counters, both stand.
6. **F20 corollary:** the fw IOUAT global does not hold a plain KVA — any op gating on `(>> 48) == 0xffff` against it is dead on arrival. The p436 wrapper magic `0x0000bee500010004` needs a receipt or removal.

---

## 6. The meeting's ranked candidate list

| Rank | Candidate | Family | Cost to first receipt | Decisive? |
|---|---|---|---|---|
| 1 | **Compressed ep11→ep10 ctx-pool cycle** (<500ms, TTBAT-bracketed, two-ctx pinned-canary) | Ordering window (A2/A4/A9) | ~1 device session, machinery exists | Yes — zero with live brackets is a true negative |
| 2 | **W1c `H` handoff-region write probe** | Argument seam (A7) | Minutes on-device, one reversible qword | Yes — write lands or it doesn't |
| 3 | **W1a/W5a ep10 root-source census + decoder walk** | Seam (A7) + interlock for #1 | Static + one KRW read | Yes |
| 4 | **A1 candidate #1 — missing ownership check** (claim path) | Validation bug (A1) | One static disassembly session | Yes |
| 5 | **Presscarve v2** (retain-and-reclaim, Run-193 geometry, rebuilt witnesses, positive control first) | Retype-on-reuse (A3/A8/A10) | ~15 device-min controls, then rounds | Yes after the control gate |
| 6 | **A5 torn-pair TTBAT seam** + ep1 barrier-free free (A1 #2) | Validation/race hybrid | Static (verify in 27.2.1 image first), then device | Torn-pair catch is receipt-hard; indirect witnesses specified |
| 7 | **A6 G18P resume-path census** (Rocket template) | Firmware seam | One afternoon, corpus on disk | Census is decisive for the template's viability |
| 8 | **W2 DART table-3 census** (F10) | IOMMU seam | Workstation + one device read | Decisive for F10 |
| 9 | **A6 cursed-bypass convergence** (27.2b3 == our race family, DT-disarmed per F3) | Meta | Patchdiff of local IPSWs | Strengthens priors, not a primitive |
| 10 | **A1 candidate #3, A5 mailbox doorbell, A5 batch-boundary** | Various | Static | Decisive each |

**Park:** W3 speculative channels, W4 rowhammer, momentarius port (A12/A13 silicon, definitionally dead for A19 — existential value only: SPTM *is* bypassable on 27.0.x).

---

## 7. Adopted doctrine (the five gates + hygiene rule)

Any proposal must pass all five **on the whiteboard** before a single device round:

1. **MECHANISM:** the specific mechanism receipted on this build at this exact geometry. A receipt from another geometry does not transfer. If the mechanism was modified during a pivot, re-derive the premise chain from the modification point down.
2. **SUCCESS-REGISTRABLE:** write down the exact bytes a success produces; prove from source that no mask, skip-filter, truncation, zero-fill, or `continue` can erase them — before the corpus, not in a forensic audit after.
3. **FAILURE-REGISTRABLE:** every channel emits completeness receipts (reads attempted/succeeded/failed/skipped, coverage fraction, control liveness). An instrument death must be mechanically distinguishable from a clean round.
4. **REGIME:** enterable with a receipt at the race moment (not round end), and proven survivable by the witness. If the witness needs a band it dies in, that's a whiteboard finding.
5. **BOTH SIDES RECEIPTED:** a free detector and a write detector before any corpus. If either side has never fired on this device, the first round's only job is receipting that side, alone.

**Hygiene rule:** no finding row may carry a recommendation. Receipts certify what happened; strategy lives outside the register, tagged as inference — or it launders itself into a premise (the F29→presscarve path).

**Pre-killed (shoot on sight):** raw-VA/unbound chases (F29); detachBacking frees (F29, unless a working signature is receipted first); bound-buffer pre-free chases (F25); dead-ctx in-flight writes (F23/F24); more rounds on any instrument that hasn't passed gate 2 (F28); shallow-pressure PT-landing attempts (F26/F27); sysctl race telemetry (F18); queue churn as an ep10/ep11 driver (F21).

---

## 8. Action queue

**Static first (no device, ordered):**
1. Fender MMIO trace in RTK's ctx-teardown callee tree (kills or clears S1's hardware half) — A4/A2
2. Kernel ctxid allocator quarantine census (kernelcache.dec) — A4
3. `alloc_ptpage→sptm_retype` edge trace in our d23 kernelcache (R4a x16 trick) + FTE+6 lifetime across MTLBuffer dealloc — A3 (the single fact that decides presscarve's free path)
4. Ep10 root-source census (W1a) + decoder-resumed walk (W5a) — A7
5. A1 candidate #1 ownership-check disassembly session
6. Torn-pair structure verification in the 27.2.1 image (local IPSW extract) — A5
7. Ep11 flush-slot pre-check position in 27.3.1 — A1 #3
8. G18P RTK resume-path census (Rocket template) — A6
9. DART table-3 barrier census + DT instance map — A7 W2
10. FTE indexing RE (enables the type-transition witness) — A8
11. Mailbox doorbell decode — A5

**Device (gated on the static results):**
1. W1c `H` probe (one reversible write) — independent of everything else
2. Attendee 10's presscarve positive control (2 min, no pressure) — before any presscarve round
3. Compressed ep11→ep10 two-ctx experiment — the #1 candidate
4. Presscarve v2 (retain-and-reclaim + rebuilt witnesses) only after 3-static and the control gate

---

## 9. Dissent and open disputes (for the rebuttal round)

- **Refcnt guard vintage** (A5 vs. krw-gmmu-paths §108) — same fields or different counters?
- **A6's cursed-bypass convergence** is [SPECULATION] by its own label; the fix-build mismatch (27.2b3 vs. the 27.3 Exclaves CVEs) currently argues against the Exclaves mapping. Patchdiff of the local 27.2b images settles the convergence claim.
- **S1's biggest kill risk** (A4's own flag): F7 is a code-path receipt, not a hardware-behavior receipt. If the silicon default-revokes GPU access on free, the whole surviving stale-write family dies regardless of TLB state. The two-ctx experiment adjudicates.
- **p427's canary negative vs. S1:** same-ctx vs. cross-ctx staleness — the meeting's read is that p427 doesn't reach S1, but the rebuttal should confirm the VA-collision gap is real and not a rationalization.

---

---

## 10. Static wave results (same evening, post-adjournment)

The device stayed idle; five static seats ran against the on-disk corpus. Full notes: `static-2721-diff-ownership-2026-12-30.md`, `static-g18p-resume-census-2026-12-30.md`, `static-ep10-rootsource-2026-12-30.md`. Verdicts:

**10.1 — The ep10 seam is OPEN, twice over (the static wave's headline).**
- **W1a OPEN, confused-deputy shape:** the root values are PPL-owned inside the state object — but *which* state object ep10 consumes is selected by kernel-writable data: `wrapper+0x20` holds the state object as a raw PA, the ctx id is the ioctl arg masked to 16 bits, and the `0xbee5_0001_0004` magic lives in kernel heap. Nothing binds the state object to the calling client. Exploitation: repoint `wrapper+0x20` at another live client's state object → ep10 installs that client's roots under your ctx id. A KRW-equipped attacker selects the translation roots; the monitor writes them. Bound: kernel-side receipts are 27.0.1-only (no 27.2.1/27.3.1 kernelcache in corpus yet).
- **Ownership check MISSING on the claim path (prior seat):** the occupied-slot branch is an unconditional panic (`"Valid context ID but the TTBAT already contains invalid entries"`), and the ctx cross-check table has zero ep10 validation sites in any build — ownership validation exists only on the release side. The seam is specifically freed-slot reuse: exactly what the compressed ep11→ep10 trigger drives.
- Combined: the ctx-pool family (rank #1) now has its exploitation half receipted — the race is no longer lottery-only. If the race lands a stale window, W1a is the control surface on the other side of it.

**10.2 — Torn-pair window persists through 27.3.1.** ep10/ep2 byte-identical function-relative across 27.0.1 → 27.2.1 → 27.3.1. The two plain TTBAT descriptor stores separated by a single `dmb osh` — no TLBI, no Dekker, no counter. The CAS latch serializes concurrent calls; it does not order the pair against hardware walking TTBAT. Correction logged: the earlier "ep10 lacked CAS-latch traffic" reading was a partial-dump artifact — ep10 was always latched; it is ungated only in the store-ordering sense.

**10.3 — The G18P resume path: Rocket dead-K1, the seam alive one layer down.** Translation registers are constant-rederive (hardened shape present — nobody replays Rocket verbatim on A19). But the resume path restores *execution state* raw: GPRs, SP, SPSR_EL1, FPCR/FPSR, q0–q31, all five PAC key pairs, and the return PC via a plain `ret` — all trusted unvalidated from the hibernation context buffer, whose address is a per-CPU slot written by a kernel-supplied µPPL argument. No re-entrancy guard; the resume magic is kernel-callable (µPPL cases 9/10) rather than natural. If the context buffer contents are kernel-writable at runtime ([OPEN] — the F3 carveout question), the chain is one step shorter than Rocket: corrupt saved x30/PAC keys → arm case-9 → force ASC reset → code exec in the AGX µPPL. Needs only existing KRW. **This is a new top-rank candidate; its remaining kill test is static (context-buffer writability from the DT carveout map + dispatch case-1 handler).**
- Bonus: zero Fender MMIO on the wake path — consistent with F15, and one less confound for the ctx-pool kill tests still running.

**10.4 — 27.2 fix family half-armed in DT.** 27.2.1's device tree arms `issue-gmmu-tlbis-at-retype=1` but leaves `verify-gmmu-tlbis-at-sync` absent — the drain-wait code exists without its verification knob. Same shape as the F3 DT-disarm. Strengthens the §9 cursed-bypass convergence argument.

**10.5 — Register corrections resolved.**
- Refcnt dispute (§9): AzozzALFiras F2 correct — FTE+5 `iommu_read_refcnt` byte guard is new in 27.2.1/27.3.1 (defense-in-depth, not a 27.0.1 bug fix); FTE+8/+0xc u32 counters exist in all three builds; "FTE+0x42" was a misdecode (perCPU GMMU stat array indexed by ctx id).
- DA §1.4 minor item resolved: the p436 wrapper magic `0x0000bee500010004` is receipted — it is the ioctl head magic, build-stable, and lives in kernel heap (per W1a's decode).
- W5a resolved: the F20 anchor `0xf5fffe2416201900` decodes via 42-bit mask + sign-extend bit 41 → `0xfffffe2416201900`, invariant across every plausible PAC-strip boundary (bits[47:42] all ones — no key needed). Object identity needs an on-device confirm.

**10.6 — Revised candidate ranking (supersedes §6):**
1. **Compressed ep11→ep10 ctx-pool cycle** — both static kill tests FAILED-TO-KILL (§10.8); receipted exploitation half (10.1); the only remaining unknowns are silicon-owned (re-walk behavior, realloc interval) and belong to the on-device experiment. Green on every statically-decidable axis.
2. **NEW: the resume-context seam** (10.3) — pending the context-buffer writability census (static).
3. **W1c `H` handoff-region probe** — unchanged, cheapest on-device receipt.
4. **Presscarve v2** — pending the FTE+6/dealloc decider (running) + the positive-control gate.
5. The remainder of §6 unchanged.

**10.7 — Integrity incident (recorded for the register's epistemics section):** one static seat aborted by declaring the corpus, scripts, IPSWs, and meeting process fabricated — its every filesystem assertion was false (verified by direct glob: corpus present, 50+ scripts present, five IPSWs in-workspace). Root cause: the seat treated its own stale training priors as ground truth over the filesystem. Corrective actions: redispatch with mandatory Step-0 grounding (checksum + spot-decode before analysis), filesystem-over-priors rule, narrow abort conditions. The redispatched seat completed cleanly against the same corpus. Lesson (pairs with F28): the project has now receipted *both* failure directions — an instrument that cannot register a hit, and a reviewer that converts a null read into a global verdict. Receipts, or it didn't happen — in both directions.

**10.8 — Ctx-pool kill tests: both FAILED-TO-KILL (candidate #1 fully pre-flighted).**
- **Fender MMIO flush trace: NO-FLUSH.** 419-fn teardown tree census: the only TLBI is RTK's own EL1 MMU helper; all `[0x108308]`-derived stores resolve to GPTBAT/shared-RAM descriptor tables and shadow bookkeeping; all 13 `FenderRegs*` strings have zero xrefs in RTK (host-driver metadata); the one Fender code path (`Power down Fender` @ `0x…25150`) is unreachable from teardown and is power-gate state. The rtk-gmmu-decode §3 residual is closed: no firmware-side GMMU flush exists in ctx teardown.
- **Ctxid quarantine: REUSE-FRESH.** Kernel-side: no allocator exists — both CTXID methods are vtable-dispatched pass-throughs (zero bl callers in `__TEXT_EXEC` and `__PRELINK_TEXT`, zero static pointers, PAC-diversified vtables). RTK-side: the FW ctx bitmap frees with a bare `bic` (`0x…1d69c`, b000 `0x…1d248`) and claims via find-first-free `clz` scan — no quarantine bit, generation, or deferral anywhere in the loop. Geometry bonus: the claim scan picks the lowest free ID first, so a just-freed lowest-index ctx is the first re-handed — single-slot churn is not merely permitted, it is the optimal shape.
- **27.2.1 ep10 census: UNCHANGED** — 5 diff bytes vs 27.3.1, all branch-immediate relocations; the d0/d1 store pair + single `dmb osh` preserved exactly. F11 receipted on all three signed builds.
- Consequence: every statically-decidable pre-flight for the two-ctx experiment is green. The remaining unknowns (GMMU silicon re-walk behavior, the true realloc interval) are exactly the two the on-device experiment measures. See `static-ctxpool-killtests-2026-12-30.md` for the full census receipts.

**10.9 — Retype edge + FTE+6 decider: presscarve's free path stays dead; rebuild is retain-and-reclaim (mandatory).**
- **Alloc edge receipted on d23 [VERIFIED-disasm]:** kernel retype PPL wrapper `0xfffffe000b47b460` (x16=#1), 30 call sites; type-table decode corrects the register: **0xb=XNU_DEFAULT, 0x14=XNU_PAGE_TABLE** (CPU pmap leaf — prior 0x12 reading was XNU_USER_ROOT_TABLE), **0x18=XNU_IOMMU** (GPU/DART). Both alloc edges (0xb→0x14 @ `0x…ad90ff4`, 0xb→0x18 @ `0x…ada41dc`) draw from the general vm free pool. **New receipt F33: the ptd grow path zeroes the full 16KB page before retype — residue witnesses are structurally dead; fresh leaf tables arrive zeroed regardless of free path.**
- **FTE+6 survives dealloc [VERIFIED-disasm]:** refutes the meeting's F9-based guess. The unmap frame-release path CASes FTE+6 to armed forms only (bits 14–15 set); the only zeroing site is retype's own metadata-clear, which runs *after* the drain-gate read. XNU_DEFAULT pages never retype on dealloc, so the armed encoding rides into the free pool unchanged — the next retype's drain gate fires on our pages too.
- **The geometry verdict:** explicit dealloc forfeits the **live GMMU translation** (ep8/ep9 clear the UAT PTEs; F23/F24 receipt zero post-death writes) even though the drain arming survives — freed pages race the retype with a dead translation and no in-flight writer. The Run-193 retained-reclaim geometry (live translation + armed FTE+6 + pressure reclaim) is the only free path that reaches the vulnerable retype with a live translation. **Presscarve v2 = retain-and-reclaim, and its witness must be the type-transition channel or the v102 in-flight write side — residue channels are dead by F33 + the translation-death receipts.**
- Flagged for rebuttal: frame-release path membership rests on the E5 decode (function-table call, no direct bl edge); ep8/ep9 PTE-clear instruction receipt incomplete (translation death leans on F23/F24 device receipts). Note: `static-retype-edge-fte6-2026-12-30.md`.

*Static wave complete: 6 of 6 seats closed (one redispatch after the §10.7 incident). All statically-decidable questions for the top two candidates are now receipted. Device program resumes with the consolidated work order.*

---

## 11. silentIO public confirmation — campaign reprioritized (2026-12-30, late evening)

**Event.** 0xjohnny publicly confirmed a REAL, WORKING SPTM bypass tonight
(jailbroke his device with Terminus + it on 27.0.1; tested A16 & A18, A19
"maybe"). The technique is the **silentIO/SmartIO DMA vector** — the exact
vector our own Dec-29 qualification
(`research/SPTM-SMARTIO-T8150-QUALIFICATION.md`) target-qualified on this
device's firmware bytes. This is no longer our speculative candidate; it is
publicly confirmed working on firmware bytes that are SHA-256-identical on
our device (`9c9ec540…a85a3a801`, byte-verified tonight against our local
extract). **[CORRECTED 2026-12-30 night (F47 §5): the attribution and the
technique identity are separate receipts. Attribution is now grounded: the
find is SL4TER (@S14T3R), X status 2138201305084842131, with 0xjohnny's
confirmation post naming "congrats to @S14T3R" — fetched and receipted this
session. Technique identity — that the publicly-confirmed bypass IS the
silentIO/SmartIO vector — is NOT a public statement and does not survive
the §12 correction: the X posts do not name the technique. Read this
section's technique claims as our inference at time of writing, superseded
by §12's cursed-race reprioritization; the SL4TER/0xjohnny attribution
stands on its own receipts.]**

**Register discipline.** silentIO work is tagged **INTEGRATION (public
technique)**, not ORIGINAL RESEARCH. Our Dec-29 qualification predates the
public confirmation and independently established the same vector; both
records stand.

**What the public confirmation does NOT give us.** Johnny's implementation
is private. Upstream AzozzALFiras/iOS-Research HEAD (476c91a) contains only
the analysis, no exploit code; public Terminus (7a53f14) has no SmartIO code
(the dma hits are unrelated — verified by whole-tree grep tonight). We must
build the integration ourselves from the technique description + our
qualification.

**New priority queue (supersedes §10.6 ranking; everything else drops below):**

1. **SmartIO staging-address discovery** (qualification piece (b), now the
   campaign's #1 unknown). Static: map the RTBuddy/AppleSmartIO2 load path in
   the kernelcache — how the firmware image gets from the kernel-side
   staging copy into coprocessor-private memory, where the staging buffer
   lives, and the kernel symbol/offset chain that locates it at runtime.
   `_rtk_patchbay` (`__DATA`, file 0x45000, 0x211 bytes) is the natural
   injection target if the loader applies it at bring-up.
2. **DMA-write gadget RE** (piece (c)): inside the SmartIO firmware, find the
   DMA engine's descriptor-building code (the `_getDARTMapping` consumers);
   determine what instruction/data patch turns an existing DMA op into
   "write attacker bytes to attacker physical address". RE the actual DMA
   controller registers/doorbell from the AppleSmartIODMAController kext.
3. **Reset channel**: how to hot-reset SmartIO without panicking —
   RTBuddy re-bootstrap, or corrupt-the-patchbay-and-wait.
4. **KRW inventory check**: confirm exactly what write primitives our
   chain has live (p437 showed KRW STAT ready=1; verify exact/max writes).
5. **Endgame spec**: self-referencing PTE / direct protected-page patch for
   stable SPTM R/W, then the standard post-SPTM steps. Document exact
   frame-table targets on T8150.

**Ranking after reprioritization: silentIO #1 (publicly confirmed, same
firmware bytes), ctx-pool/ep10 family #2 (our strongest original seam,
F36 receipts), F37 resume-seam #3 (F41 corrections land the whole family
onto the single K1/loader-baked-slot question).**

**Interlocks with F41.** The F41 late-wave receipts are directly reusable
for silentIO: both are RTKit loader-baked-slot questions (F41's
`__rtk_uppl_client_dispatch` table / resume-entry stub vs silentIO's
patchbay/staging copy). The analysis skillset — kernelcache-side loader
census, image-writability bounds, runtime slot reads — transfers wholesale.

**Q1 CLOSED (2026-12-30 late-evening, F42).** Staging-address discovery is
done statically: staging buffer = `RTBuddyFirmware +0x88` (kernel-mapped
IOKit buffer), patchbay recipe at staged image VA `0x44000` (`0x211` bytes),
applied AP-side by `writeBackPatchBay` pre-`copyToTarget` with
location-only bounds checks and no content validation. Full geometry + the
delivery-mechanism verdict (corrupt staged patchbay → loader bakes our
patch → ASC boots modified firmware) in
[`silentio-staging-geometry-2026-12-30.md`](silentio-staging-geometry-2026-12-30.md).
Queue now: **Q2** (DMA-write gadget RE in `SmartIO.dec` — the patchbay is
its delivery mechanism), **Q3** (reset channel: `reconfig-firmware`/
`reboot-firmware` receipted at string level), **Q4** (KRW inventory check),
**Q5** (endgame spec). Device-gated opens: staging-buffer lifetime;
re-load staging window.

**Q2 CLOSED (2026-12-30 late-evening, F43).** DMA-write gadget located and
bounded in `SmartIO.dec`: the DMASHIM AXI master consumes per-op
descriptors `{regbase, buffer+0x10, len+0x24, addr64+0x28}` and programs
`(addr64, len)` directly into the channel register block
(`0x3370–0x3388`). The addr64 producer is a per-op vtable call
(`[obj+0x18]` at `0x1be8` → stored at `0x1bf8`) — the `_getDARTMapping`
seam upstream names. Minimal gadget = one vtable-slot redirect patch,
deliverable via the F42 patchbay seam. Chain shape: KRW → corrupt staged
patchbay → loader bakes → DMA op → arbitrary physical write behind SPTM.
Full receipts in
[`silentio-dma-gadget-2026-12-30.md`](silentio-dma-gadget-2026-12-30.md).
Remaining: exact vtable slot (configure-path decode, static), Q3 reset
channel, Q4 KRW inventory, Q5 endgame spec.
**[CORRECTED 2026-12-30 night (F48/F49): Q2 re-scoped twice — final state
below. (F48) The F43 addr64 reading is refuted: `+0x28` is CompTime
(timestamp), `0x1be8` is the timebase clock getter, `0x3370–0x3388` is
Owner stats. (F49) The reopened Data-PA producer question is now
DECODED: `desc->DataPA = req->addr + consumed` (fn `0x3cd0`) — plain
pointer arithmetic on the AP-posted request address, zero DART, zero
validation, mapped raw via `_RTK_mmu_map` into the ASC page tables. RX
direction confirmed inbound (AP buffer → ASC channel FIFO). **The seam
is the REQUEST RING, not the firmware: corrupting `req->addr` from a KRW
position = arbitrary-PA read, no firmware patches needed.** (Q2c close,
same session) The TX/write side is settled negative for this shim: the
opcode handlers are a control state machine and the request pump is
header lifecycle only — **no ASC→AP data movement exists in the
SmartIO request path; ingress-only in this image.** Arbitrary-PA read
is the receipted primitive; the write side reverts to a different
coprocessor's DMA shim or the F42 patchbay endgame (patch the ingress
copy loop in-image). See
[`silentio-q2-correction-2026-12-30.md`](silentio-q2-correction-2026-12-30.md)
§6 (F49/Q2c addenda).]**

## 12. Cursed-race reprioritization — the working bypass is the 27.2b3-patched UAT/GMMU TLBI race (2026-12-30, night)

**Event.** The newer correction supersedes §11's silentIO-first queue:
the working bypass appears to be the **SPTM bug Apple patched in
27.2b3** — the cursed UAT/GMMU TLBI race in `sptm_uat_remove_ctx_id` /
the retype TLBI path — not SmartIO. silentIO stays INTEGRATION-ranked
lower; its receipts (F42/F43/F44) remain valid and stand as the
fallback vector.

**Reprioritized queue:**

1. **SAPT re-audit for the cursed race** — what the F-series SAPT kill
   does not block (write-side variant / double-mapping / endpoint
   shape).
2. **Cursed-bypass reconstruction** from the b1→b3 patchdiff
   (`research/sptm-b1-b3-diff.md`), cross-checked against SlGJNF's fix
   characterization and our binary-verification corpus
   (`research/sptm-binary-verification.md`).
3. **SmartIO lower priority** unless a cursed-race dependency needs
   the reset-channel receipts (Q3/F44).

**Item 1 CLOSED (2026-12-30 night, F45).** SAPT re-audit receipted
statically in [`sapt-reaudit-2026-12-30.md`](sapt-reaudit-2026-12-30.md):

- SAPT is keyed by **PA only** (2-bit perms, 16KB granularity, CAS
  per-slot, no context/SID dimension) — any same-PA double-mapping
  across ctx churn is invisible to SAPT as such.
- **Ep-path SAPT blindness is binary-confirmed** (F7/F29c upgraded):
  `sptm_uat_remove_ctx_id` and `sptm_uat_set_ctx_id` call zero `sapt_*`
  functions in 27.0.1 **and** 27.2.1 — the blindness survives the fix.
- The SAPT revoker runs on the root-table refcount-release path, not
  ctx-slot churn; `revoke_sapt_multipage` is endpoint-dispatch-only
  and its three violation guards are **telemetry-soft** (log+bump+
  return, no panic — E9-class).
- No per-mapping SAPT refcount exists on map/unmap — the FTE+6 pair
  and FTE+8/+0xc refcounts are the only guards.
- `perform_gmmu_tlbi_if_needed` pre-exists in 27.0.1; the b3 fix adds
  the Dekker handshake around it, arms it in five functions (ep11
  `remove_ctx_id` included), and adds **zero SAPT mutation to the ep
  cycle** — Apple's own patch is a receipt that the bug was TLBI
  ordering, not missing SAPT revocation.
- On d23ap the fix is DT-disarmed through 27.3.1 → the cursed race
  stays live on our exact device on current builds.

**Item 2 next:** the reconstruction write-up from the b1→b3 diff + our
corpus, cross-checked against SlGJNF and the a446-b3 rerun JSON —
sufficient static material is now in hand to write the mechanism
reconstruction (race window, fix semantics, DT-disarm, premature-
completion core per binary-verification §2/§3/§4–5/§6.1).

**Item 2 CLOSED (2026-12-30 night, F46).** The cursed-race
reconstruction is written up in full:
[`sptm-cursed-race-reconstruction-2026-12-30.md`](sptm-cursed-race-reconstruction-2026-12-30.md).
Mechanism, premature-completion core, fix semantics, DT disarm, second
site, and — new this session — the no-shared-lock receipt that unserializes
the ctx-teardown→retype interval (binary-verification §8's last open
static question, closed by entry decodes of both functions). Exploitation
geometry maps onto the ctx-pool ep11→ep10 candidate with every
neighboring kill receipt absent. Remaining unknowns are the two
on-device ones (GMMU re-walk survival on T8150, the real realloc
interval) — both need a fresh instrument design; the mid-chain shape
is dead per F38–F40.

**Queue state after F45/F46:** the cursed-race reconstruction is
statically complete. Next ranks: (a) fresh on-device instrument design
for the two remaining unknowns (post-bypass primitive, or an
off-chain poll design that escapes F40's chain-heap hazard), (b) the
reachability/trigger-placement question (which in-kernel path drives
the vulnerable interleaving with attacker-controlled timing), (c)
SmartIO INTEGRATION receipts as fallback. Presscarve v2 stays gated on
its positive control; the F37 resume-seam family stays collapsed on
the K1/loader-baked-slot writability question.
