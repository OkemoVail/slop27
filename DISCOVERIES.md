# DISCOVERIES — novel findings from this research session

Date: 2026-12-30. Target: iPhone Air (iPhone18,4 / d23ap / T8150 / A19 Pro),
iOS 27.0.1. Method: CDN range-fetch + LZFSE decode + capstone disassembly of
SPTM/DeviceTree/kernelcache; three adversarial fact-check rounds.

These are the findings **not present in any public source we retrieved** —
the session's original contributions on top of the public corpus
(SlGJNF, Ping-2o, AzozzALFiras, rowanwang67, opa334, Terminus). Full detail
and addresses: [`research/sptm-master-findings-and-exploitation.md`](research/sptm-master-findings-and-exploitation.md).

**Nothing below has been demonstrated on hardware — these are
instruction-level facts about shipped code, and testable predictions about
silicon.**

---

## 1. The completion signal is deterministically premature — the race is not
chance-based

Pre-fix `sptm_uat_remove_ctx_id` (27.0.1, `0xfffffff0270b7ab0`) maintains a
**request/completed generation-counter pair per SID** (per-CPU
`+0x82+sid*2` / `+0x82+sid*2+1`, global at `+0x102/+0x103`) — SPTM's own
"is the GPU done" oracle. We found that:

- the **completed** counter is bumped (`ldaddb` @ `0x…b7c30`)
  unconditionally after only a bare `dsb oshnxs` — a non-synchronizing
  NXS-domain barrier that cannot observe the GMMU engine — with **no MMIO
  read, poll, or GPU acknowledgment anywhere in between**;
- therefore the oracle is fed "done" **on every single invocation, before the
  GMMU has finished** — a structurally broken synchronization protocol, not a
  rare interleaving;
- Apple's 27.2 fix confirms the reading from the other side: its armed path
  bumps the same counter **only after** a Dekker handshake + GPU-MMIO
  verification of TLBI completion — the fix's semantics are literally "stop
  publishing a premature completion signal."

Consequence: the exploitable state (descriptor cleared + false "done"
published + GMMU translation stale/in flight) occurs deterministically. The
residual chance elements reduce to GMMU drain latency vs. an attacker-chosen
delay (both race sides attacker-driven, indefinitely retryable) and one
hardware constant (fill-vs-invalidate ordering) that can only make the chain
always-work or never-work — never flaky. **The decisive experiment is a delay
scan, not a lottery.**

## 2. The frame-release consumer acts on the false signal

The counter pair's load-bearing consumer is the frame-release path
(`0x…b89a4`, refs `frame_release`/`release_uat_state_object`): it **gates its
CAS rewrite of the TTBAT descriptor halfword (`[x0,#6]`, CAS @ `0x…b8b44`)
on request==completed** — i.e., the prematurely-published "done" decides when
a descriptor slot may be **recycled**. The false oracle feeds a real safety
decision, not merely telemetry. (Retype's own counter check, by contrast,
only bumps telemetry on mismatch and does not block.)

## 3. SAPT ordering resolved — and the public device test was racing the
wrong path

Inside `sptm_retype` (entry `0xfffffff0270f988c`), the actual SAPT mutation
is an **inline PAI-CAS block** (`0x…f9dbc–0x…f9e48`: permission-class
callback, PAI-table read at base `+0x198`, `casb` loop over 2-bit permission
fields, then Apple-proprietary sync encodings at `0x…f9e64`/`0x…f9e6c`) —
straight-line code reached **before** both GMMU TLBI sites. Therefore:

- **within retype there is no SAPT-lag window** — a stale GPU access there
  passes the TLB but fails SAPT, which explains, at the instruction level,
  the only on-device data point in existence (AzozzALFiras, A18 Pro: race
  triggered 93.75%, but **0/64** stale accesses — all `AccessRevoked`):
  **their test raced the retype path, where SAPT was already revoked**;
- `sptm_uat_remove_ctx_id` contains **no SAPT mutation at all** (full callee
  walk: only TLBI-class broadcasts, no PAI access, no `casb`);
- hence **the SAPT-permissive interval is ctx-teardown → next-retype**: a
  stale GPU translation surviving the ctx-teardown TLBI faces no SAPT wall
  until/unless the underlying frames are retyped — for frames that stay
  GPU-typed, possibly **never**.

This relocates the entire exploitation question and corrects the public
test's trigger placement. (Evidence chain corrected during fact-checking:
the `sapt_*` string xrefs first cited are fatal panic-formatter sites, not
log sites — the PAI-CAS block is the real evidence.)

## 4. The second TLBI site identified and its fix traced

A whole-`__TEXT_EXEC` barrier census found exactly two TLBI-class `sys`
sites in 27.0.1: the known `remove_ctx_id` site and one at `0x…fa41c` —
which we identified as **`sptm_retype`'s inlined
`perform_gmmu_tlbi_if_needed`**, same fire-and-forget shape pre-fix, fixed
in 27.2.1 with the same Dekker family (verification clone at `0x…10b804`,
new panics `"Failed to verify TLBI"`,
`VIOLATION_UAT_ILLEGAL_MAP_FOUND_OCCUPIED_PTE`). Also recorded the
Apple-proprietary `sys c9,c1` encodings: `sys #0,c9,c1,#2` (raw 0xd5089148)
= TLBI-by-ASID at both race sites; `sys #4,c9,c1,#4` (raw 0xd50c919f) =
retype's all-range flush.

## 5. The fix is DT-disarmed on iPhone Air — in every build, including
current signed 27.3.1

