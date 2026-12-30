# Round-4 public sweep — 30 December 2026 (evening)

Second full sweep of the public record (first was the round-3 fact-check corpus,
cutoff 30 Dec morning). Scope: new repos, X posts, Apple advisories, and the
three operator-supplied repos (lara-f2, Cyanide-terminus, Samae). Every item
below was pulled from primary sources this round. Provenance tags: [P] =
primary fetched this round; [X] = social claim, not independently verified.

## 1. The headline: three public lines now converge on our exact open question

Our p431 (in-flight cross-ctx stale-write, hardware negative, F23) and the
planned realloc-window variant (free+realloc within one **live** ctx) sit in a
now-crowded public landscape:

### 1.1 Blu3Jay74 (X, 2026-12-29) [X]
Independent claim: "SPTM itself has a hole on 27.0/27.0.1. The GPU keeps a
stale translation" after free/realloc, and "the TLBI hardening that eliminates
it only exists in 27.2." Self-reported capability ceiling: page-table control,
physical-memory control, and stale translations confirmed on device — but
**page reclaim not achieved**; explicitly declines to claim a bypass without
that last step. Reports his chain (root+sileo on 27.0.1) reached root without
touching SPTM-guarded memory ("sidestepping was never the endgame").
Reading: same vulnerability class as our F-series retype-TLBI line; same
stuck point as everyone (stale translation confirmed, freed-PA reclaim not).

### 1.2 reyyanbereka2010-dotcom/sptm-lab, `16e_sptm_bringup.md` [P] — the closest public cousin of our ep10/ep11 line
iPhone 16e (t8140) / 24A446, Terminus-KRW-assisted, SPTM-820.x decode:
- **DT evidence matches ours**: `issue-gmmu-tlbis-at-retype=1` present on
  24A446/24B156/24C101 DTs; all 27.2 verify knobs absent. Retype-time GMMU
  TLBI is fire-and-forget (`dsb` only, no completion check) — same
  trust-based verdict as our ep11 decode and the ADAM D23AP bytes (1.3).
- **`PT_LANDED` (Run 193, hardware receipt)**: under sustained system memory
  pressure, SPTM retyped a **GPU-mapped** tracked page
  (`XNU_DEFAULT → XNU_PAGE_TABLE`) and XNU used it as a leaf page table for
  their churn mapping. That is the end state our realloc-window variant
  hunts for — the retype side of the race is **proven reachable** on
  27.0.1 silicon.
- **Why their race lost (twelve+ runs, v102–v113)**: GPU verification after
  the fact always read the old canary — IOGPU/VM **refaults the MTLBuffer
  backing to fresh pages** once the retype-time TLBI completes. Their
  verdict: a GPU write must be *in flight during* the retype/populate
  window. All injection attempts to date: `injected=0 userProof=0`.
- **Engineering receipts directly usable by us**:
  - GPU compute-shader spin bursts must be **≤500k iterations** — 8M hangs
    with `kIOGPUCommandBufferCallbackErrorHang` at ~506ms (matches our p431
    atomic-spin calibration work; our self-sustaining queue is the stronger
    design).
  - Only **one 4GB VA reservation** is possible per process; large RW
    `MAP_NORESERVE` reservations are denied (ENOMEM) — use `PROT_NONE` +
    `mprotect` (their run-190 panic and fix).
  - **Shared-file leaf-table spray**: map one shared file page at the base
    of every 32MB block so leaf-table *allocations* dominate over data
    pages — ordinary churn lets data pages compete tracked pages away
    (their run 198: `chunkData=49 pt=0`).
  - **Zero-KRW hit signaling**: shader writes a hit flag into a shared
    MTLBuffer the CPU polls — per-cycle KRW alias scans are too slow
    (~60s/cycle, 1310 `KRW TRANSPORT THROTTLE` lines in run 199).
  - `host_statistics64` free count can **freeze** (run 203) — use
    `kern.memorystatus_level`; `vm.page_free_count` sysctl is gone.
  - Guard **every intermediate L1/L2 page-table PA** in physmap alias reads,
    not just the leaf PA (run 202 panic: `Unexpected fault in kernel
    physical aperture`).

### 1.3 Zichao-xu/ADAM `desens-work` Session-25/28–33 docs [P] — same race, userspace-only side
iPhone Air (T8150/D23AP) / 24A437:
- **DT raw bytes (from Apple CDN via ZIP64 Range, 12MB)**:
  `issue-gmmu-tlbis-at-retype = 01 00 00 00` at FDT 0x3cfe4;
  `agx-address-space-mgmt-mode = 1`; all three verify keys **count=0** in the
  352,928-byte FDT. SPTM gate disasm at file 0xf5a8c matches the 16e decode
  line for line. Methodology note we already follow: "userspace can't read
  the DT key" ≠ "key absent" — pull the IPSW DeviceTree.
