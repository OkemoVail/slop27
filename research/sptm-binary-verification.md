# SPTM Binary Verification — GMMU TLB-Invalidation Race (T8150 / iPhone Air, d23ap)

Independent verification of the researcher-reported "GMMU TLB-invalidation race"
(SlGJNF / AzozzALFiras / rowanwang67 claims) against locally decoded firmware:
Apple CDN range-fetches of ZIP members from the 27.0.1 / 27.2b1 / 27.2b3 IPSWs, plus
the locally verified 27.2.1 IPSW. All disassembly below is from our own decoding
(bvx2/LZFSE im4p → arm64e Mach-O), analyzed with capstone 5.0.9 (skipdata=True).

Working corpus: `/tmp/opencode/sptm-corpus/<label>/`
- `sptm.dec` — decoded SPTM image (arm64e)
- `dt.dec` — decoded DeviceTree.d23ap

## 1. Build identification corrections

| Label | SPTM version string | Size |
|---|---|---|
| 27.0.1-24A446 (shipped) | `SPTM-820.0.22\|2026-08-08` | 1,261,600 B |
| 27.2b1-24B5084k | `SPTM-820.40.18\|2026-09-04` | 1,261,646 B |
| 27.2b3-24B5099f | `SPTM-820.40.23\|2026-09-24` | 1,327,136 B |
| 27.2.1-24B156 (shipped) | `SPTM-820.40.24\|2026-10-03` | 1,327,136 B |