Instruction-level DT-gating proof: the fixed code's gate flag (per-CPU
`+0x81`, DT property `verify-gmmu-tlbis-at-sync`) is **explicitly zeroed by
the DT parser on missing property** (`strb wzr, [x22, #0x81]` @
`0x…cc240`), and the property exists **only in 27.2b3** (beta) — removed
again in final 27.2.1, absent in 27.3/27.3.1 (`SPTM-820.60.12` still carries
the entire Dekker block, disarmed). **The race window is open on iPhone Air
as of the current signed release.** (Also verified: the fix's spin timeout
is 200,000 ticks exactly — refuting a public 15,680 mis-decode.)

## 6. Userland→SPTM surface established (presence verified; app-openability open)

From the range-fetched, decoded 27.0.1 `kernelcache.release.d23`:

- **The full teardown chain is compiled in**: the queue/resource selector
  surface, `AGXSecureGart::unmapFromThisGart`, and
  `IOUnifiedAddressTranslator` ("IOUAT") with
  `removeClientContextID`/`prepareFWUnmap`/`taskDied` export symbols plus
  the `UAT_PPL_IOCTL_*` plumbing to SPTM ep0–ep13 — this refutes the
  public "no reachable surface" claim on presence grounds.
- `IOUnifiedAddressTranslator::taskDied` gives a fork-and-kill kernel-side
  teardown trigger.
- **`AGXDeviceUserClient` is sandbox-visible by name in six compiled-in
  seatbelt profiles — all Apple-internal** (xctest host, obliterator,
  internal test apps, IMTransferAgent). It is **absent from the ordinary
  app-tier `container` profile**, which instead entitlement-gates
  user-client opens (`com.apple.security.iokit-user-client-class`). The
  allow/deny direction of the entries is not statically determinable, so
  **whether an unentitled app can open the class is [OPEN]** — an
  on-device question. *[CORRECTED 2026-12-30, fact-check R2: an earlier
  revision of this section claimed the class was "allow-listed in
  app-tier profiles … designed to be opened by app processes" — that was
  an overreach; see `research/round3-factcheck-report.md`.]*

## 7. Public-record corrections

- 27.0.1 ships **`SPTM-820.0.22`**, not the researcher-compared 27.2b1 image
  (`820.40.18`) — "27.0.1 is byte-identical to b1" is false (the guarded
  function's unprotected shape is nonetheless identical).
- T8150 is **A19 Pro**; corpus files calling it A18 Pro were corrected.
- DART-side race surface (`t8110dart`, `VIOLATION_T8110_DART_*` family) is
  compiled into all T8150 builds — a SAPT-free fallback lead.

**Everything through §7 was derived statically** (disassembly +
fact-checking). **§8 records the later on-device phase** (live iPhone
Air, 27.0.1, Terminus KRW): tagged [VERIFIED-on-device] where
receipted.

---

## 8. On-device experiments (live iPhone Air, 27.0.1, Terminus KRW) —
2026-12-30

The research moved from static decode to hardware receipts, using the
Terminus KRW primitive (public, ANE plane-ID OOB) and live TTBAT reads
via the IOUAT init globals (§F20). Results, newest first:

- **p431 — in-flight stale-translation attempt: verified negative
  (F23).** Victim SIGKILLed with ~10.3k pending GPU marker dispatches
  (self-sustaining queue, drain-receipted); a fresh claimer ctx live 9s
  post-death swept 576MB × 3 rounds of recycled pages: **zero foreign
  markers**, claimer control live. The dead ctx's queued GPU writes do
  NOT land on pages recycled to a new ctx in the ep11 → free → recycle
  → ep10 window. The **realloc-window variant (live ctx, free+realloc,
  no death) is now the critical-path item**.
- **p429/p430 — the full ctx lifecycle bracket (F21/F22).** App-level
  Metal *does* drive ep10 (slot 8 SET within ~40ms of first Metal use)
  and ep11 at task death (freed, root residue preserved by the masked
  clear `0x00000000FFFFFFFE`; `state->context_id` reset to 0xFFFF by
  ep11 itself). Refutes F17's strong form; corrects the earlier
  "plain str pair" reading.
- **p428 — live TTBAT cartography (F20).** With the runtime sysctls dead
  (ENOENT, F18), the IOUAT-init globals give direct KRW reads of TTBAT:
  9 valid ctx slots live on a stock device, ep10 §3 descriptor encoding
  confirmed in silicon.
- **p427 — compact UAT_UNMAP cartography: self-verified negative** —
  the plain-launch path leaves no observable window there.
- **p434 run 6 — panic adjudicated (F27)**: the 18:07:31 `Kernel tag
  check fault` panic was the KRW bulk walk reading the ANE control
  slot's PT root in an untagged form under pressure (tag 0xe → 0xf read
  corruption; the tag-0 gate doesn't cover 0xf) and retargeting the
  window at it — the kernel's hardware tag check then faulted on the
  fill memcpy. **Not the retype race landing**; the victim witnessed
  clean on every completed scan, and the ANE transport itself degrades
  at this pressure ("no memory (transient)", 22s fill latency). memlvl
  26 is the deepest pressure receipted all session — the band is
  reachable, but the witness tooling must be armed before churn and
  gated against tag-0xf corruption to survive it.

**The one-line state**: the SPTM-side race is deterministic and the
trigger surface is receipted live (ep10/ep11 driven by an ordinary app);
the first stale-write variant (in-flight, cross-ctx) is now
hardware-refuted, and the remaining question is the realloc-window
variant inside one live ctx — the original F4 premature-completed
window, still untested on silicon.