- **Live-ctx stale-translation receipts (T8150, zero KRW)** — this is the
  **public positive baseline for our realloc-window variant**:
  - Classic MTLBuffer release: stale GMMU translation reads victim magic
    for **≥1s post-free** (64/64 raw reads at +0..+1000ms).
  - First spray allocation **immediately and precisely reuses the victim
    VA** (LIFO): at t=100ms the old GVA reads the *new* resource's tags.
    Verdict: unmap+remap complete synchronously at first realloc; **no
    "stale translation pointing at freed PA" window observed** in the
    plain release form — consistent with our p431 reading and with
    Ping-2o swarm report 56 (16e verdict).
  - **`-[IOGPUMetalBuffer detachBacking]` (private API) works on 27.0**:
    `responds=1`, executes, and gives a **controlled trigger** — teardown
    completes asynchronously in **100–250ms** (vs ≥1s for plain release).
    Under churn load teardown stretches past 300ms — **the window is
    load-widened**, i.e. a usable stale-translation generator.
  - **MTL4ArgumentTable setAddress raw-read oracle** (Metal4 API, no
    resource validation): 64/64 hit gate on T8150 — a better witness than
    argbuf-style probes; needs direct-pointer shader + GPU-touch-first.
  - Honest negatives matching ours: N3R 480 samples zero PTE-like landings
    under 8MB–304MB single-process pressure; process-level jetsam (~2GB
    held) fires **before** the pageout scanner reaches GPU pages. Their
    pinned conclusion: **PT landing needs device-wide memory pressure**
    (free <~100MB baseline from many apps open — the 16e Run 193 condition);
    a single app cannot produce it. Their §16 reproduction attempts on an
    idle Air failed exactly as our single-process runs would.
- §17 (external intel, 2026-12-29 late night): Blu3Jay74 + Jones.dev
  (Terminus krw_init stages 1–4 on A19 Pro/27.0.1) apparently merging; the
  frontier's stuck point is identical to ours: **stale translation proven,
  freed-PA reclaim not**.

### 1.4 What this changes for our chain
1. **p431's negative is corroborated and explained publicly**: the
   meaningful stale window is buffer-level within a **live** ctx, not the
   ctx-death path (refault after ep11/TLBI kills it — sptm-lab's canary
   refault is the same phenomenon our claimer sweeps didn't see).
2. **The realloc-window variant is now a race with a public positive
   baseline**: stale translation survival (≥1s / 100–250ms detach) is
   receipted by others; what nobody has won is stale→freed-PA→retype with a
   GPU write in flight. PT_LANDED proves the retype side happens.
3. **Design upgrades for our next experiment**, from receipts not guesses:
   use `detachBacking` as the explicit trigger (compressed, controllable
   window); use an MTL4 setAddress-style raw-read oracle as the witness;
   require **device-wide** memory pressure (many background apps / camera /
   browser tabs) rather than single-process allocation; keep GPU bursts
   ≤500k iterations; use shared-file leaf-table spray so page-table
   allocations dominate; signal hits through a shared buffer, not KRW scans.
4. **Corroboration of our DT/TLBI decode**: three independent groups (16e
   t8140, ADAM D23AP/T8150, rowanwang67 A15) all read
   `issue-gmmu-tlbis-at-retype=1` with verify keys absent on 27.0.x, and
   rowanwang67's µs sampling shows SPTM-side Dekker `H+16` flat zero in
   27.0 while firmware raises `H+17` ~1200/s — matches our ep11
   trust-based analysis and the b3 patch shape.

## 2. Apple / vendor record — nothing new beyond our existing doc

- **iOS 27.3.1 (14 Dec→21 Dec 2026)** [P]: advisory fetched; **no SPTM /
  Secure Exclaves content**. Only an in-the-wild MobileBackup SQLite fix
  (CVE-2026-145459, Maddie Stone/Bill Marczak — Lockdown-Mode-targeted
  attack, pre-27.3) plus boringssl/WebKit minor items. 27.3.1 is a non-event
  for our chain; 27.3 remains the boundary where the ANE primitive died.
- 27.3's Secure Exclaves pair (CVE-2026-145396/145402) unchanged; CNA
  records still say "below 27.3 affected". Already in
  `apple-sptm-advisories.md`; no revision needed.

## 3. New/updated public projects (landscape, not directly on our race)

- **Dopamine 4.0 announced (POC2026 aftermath)** [P]: new PPL/SPTM bypass for
  **17.4–18.3.2, A14–A17 / M1–M3**, fixed in 18.4b1; staturnz demoed
  iPhone 12 mini / 18.1 root. opa334: the 27.2b3-patched bypass is
  "incredibly cursed," hard to reconstruct by patchdiffing, and (his guess)
  "above the silicon ceiling" for LLM help. Not applicable to 27.x — but it
  confirms the *other* bypass rumor we track was for the 17.x line, and the
  27.2b3 fix we've decoded (UAT Dekker + GMMU verify) is a **different**
  candidate from Dopamine's 18.4b1 one. Keep these un-conflated.
- **opa334 POC2026 talk** "iOS Jailbreaking: From P(PL)ast to PreS(PTM)ent"
  is public on YouTube [P]. Also his jailbreak taxonomy: SPTM bypass =
  "full" jailbreak; KRW+non-native-exec = "quasi". Our register already
  uses equivalent language.
- **rowanwang67/sptm-uat-tlbi-race-analysis** [P]: massive cross-component
  patch-diff lab (b2→b3 DT 3-key diff, SPTM 5-function Dekker insertion,
  AGX firmware AUTDB, iBoot `gpu-iouat` enablement, A15 27.0≡b2 same-code
  proofs; 656/656 verifier). Also ports ADAM's borrowed-root to A15/24A437
  (`dtappserviced`, not `dtdeviceinfod`, on A15). Confirms and extends our
  b3 patch model; their corrected guarded endpoints are ep3/ep7/ep9/ep11 +
  RETYPE (post-TLBI verify) — same set our decode found.
- **Zichao-xu/ADAM main-line progress doc** [P]: Terminus KRW on iPhone Air
  27.0 → sandbox extensions → RemoteCall hijack of `dtdeviceinfod`
  (uid=0, unsandboxed) → root posix_spawn of **Apple platform binaries**
  (verified) — but AMFI still blocks all custom code (Ad Hoc distribution,
  ad-hoc+get-task-allow both EPERM; trustcache injection needs SPTM
  bypass; `ucred` writes fault). Their "remaining roadmap" gate C is
  literally our chain's purpose: an SPTM/TXM bypass for trustcache access.
  Useful negatives for any post-bypass plan: don't hijack launchd (watchdog
  reboot); `/bin/sh` doesn't exist on stock iOS; "root installed system
  service allowed" gate is dead code (`mov w0,#0; ret`).