- **27.0.1 ≠ b1.** SlGJNF's "27.0.1 is byte-identical to b1" claim is FALSE. 27.0.1
  ships an older branch build (820.0.22). Any 27.0.1-specific analysis must use the
  820.0.22 image. (b1's extra 46 bytes include a small refcnt-ish `strh` block.)
- **b3 ≡ 27.2.1** for the guarded function (see §4): 820.40.24 kept the b3 fix
  intact in `sptm_uat_remove_ctx_id`.

## 2. The vulnerable function, pre-fix (27.0.1, 820.0.22)

`sptm_uat_remove_ctx_id` @ `0xfffffff0270b7ab0` (entry pacibsp; retab @ `…b7ce0`).
Recovered via string anchors (`sptm_uat_remove_ctx_id`, `issue_tlbi_by_asid`,
`uat.c:3604/3623/3628/3705` = mov imm `0xe14/0xe27/0xe2c/0xe79`, matching
SlGJNF's reported line numbers).

Race window (PTE/TTBAT entry cleared → TLBI, with no Dekker/GPU handshake):

```
0x…b7b48  ldr x9, [x8, #0x78]        ; TTBAT entry base
0x…b7b4c  add x9, x9, w20, uxtw #4    ; + ctx_id * 16
0x…b7b50  ldrb w10, [x9]             ; validity check
…
0x…b7b88  str x10, [x9, #8]          ; clear descriptor (PTE store)
0x…b7b90  str x10, [x9]              ; clear descriptor (PTE store)
0x…b7bb0  dsb oshst                   ; store barrier ONLY
0x…b7bd4  ldr x9, [x21, #0x1f8]      ; per-CPU cfg
0x…b7bd8  ldrb w9, [x9, #0x1a0]      ; uat-enforce-gpu-carveout flag
0x…b7bdc  tbz w9, #0 → 0x…b7bfc     ; flag==0 → TLBI-by-ASID path
0x…b7bf0  bl 0x…b7ed0               ; flag!=0 → range-walk+flush helper
0x…b7c08  sys #0, c9, c1, #2, x8    ; TLBI by ASID
0x…b7c0c  dsb oshnxs                  ; completion barrier
…epilogue (no Dekker handshake, no GPU ack, no TLBI verification)
```

Two mutual-exclusion devices only: the state-guard CAS (`casab w10, w9, [x8]` on
per-CPU +0x60 guard, `caslb` pairs) and the ttbat_lock. Nothing stops the GPU from
touching the entry between the `str` and the TLBI.

## 3. What the 27.2 fix adds (b3 ≡ 27.2.1 verified)

`sptm_uat_remove_ctx_id` @ `0xfffffff0270c7acc`–`0x…c7e54` (fixed). The range walker
helper is byte-identical pre/post (b1/b3 `0x…b7ed0`/`0x…c8090`); all growth is the
**Dekker block** inserted after `dsb oshnxs` (i.e., on the fast path where the
context was actually active), entered only when per-CPU **+0x81** flag is set:

```
0x…c7c2c  ldr x9, [x21, #0x208]
0x…c7c30  ldrb w8, [x9, #0x81]       ; verify-gmmu-tlbis-at-sync flag
0x…c7c34  tbz w8, #0 → 0x…c7d88     ; gate OFF → skip whole Dekker block
…        (mask daif, dsb sy, cntvctss_el0 timeout base)
0x…c7c94  ldrb w14, [x13, #0x91]!   ; Dekker gate byte, per-CPU +0x91
0x…c7c98  tbnz → spin (dsb sy; cntvctss; cmp vs base; b.hi timeout panic)
0x…c7ca0  casab w14, w12, [x13]     ; acquire: CAS gate byte 0→1
0x…c7ca4  cmp w14, #0 / b.ne spin
0x…c7cb0  strb w12, [x9, #0x10]     ; my-flag = 1 (x9 = peer state + …)
0x…c7cb4  dmb sy                     ; ← the +24 'dmb sy' barrier site
0x…c7cd4  ldrb w13, [x9, #0x11]     ; peer-flag
0x…c7cdc  ldr w13, [x9, #0x14]     ; turn counter
…       (Dekker turn arbitration; timeout 0x30d40 = 200,000 ns via
         cntvctss_el0/cntfrq — umulh magic 0xd1b71b71_758e2197 implements
         /5000 scaling; spin deadline = cntvct + cntfrq/5000. The unit is
         nanoseconds per the panic string, not ticks. *[CORRECTED
         2026-12-30, fact-check D1: earlier note said "ticks" and "/8".]*)
0x…c7d3c  dmb sy                     ; exit barrier
0x…c7d40  ldrb w10, [x9, #0x648]   ; TLBI-verify enable (gmmu-tlbi-verification)
…       (reads [cfg +0x88] register, shifted by [cfg +0x90] bit; panics if
         TLBI verification bit not observed)
0x…c7d60  dmb sy
0x…c7d64  str w10, [x9, #0x14]     ; turn = 1
0x…c7d6c  strb wzr, [x9, #0x10]   ; release my-flag
0x…c7d70  ldr x9, [x21, #0x208]
0x…c7d74  stlurb wzr, [x9, #0x91] ; release gate byte (store-release)
```

Panic strings in the block: `uat_dekkerlock_lock` (timeout), `uat_sync_outer_tlb_sapt_flush`.

## 4. Why the fix is inert on iPhone Air (d23ap) — DT gating, fully traced

SPTM init parses the SGX node (calls DT property lookup helper at `0x…cda60`).
Property → per-CPU config offset mapping, all resolved from the fixed image:
| DT property | Config offset | Meaning |
|---|---|---|
| `verify-gmmu-tlbis-at-sync` | +0x81 | arms the Dekker block in remove_ctx_id |
| `issue-gmmu-tlbis-at-retype` | +0x80 | arms `ldaddb` issue/remove counters at +0x82 |
| `gmmu-tlbi-verification-reg` | +0x128 | verification MMIO register |
| `gmmu-tlbi-verification-bit` | +0x90 (shift, <0x40) | verification bit position |
| `verify` enable | +0x648 | TLBI-verify enable read in the block |
| `agx-address-space-mgmt-mode` | +0x10 | walker/TLBI path selector (0/1/…) |
| `uat-enforce-gpu-carveout` | +0x1b0 (post) / +0x1a0 (pre) | TLBI-by-ASID vs walker+flush path |
| `uat-vaddr-size` | +0x1b1 | vaddr-size shift for walker AP bits |

d23ap DeviceTree actual values (parsed with `tools/adt_parse.py`, Apple ADT format):

| DT property (node) | 27.0.1 | 27.2b1 | 27.2b3 | 27.2.1 |
|---|---|---|---|---|
| `issue-gmmu-tlbis-at-retype` (sgx) | 1 | 1 | 1 | 1 |
| `verify-gmmu-tlbis-at-sync` (sgx) | — | — | **1** | **— (removed)** |
| `gmmu-tlbi-verification-reg` (sgx) | — | — | **0x48800d878** | **— (removed)** |
| `gmmu-tlbi-verification-bit` (sgx) | — | — | **4** | **— (removed)** |
| `agx-address-space-mgmt-mode` (sgx) | 1 | 1 | 1 | 1 |
| `uat-enforce-gpu-carveout` (defaults) | 0 | 0 | 0 | 0 |
| `uat-vaddr-size` (defaults) | 0x2b | 0x2b | 0x2b | 0x2b |
| `gpu-iouat` | absent | absent | absent | absent |

Conclusions:
- On d23ap the gate byte at +0x81 defaults to **0** (parser explicitly zeroes it on
  missing property: `strb wzr, [x22, #0x81]` at `0x…cc240`), so the fixed
  `remove_ctx_id` takes the `tbz` skip — **the Dekker handshake never runs on
  iPhone Air, in any build, including 27.2.1**. The race window of §2 remains.
- The b3 DT *did* arm it (`verify-gmmu-tlbis-at-sync`=1, verification reg
  0x48800d878 bit 4) — Apple tested the fix on this device during beta 3 — but the
  **final 27.2.1 DT removed the arming property again**. The shipped fix is
  compiled in but not engaged.
- `uat-enforce-gpu-carveout` = **0** (in `/defaults`) ⇒ at the flush site the code
  takes the **TLBI-by-ASID path** (`sys #0, c9, c1, #2, x8`), not the walker+flush
  helper. The flag read at per-CPU +0x1b0 (post) / +0x1a0 (pre) selects the *path*; it is not a
  verification gate. The flag==1 (carveout) path is **not a no-op**: it calls the
  walker helper with `(ctx, 0x1000000000, 0x6000000000, 0)` — a walk over GPU VA
  range 0x1000000000–0x6000000000 (fact-checker observation, consistent with the
  carveout-window characterization in krw-callers.md §3.3).
  security gate and is 0 on this device in every build.
- Missing `gpu-iouat` ⇒ UAT enabled (d23ap is a UAT device).
- `tlbi-flushes-smmu` (2 occurrences per DT) is on `dart-disp0`/`dart-dispgrt` — a
  display DART knob, irrelevant to the UAT/SGX path.

## 5. 27.3 / 27.3.1 (current signed releases) — fix still present, still disarmed

Range-fetched both DTs and SPTM images from the 27.3-24C69 / 27.3.1-24C101 IPSWs:

- Both ship **`SPTM-820.60.12|2026-11-14`** (new branch, same 1,327,136 B size as
  820.40.x) with `uat_dekkerlock_lock` + `verify-gmmu-tlbis-at-sync` strings
  intact — the Dekker code is still compiled in.
- `remove_ctx_id` still reads the **+0x81 gate** near the same site (assert-id
  0x1628 at `0x…c7b38`, `ldrb #0x81` in the entry path) — gate logic unchanged.
- Both DTs (byte-identical to each other) still **lack
  `verify-gmmu-tlbis-at-sync` / verification reg/bit**; sgx node still has
  `issue-gmmu-tlbis-at-retype`=1, `agx-address-space-mgmt-mode`=1;
  `/defaults` still `uat-enforce-gpu-carveout`=0, `uat-vaddr-size`=0x2b.

**Conclusion: as of the current signed 27.3.1 (Dec 2026), the GMMU TLBI race
window in `sptm_uat_remove_ctx_id` remains open on iPhone Air** — the fix is
compiled in but DT-disarmed. The b3 DT arming (`verify-gmmu-tlbis-at-sync`=1,
reg 0x48800d878, bit 4) appears to have been a beta-only test configuration
that never shipped.

## 6. The second TLBI site is `sptm_retype` — SAPT ordering resolved

## 6. The second TLBI site is `sptm_retype` — SAPT ordering resolved

My barrier census found only two TLBI-class `sys` sites in the whole
`__TEXT_EXEC` of the 27.0.1 image: the known one in
`sptm_uat_remove_ctx_id` (`0x…b7c08`) and a second at `0x…fa41c`. Function
identification (walk-back to `pacibsp`, string xrefs) shows `0x…fa41c` sits
inside **`sptm_retype`** (entry `0xfffffff0270f988c`) — it is the inlined
`perform_gmmu_tlbi_if_needed`:

- 27.0.1 shape at the site: `ldaddb` per-SID in-flight counters (per-CPU
  `+0x82`, 32 slots), `dsb oshst`, `sys #0, c9, c1, #2, x8` (TLBI by
  ASID), `dsb oshnxs`, per-SID counter decrement — **same fire-and-forget
  shape as `remove_ctx_id`**: the CPU updates page tables + per-SID
  in-flight counters, issues a PE-side TLBI, and returns with no GPU-side
  acknowledgment.

### 6.1 The counter protocol — and why the pre-fix completion signal is deterministically premature

The per-SID byte pairs at per-CPU `+0x82..+0x103` (27.0.1; shifted to
`+0x92..+0x113` in the post-fix layout — verified `add …, #0x92` at
`0x…c7bb8`/`0x…c7d90` in 27.2.1, same +0x10 shift as the +0x1a0→+0x1b0
carveout flag) are a **request /
completed generation protocol**: byte `+0x82+sid*2` = requests, byte
`+0x82+sid*2+1` = completions (and the global pair at `+0x102/+0x103`).
Verified in 27.0.1:

- `remove_ctx_id`: bumps **request** (`0x…b7bac`, gated by per-CPU +0x80 =
  `issue-gmmu-tlbis-at-retype`, **=1 on d23ap in every build**) → stores →
  TLBI (`0x…b7c08`) → `dsb oshnxs` → bumps **completed**
  (`0x…b7c30`) unconditionally.
- `sptm_retype` **checks the invariant before its own TLBI** (fact-check
  E4, register-traced): at `0x…fa33c` it reads the global completed byte
  (`+0x103`) and compares it (via `cmp w8, w10, uxtb` @ `0x…fa340`) against
  the **FTE+6 halfword's low byte — the per-page request count** (bits 8–13
  of the same halfword carry the SID, bits 14–15 the all-SIDs flags; `w10`
  was loaded `ldrh w10, [x19, #6]` @ `0x…f9acc`). On mismatch it bumps
  **telemetry counter `+0x17f8`** (`0x…fa460`); the per-SID variant at
  `0x…fa3f4/fa3f8` bumps `+0x17f0` (`0x…fa44c`). Important nuance
  (fact-check E9): these mismatch bumps are **telemetry-only — no consumer
  exists anywhere in either image, and the retype is not blocked**. The
  `sys #4` all-range path (`0x…fa354–3c8`) bumps request counters for
  **all 64 SIDs** (offsets `0x82..0x100` step 2, verified arithmetic) plus
  the global request (`+0x102` @ `0x…fa380`), TLBIs, then bumps all
  completed counters (`0x83..0x103` — 65 slots).
- **Consumer (fact-check E5, decisive for exploitability)**: the function
  at `0x…b89a4` — the frame-release path (references `frame_release`
  @ `0xfffffff027012b85` and `release_uat_state_object` @ `0x…009c45`) —
  reads the global pair (`ldrh w15, [x15, #0x102]` @ `0x…b8ac8`), compares
  the request low byte vs. the completed high byte (`cmp w16, w15, lsr #8` @
  `0x…b8ad8`), and **gates a CAS rewrite of the TTBAT descriptor halfword
  (`[x0,#6]`, CAS @ `0x…b8b44`) on the match**: match → descriptor
  re-armed as observed/released with value
  `0x4000|count<<8|completed-low-byte` (keeps per-page count and SID
  fields); mismatch → `0xffff8000|request<<8` ("wait") state.
  *[CORRECTED 2026-12-30, fact-check C1: earlier revision gave
  `0x4000|sid<<8` / `0xffffff00` — wrong values; the counter-match gate
  is the load-bearing part and is unchanged.]* Consumers of the
  rewritten halfword include the io-filter range checker
  (`0x…dfc8c`/`0x…dfdec`), the window walker (`0x…e80b4`), the gate at
  `0x…ecaa4`, and retype's invariant check (`0x…f9acc`) — the rewrite
  feeds real PA-window logic (C1's safety-relevance answer). **The prematurely-published completed counter therefore feeds a
  real safety decision — the reuse/rewrite of a TTBAT descriptor slot —
  not merely telemetry.** Retype's own mismatch response, by contrast,
  is telemetry-only (fact-check E9: the violation counters `+0x17f0/+0x17f8`
  etc. are bump-only with **no consumer anywhere in either image**; the
  retype invariant check at `0x…fa33c` compares the FTE+6 request-count
  byte against the completed counter and on mismatch only bumps telemetry —
  it does not block the retype).

So the counter pair is SPTM's own "is it safe to proceed against the GPU"
oracle — and `remove_ctx_id` bumps the **completed** side after only a bare
`dsb oshnxs`, an NXS-domain (non-synchronizing) `dsb` that does not cover the
GMMU engine. **The completion signal is emitted prematurely on every single
invocation of the pre-fix function** — this is not a rare interleaving but a
structurally broken synchronization protocol. Its load-bearing consumer is
the **frame-release path** (`0x…b89a4`), which gates its CAS rewrite of the
TTBAT descriptor (slot reuse) on request==completed (fact-check E5) — the
oracle that decides when a descriptor slot may be recycled is fed "done"
before the GPU has actually finished. `sptm_retype`'s own counter check, by
contrast, is telemetry-only on mismatch (E4/E9) and does not block the
retype. The 27.2 fix's armed path, by
contrast, bumps the same completed counter only *after* the Dekker
handshake and the MMIO verification read — the fix's semantics are exactly
"don't signal completion until it is real," which is Apple's own confirmation
that the bare-`dsb` signal was insufficient (corroborating Ping-2o's
`52_sptm_hw_semantics.md` CONFIRMED-grade finding on t8140 that the TLBI
forms are NXS and no completion poll exists pre-fix).

**Determinism consequence**: the exploitable ordering (descriptor cleared +
premature "completed" published, while the GMMU still holds/has in flight
the old translation) occurs on **every** pre-fix `remove_ctx_id` call that
takes the TLBI path. The chance-based component reduces to (a) GMMU drain
latency vs. the attacker's chosen delay before the retype/reallocation —
attacker-influenceable and indefinitely retryable — and (b) the
fill-vs-invalidate ordering property (Ping-2o K6, device-INCONCLUSIVE),
which is a hardware constant, not a per-attempt coin flip: whichever way
that bit is fixed on T8150, it is the same every attempt.
- 27.2.1 got the **same fix family** at this site: `ldrb [x8, #0x81]` gate +
  `tbz` at `0x…10b518`, then the full Dekker block (`cntvctss_el0` timeout
  with `cntfrq_el0`-derived ns budget, `dsb sy` pairs, CAS). New panic
  strings appear in the 27.2.1 `sptm_retype`: **"UAT Dekker lock acquisition
  timed out after %llu ns (spun for %llu cycles)"**, **"Failed to verify
  TLBI"**, and a new violation string `VIOLATION_UAT_ILLEGAL_MAP_FOUND_OCCUPIED_PTE`.
- **SAPT ordering (pre-fix, 27.0.1):** the actual SAPT mutation is inline
  in `sptm_retype` at `0x…f9dbc–0x…f9e48`: a permission-class callback
  (`blraa`), a PAI-table read (base `+0x198`), and a `casb` loop updating
  2-bit permission fields, followed at `0x…f9e4c–f9e70` by an
  `ldapr`/`tbz`-gated pair of Apple-proprietary encodings (`0x00201328` @
  `0x…f9e64`, `0x00201401` @ `0x…f9e6c` — undecodable by capstone,
  plausibly the SAPT sync broadcast) and `dsb oshnxs`. This block is
  straight-line code reached **before** the counter bumps (`0x…fa354+`) and
  both TLBI sites (`0x…fa38c`, `0x…fa41c`); no SAPT code exists between
  any request bump and its TLBI. *(Evidence corrected by adversarial
  fact-check round 2: the earlier citation — `sapt_*` string xrefs at
  `0x…fa258`/`0x…fa2e8` — was WRONG; those sites feed
  `0xfffffff0271050dc`, which is a **fatal panic formatter, not a logger**
  (its callee `0x…104db4` ends in `wfe; b .-4`, never returns), so they are
  error paths, not ordering evidence. The 27.2.1 verification routine's own
  name — `uat_sync_outer_tlb_sapt_flush` — corroborates the joint
  TLB+SAPT-sync semantics.)* Within `sptm_retype`, **SAPT is updated and
  synchronized *before* the GMMU TLBI**. `remove_ctx_id` contains **no SAPT
  mutation at all** (verified by full callee walk, fact-check E7: only
  per-CPU reads, TLBI-class `c9,c1`/`c9,c5` broadcasts in the flush helper,
  panic formatters — no PAI-table access, no `casb`, no permission writes).

Exploitation consequences (recorded here because they reframe §7 of the
jailbreak-chain doc):

1. AzozzALFiras's 0/64 is now explained at the instruction level: their
   device test raced the *retype* path, where SAPT revocation happens before
   the TLBI — a stale GPU access in that window passes the TLB but fails
   SAPT (`AccessRevoked`), exactly as observed.
2. The SAPT-permissive interval is therefore **ctx-teardown → retype**: in
   `remove_ctx_id`, SPTM clears the TTBAT descriptor and TLBIs with no SAPT
   change; SAPT permissions for the frame are only altered later, when a
   retype of that physical memory occurs. A stale GPU translation surviving
   the ctx-teardown TLBI is *not* blocked by SAPT until the retype catches
   up.
3. Same-type (GPU→GPU) frame transitions in `sptm_retype` — retyping a
   frame from one GPU type to another — may not cross a SAPT permission
   boundary at all (the PAI-CAS block runs before the TLBI on every retype,
   but whether same-type transitions actually *change* SAPT bits — vs.
   rewriting identical permissions — is unverified).

## 7. DART-side race surface is compiled into T8150

String census: the `t8110dart` dispatch code with the full violation family
(`VIOLATION_T8110_DART_RACE`, `VIOLATION_T8110_DART_SID_RACE`,
`VIOLATION_T8110_DART_UNGANG_GAPF_RACE`, `DART_INVALID_RETYPE_*`) is present
in **all three T8150 builds checked (27.0.1, 27.2.1, 27.3.1)**. DART clients
do not traverse SAPT's GPU-specific lookup the way GMMU clients do, so a
DART-side retype/TLBI analogue, if reachable and racy, would not face the
same wall. Whether a DART retype path is actually *drivable* on T8150 (which
DART instances are live, can an attacker cause a DART retype of a chosen
range) is open — the violation strings prove SPTM validates retype args,
not that anyone can drive them. Also open: whether the T8110-dispatch
DART TLBI path has the same clear→TLBI-no-handshake shape (the `t8110dart`
code may use `tlbi`-class instructions not in my census filter — my filter
looked for `sys c9,c1,#2` and `sys c8,c7`; the t8110dart dispatch is table 3
and needs separate disassembly).

## 8. Unresolved / next steps

- Window width measurement: pre-fix, between the descriptor `str` pair and the
  TLBI there are only the `dsb oshst`, the +0x1a0 flag load, and the branch — on
  d23ap (carveout=0) the direct TLBI-by-ASID path is taken. The window is wide in
  instruction count, but actual exposure depends on GPU-side timing
  (AzozzALFiras: 93.75% trigger, 0/64 stale — now *explained* by §6: their test
  raced the retype path, where SAPT is revoked before the TLBI).
- ~~second TLBI site identification~~ → **resolved: it is `sptm_retype`'s
  inlined `perform_gmmu_tlbi_if_needed`, fixed with the same Dekker family in
  27.2.1** (§6).
- Kernelcache comparison (27.0.1 vs 27.2.1) for the AGXDeviceUserClient
  reachability dispute (SlGJNF vs rowanwang67) still pending; local 27.2.1
  kernelcache on hand (sha256 8bb39391…), 27.0.1/b1/b3 kernelcaches can be
  range-fetched.
- RTK firmware Dekker peer (armfw_g18p): both im4ps for 27.2.1 are on hand; 27.0.1
  counterparts can be range-fetched to check whether the GPU-side peer of the
  handshake exists pre-fix.
- ~~check whether 27.3/27.3.1 (signed) re-arm the fix~~ → **checked: still
  disarmed** (§5).
- The SAPT-ordering hypothesis in the jailbreak-chain doc (§5 candidate 1) is now
  **materially narrowed by §6**: within retype, SAPT precedes the TLBI, so no
  SAPT-lag window exists *inside* retype. The remaining SAPT-permissive interval
  is ctx-teardown → retype. Whether an attacker can hold a stale translation
  across that interval (i.e., whether the ctx-teardown TLBI is complete before
  the retype begins) is now the concrete open question — answerable statically
  by checking whether `remove_ctx_id` and `sptm_retype` run under a shared lock.
- Verify the `+0x81` default-init path in 820.60.12 matches b3 (only the *read*
  site was confirmed in 27.3.1).