## 4. Operator-supplied repos (assessed)

- **Ping-2o/lara-f2** [P]: lara toolbox on the ANE **F2 plane-ID** KRW
  (independent of/parallel to Terminus's carrier), 27.0–27.2.1, 843★,
  Ed25519-signed remote offsets DB (41 devices / 701+ builds), data-only.
  v1.1.0 merged the **real Terminus runtime** (GPL-3.0) with socket carrier
  and bulk-session bookkeeping. No SPTM content. Value to us: independent
  confirmation that public KRW on 27.0–27.2.1 is now abundant and
  profile-driven; their 27.3+ note (no LZFSE/decmpfs slide leak → KASLR
  oracle dead) matches our "27.3 kills the chain" boundary.
- **kolbicz/Cyanide-terminus** [P]: Terminus-Beta-5/6-core tweak toolbox,
  480★, exact machine/build profiles (incl. iPhone 17 Pro Max 27.0.1 and
  iPhone Air 27.0.1/27.2.1 confirmed on-device). Explicit: MIE (A19/M5)
  blocks DarkSword but **not** the Terminus ANE primitive. No SPTM content.
- **Mikasa-san/Samae** [P]: carries **upstream Terminus Beta 6 (main
  620b70d)** with 560 exact profiles and 11 sealed HWX templates, plus
  hotd0g/Splork fallback for 27.3+. No SPTM content. Value to us: a public
  mirror of the current upstream Terminus core if we want to diff our
  workspace fork against upstream Beta 6.

None of the three contains or claims an SPTM bypass; all three are
consumers of the same public KRW tier we already run.

## 5. Register deltas

- **F23 (p431 negative) status**: corroborated by three public lines; the
  refault explanation (IOGPU/VM re-establishes backing after TLBI) is now
  the consensus reading of why post-hoc GPU access misses the tracked PA.
- **Realloc-window variant (F4 window)**: upgraded from "untested on
  silicon" to "race with public positive baseline" — stale-translation
  survival is publicly receipted (≥1s plain release; 100–250ms
  `detachBacking`, load-widened); missing piece everywhere is a GPU write
  in flight against a retyped freed PA under device-wide pressure.
- **New tool leads for our Terminus fork**: `detachBacking` trigger,
  MTL4 setAddress raw-read oracle, shared-file leaf spray, 500k-iteration
  burst cap, `kern.memorystatus_level` pressure metric, shared-buffer hit
  signaling. All hardware-receipted by others on 27.0.x T8140/T8150 —
  port candidates, not hypotheses.
- **No new Apple-side information** since the morning corpus; 27.3.1 adds
  nothing.

## 6. Honest boundary

Nothing publicly demonstrates a working 27.x SPTM bypass. The public
frontier (Blu3Jay74, sptm-lab, ADAM, Ping-2o swarm) is bunched at exactly
our position: stale GMMU translations confirmed on hardware, trust-based
retype TLBI confirmed in DT+disasm across SoCs, PT_LANDED reachable under
system pressure — and freed-PA reclaim / in-flight write injection
unachieved by anyone. Our differentiators remain the live TTBAT slot
observability (F20–F22), the ep10/ep11 masked-clear forensics, and the
self-sustaining queue timing machinery from p431.
