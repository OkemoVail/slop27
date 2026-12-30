# G18P RTK Resume-Path Census — Rocket-Template Transfer Check

**Status**: static analysis, our own decode of `rtk.im4p` (a.k.a. `armfw_g18p.im4p`)
27.0.1-24A446, all three personalities (a000/b000/a010). Date: 2026-12-30.
Answers meeting-notes §8 item 8 (A6's brief). No device contact, no exploit code.

**Headline**: the exact Rocket primitive (unvalidated TTBR restore from
hibernation context) is **DEAD-K1** on G18P — the hardened 17.4b4 shape is
present: hibernate *saves* TTBR0/TTBR1/TCR/MAIR/SCTLR into the context but
resume **never restores them**; TTBR1 is re-derived from the kernel-patched
image constant `__rtk_patch__page_table_base`+8. **But** the resume path
restores *execution* state — GPRs x0–x30, SP, SPSR_EL1, FPCR/FPSR, all 32 FP
registers, CPACR, TPIDRRO_EL0, and **all five PAC key pairs** (apIA/apIB/
apDA/apDB/apGA) — **unvalidated** from a hibernation-context buffer whose
address is a **kernel-supplied runtime value** (`_arm_hb_context_addr[cpu]`,
set via µPPL dispatch case 1), and returns to a **saved, unvalidated x30**.
There is **no re-entrancy guard** on the resume path, and the resume/wake
magic flags (`0xcafe4b0b` / `0xbaadf1ac`) are **settable by kernel-invoked
µPPL calls** (cases 9/10) at any time. That is a live Rocket-*shaped* seam —
the trust moved from translation registers to execution state + driver-
controlled trigger, exactly the "new trust relationship" the brief predicted.

**[CORRECTED 2026-12-30 late-wave — the "kernel-supplied via case 1" premise
is REFUTED at the instruction level; see §8.** The slots `0x90718`/`0x90720`
are written by exactly one function in all three personalities:
`__arm_arch_hibernate_uat` itself (`0x1278`/`0x1284`), storing its own
arguments. Case 1 is a descriptor/permission encoder and never touches the
slots. The slots therefore hold **whatever addresses the firmware's own
hibernate caller passed** — statically the image-internal templates
(`[0x904f8]` → `__hb_context`, `[0x90708]` → `0x90500`) — so the seam's
writability question collapses into the same **K1 image-writability**
question as the `__rtk_patch_*` stubs, not into a µPPL-arg question. The
unvalidated execution-state restore itself is unchanged and stands.]

---

## 1. The resume/wake inventory (what the symbol table gives)

The 168-symbol LC_SYMTAB contains the full hibernation machinery (all three
personalities carry identical symbols; identical bytes in the hibernate/
resume cluster — only the boot trampoline differs, 22 bytes of table-shape
constants):

| Symbol | VA | Role |
|---|---|---|
| `__arm_arch_hibernate_uat` | `0xfffffc0000001260` | save state to context (the Rocket-era name, **same function name as the CVE-2024-23296 site**) |
| `__arm_arch_resume_uat` | `0xfffffc00000013d8` | restore state on wake |
| `__hb_context` / `_arm_hb_context` | `0x90390` / `0x904f8` | context templates in `__DATA` |
| `_arm_hb_wake_count` / `_arm_hb_sleep_count` | `0x90710` / `0x90714` | per-CPU counters |
| `_arm_hb_context_addr` / `_arm_fp_context_addr` | `0x90718` / `0x90720` | **per-CPU slots holding the context-buffer addresses** |
| `_arm_resume_flag` | `0x50458` | per-CPU 8-byte magic array (`_arm_resume_flag[cpu]`) |
| `__rtk_patch__page_table_base` | `0x49db9` (stub, value at +8) | **the TTBR1 source resume trusts** |
| `__rtk_patch_uat_gptbat_base/size`, `__rtk_patch_uat_ppl_shared_base/l2_phys` | `0x49e1b`–`0x49e4b` | GPTBAT/UAT-shared constants (load-time patched) |
| `__rtk_uppl_client_dispatch` | `0x58000` (data ptr) | 12-case µPPL client service (the kernel's control channel into this machinery) |
| `__rtk_arch_wait_for_interrupt_retention` | `0x299c` | idle-with-retention WFI (A19 has retention — see §6) |

## 2. The wake flow end-to-end

**Entry.** ASC reset → va `0x0` (`b 0x294`) → EL3→EL1 drop → trampoline head
(0x294–0x400) → flag check at `0x414`:

```
0x414: adrp/add x0, _arm_resume_flag[cpu]        (0x50458 + cpu*8)
0x424: bl   0x94c                                  (data-bias read helper)
0x42c: ldr  x1, =0xbaadf1ac
0x430: cmp  x3, x1 ; b.eq 0x9c8                   → __rtk_unexpected_reset (spin-panic)
0x438: ldr  x4, =0xcafe4b0b
0x43c: cmp  x3, x4 ; mov x0,#1 ; b.eq 0x454       → x24 = 1  (RESUME path; flag NOT cleared)
0x448: mov  x0, x2 ; bl 0x95c                      (store helper: flag = 0 — COLD path clears)
0x454: mov  x24, x0
```

So the three states: `0xbaadf1ac` on reset = **panic** ("hibernate was armed
but never completed"); `0xcafe4b0b` = resume, **flag persists** (not cleared
on the resume path); anything else = cold boot, flag zeroed.

**Page-table build (both paths).** 0x458–0x6d8: reads patch stubs
(`__rtk_patch__page_table_base`+8 via the big-endian load helper `0x98c` —
same helper resume reuses), builds the GPTBAT, sets `TTBR0_EL1` or
`TTBR1_EL1` at 0x5c0/0x5c8 (`msr 0xd5182002`/`0xd5182022`), `vbar_el1` =
image base, enables the MMU, `tlbi alle3`.

**Resume dispatch.** 0x530–0x564: `x24 == 0` → cold path (0x570). Else:
BE-load `__rtk_patch__page_table_base`+8 → `x16`; **if zero → spin at 0x568**
(the only "validation" — a null check on the TTBR1 constant); set
`x30 = 0xa88` (fallback, itself a spin loop), `x2 = &__arm_arch_resume_uat`,
`x0/x1 = hb/fp context addrs from _arm_hb_context_addr[cpu]`, `br x2`.

**Secondary entry (double-resume shape).** EL1 vector slot at va `0x200` =
`b 0xa68`:

```
0xa68: cmp x24, #1 ; b.eq 0xa7c
0xa70: cmp x3, #0xafe ; b.eq 0x704     (cold continuation)
0xa78: b 0xa88                          (spin)
0xa7c: adr x1, 0xa88 ; mov x30, x1
0xa84: b __arm_arch_resume_uat          ← SECOND resume entry, re-checks only x24
```

No in-progress flag, no state machine, no "resume already completed" bit.
After a successful resume the magic flag *remains* `0xcafe4b0b`, so any
subsequent ASC reset re-enters the resume path with whatever the context
buffer now holds.

## 3. The save/restore census — the CVE-2024-23296 question

`__arm_arch_hibernate_uat` (0x1260) saves, in order: FPCR/FPSR + q0–q31,
GPRs x8–x30 (via sp), sp frame, sctlr_el1+actlr_el1, cpacr_el1, **tcr_el1 +
mair_el1**, **ttbr0_el1 + ttbr1_el1**, vbar_el1, **apiakeylo/hi, apibkeylo/hi,
apdakeylo/hi, apdbkeylo/hi, apgakeylo/hi** — i.e. the Rocket-era save list,
unchanged (0x1350–0x13c0).

`__arm_arch_resume_uat` (0x13d8) restores:

| State | Restored from context? | Validation |
|---|---|---|
| apGA, apDB, apDA, apIB, apIA keys (lo+hi) | **YES** (0x1410–0x1448) | none |
| cpacr_el1 | YES (0x1450) | none |
| **ttbr1_el1** | **NO** — re-derived: BE-load of `__rtk_patch__page_table_base`+8 (0x1460–0x1470), same value the boot trampoline installed | null-check only (upstream at 0x568) |
| **ttbr0_el1** | **NO** — never touched by resume; stays at the boot value | n/a |
| tcr_el1 / mair_el1 / sctlr_el1 | NO — sctlr re-read from current reg + image literal `0xc8883005` ORR/BIC (0x14c4–0x14d8) | none |
| vbar_el1 | NO — image constant (0x1474) | none |
| FPCR/FPSR + q0–q31 | YES (0x1508–0x1550) | none |
| TPIDRRO_EL0, SPs, SPSR_EL1 | YES (0x1554–0x15a4) | none |
| GPRs x8–x30 incl. **return PC (x30)** | YES (0x155c–0x15a8), then `mov x0,#0; ret` — **returns to the saved x30** | none |

**[VERIFIED-disasm]**: translation registers are saved but never restored —
the hardened shape. The only translation-relevant trust on wake is the
`__rtk_patch__page_table_base`+8 constant (§4) and the already-installed boot
tables. **The exact Rocket primitive is dead.**

**[VERIFIED-disasm]**: everything *execution*-relevant is restored raw from
the context buffer — including the four instruction-authorization keys and
the return PC — with no PAC, no range check, no known-good comparison, no
checksum. The context-buffer address itself comes from
`_arm_hb_context_addr[cpu]` (0x90718), a per-CPU slot written by **µPPL
dispatch case 1** (0x41d7c → `0x446d4` → `0x4166c` per-CPU slot setter) from
a **kernel-supplied argument**. That is the new unvalidated trust edge.

## 4. The µPPL client dispatch — the kernel's control channel (census item c)

`__rtk_uppl_client_dispatch` handler at 0x41cfc, entered via GXF
(`mrs s3_6_c15_c10_5` gate), 12 cases via jump table @0x422cc (decoded,
entries relative to 0x41d70). Relevant cases:

- **case 1** (0x41d7c): validate-then-set the per-CPU context/fp buffer
  addresses (helper 0x446d4 → 0x4166c; sub-dispatch on the second byte of
  the first arg, 0x8/0x10/0x20/0x40/0x80-size classes). **Kernel-supplied
  addresses land in 0x90718/0x90720 and are trusted on every wake.**
  **[CORRECTED 2026-12-30 late-wave: REFUTED — see §8. Case 1 never writes
  0x90718/0x90720. The `0x4166c` "slot setter" is a descriptor/permission
  encoder (builds a table-descriptor value with bits 55+ / 48+ attributes and
  low-word `0x401`; the entire `0x4166c..0x4183c` block contains zero
  stores); case 1 merely returns `(descriptor, status)` to the caller.]**
- **case 4** (0x41f0c) **[NEW — decoded late-wave, see §8]**: generic
  vtable invoker. `x9 = [__rtk_uppl_client_dispatch]` (0x58000), sign-bit
  check on both selector and table pointer, `x8 = [x9 + idx*8]`, null-check,
  then `ldp x0..x3` (4 kernel-supplied args from the request block) and
  `blraaz x8`. **The table pointer is statically null and never written
  in-image — an AP-loader-baked runtime call table, the same class as the
  `__rtk_patch_*` stubs.** If the loader populates it, case 4 is an
  arbitrary-call primitive with 4 kernel-chosen args into whatever function
  the table holds.
- **case 9** (0x41f94): `_arm_resume_flag[cpu] = 0xcafe4b0b` — **arms the
  resume path** (next ASC reset restores from the context buffer).
- **case 10** (0x41d9c): `_arm_resume_flag[cpu] = 0xbaadf1ac` — arms the
  "unexpected reset = panic" state.
- **case 6** (0x41eb4): the GPTBAT/UAT-shared export — reads
  `__rtk_patch_uat_ppl_shared_l2_phys`+8 (x20) and **range-checks it**
  (`tst x20, #-0x7ffffffff001; b.ne → brk #1` at 0x41ee4–0x41ee8) before
  building the `0x0020…04cb`-tagged descriptor. This is the one place the
  UAT-shared constants get any validation at all.

**Load-time constants** (Rocket's data_bias seam): the `__rtk_patch_*` stubs
are 4-byte tag + 8-byte value slots in firmware `__TEXT`; the values are
baked by the AP-side loader before the image is uploaded (rtk-gmmu-decode §1).
At runtime the firmware re-reads them on every wake (`__rtk_patch__page_table_base`
via the BE helper). Whether KRW (AP kernel) can reach the image pages at
runtime is the K1 residual question (§7 verdict).

## 5. Census item d — re-entrancy / double-resume

- Resume path has **no in-progress flag, no lock, no state machine**. The only
  state is `_arm_resume_flag[cpu]`, which resume does not clear.
- The `0x200` vector entry re-checks only `x24` (the trampoline's
  flag==0xcafe4b0b latch) and re-enters `__arm_arch_resume_uat`.
- Cases 9/10 are kernel-invocable at any time → **the trigger is
  attacker-arrangeable without natural GPU sleep**: arm case-9, then any ASC
  reset (driver-initiated GPU reset/crash path) walks the resume path with
  whatever the context buffer holds. Double-resume is structurally available
  (flag persists after first resume).
- Contrast with the A13/Rocket trigger (screen-off = power loss): G18P idle
  uses `__rtk_arch_wait_for_interrupt_retention` (0x299c) — a WFI with a
  midr-gated (`0x610f00e0` = T8100-family check; **untested-branch on A19**)
  retention workaround that rewrites TTBR0 to itself and toggles
  `s3_0_c15_c10_0` — i.e. idle is retention, not power loss, on this class.
  Natural hibernation likely needs the full power-collapse path; but the
  µPPL case-9 arm + forced-reset trigger doesn't care. Whether an
  attacker-app can cause an ASC reset through the driver is [OPEN]
  (driver-side, needs the AGXFamily reset-path census).

## 6. Bonus items

**Fender MMIO on wake**: the resume path contains **zero MMIO stores** — it
is pure register restore + two image-constant loads. The only sysreg writes
are the PAC/cpacr/ttbr1/vbar/sctlr set above. Post-resume, the interrupt
dispatcher's power-state-change branch (0x2d6e0–0x2d730) compares
`_arm_hb_wake_count` against a cached copy and, on mismatch, conditionally
writes `s3_5_c15_c6_0` (0x2d834, gated on `s3_5_c15_c1_6` bit 0x23 — an
Apple-private power/config reg, not a Fender GMMU-front-end reg). **No
wake-path MMIO flushes/refills GMMU state.** (Consistent with F15: no GMMU
invalidation encodings exist anywhere in the firmware.)

**"UMA FW id state has bad context ID"**: string @ va 0x4ab41, 7 xrefs —
**all in the ctx-manage/teardown neighborhood** (0x1da9c, 0x1e244, 0x1e4bc,
0x1ec18, 0x1f0dc, 0x1f3dc, 0x1f8a0), zero in the resume cluster. **No
context-ID validation exists on the wake path.** (A1's candidate #1 — the
ownership-check hunt — should note the assert is claim/teardown-side only.)

**Cross-personality**: hibernate+resume cluster byte-identical in all three
images; only 22 bytes differ anywhere in 0x0–0x1800 (vector-table shape
constants at 0x214–0x223, GPTBAT window size at 0x795, bootstrap entry at
0x8a5, and one literal at 0x9c4) — a000 (4 TB GPTBAT, 0xb50-window) vs
b000/a010 (different window layout). Same trust structure everywhere.

## 7. VERDICT

1. **Resume-path shape: hybrid.** Translation registers: **constant-rederive**
   (TTBR1 from `__rtk_patch__page_table_base`+8; TTBR0/TCR/MAIR/SCTLR untouched
   or re-derived; hibernate saves them, resume discards them — cites: save
   list 0x1350–0x13c0, TTBR1 install 0x1460–0x1470 & trampoline 0x570–0x5c8).
   Execution state: **context-restore** (GPRs/SP/SPSR/FP/PAC keys/return PC,
   0x1410–0x15a8).
2. **Validation census.** Checked: the wake magic value (0x414), a null-check
   on the TTBR1 constant (0x568), and case-6's range check on
   `uat_ppl_shared_l2_phys` (0x41ee4). Trusted unvalidated: **everything in
   the context buffer** — five PAC key pairs, return PC, SP, SPSR, GPRs — and
   the context-buffer *address* itself (kernel-supplied via case 1).
3. **Rocket-template verdict: DEAD-K1 for the exact primitive; ALIVE as a
   seam via the trusted unvalidated source = `_arm_hb_context_addr[cpu]` →
   kernel-addressable hibernation context (execution-state restore incl.
   PAC keys and return PC) + kernel-callable trigger (µPPL cases 9/10) with
   no re-entrancy guard.** **[CORRECTED 2026-12-30 late-wave: the "kernel-
   addressable" premise is now bounded, not settled — the slot values come
   from the firmware's own hibernate call (image-internal template pointers
   statically), so the seam's open question is identical to K1 (image
   writability), not a separate µPPL-arg question. The chain shape survives
   with K1 as its gate: corrupt the context buffer / saved x30 / PAC keys →
   arm case-9 → force ASC reset → µPPL-resident code exec on wake.]**
4. **Driver-supplied wake constants, kernel-writable?** Two classes:
   (a) `__rtk_patch_*` image constants — baked at load by the AP loader into
   the firmware image; runtime kernel-writability **[OPEN]** (candidate seam:
   image pages are driver-allocated/physmap-backed before ASC boot; whether
   they stay writable after µPPL/GMMU enforcement is exactly the F3
   carveout-disarm question); (b) µPPL runtime args — context-buffer address
   (case 1) and resume-magic (cases 9/10) — **kernel-supplied by construction,
   no validation, trusted on wake. YES kernel-writable** (they *are* kernel
   writes; the question reduces to whether our KRW reaches the µPPL call
   path's argument memory in the driver, which is ordinary kernel memory).
   **[CORRECTED 2026-12-30 late-wave: (b)'s "context-buffer address (case 1)"
   clause is refuted — case 1 does not write the slots. The magic (cases 9/10)
   clause stands. The context-buffer address is a class-(a)-shaped question
   (set by the firmware's hibernate call, statically pointing at the image's
   own `__DATA` template region), so the whole verdict compresses to:
   everything rides on K1 + driver arg-reach for cases 9/10.]**

**Open items this census could not settle statically** (honest ledger):
- physical placement/protection of the hibernation-context buffer (µPPL
  shared region vs firmware-private) — needs the `uat_ppl_shared_base/l2_phys`
  mapping census + one KRW read on device;
- whether an attacker-app can drive an ASC reset (driver reset-path census);
- whether natural GPU idle ever reaches full power collapse on A19
  (retention is the default; the midr-gated workaround branch is
  untested-on-G18P silicon).

**Interlocks**: this strengthens A7's W1-family ("corrupt what the firmware
consumes") with a second concrete target (the hb context buffer), and gives
A5's mailbox-doorbell decode a direct payoff (cases 9/10 are presumably
doorbell-reachable). It does not touch the ctx-pool family (A2/A4) except to
confirm no wake-path context-ID re-validation exists.

---

## 8. Late-wave corrections (2026-12-30, post-priority-change) — instruction-level

Method: full-`__TEXT` adrp-aware census with register-name normalization
(`fp`/`lr` vs `x29`/`x30` — an earlier sweep bug hid every x29-based access)
and indexed per-CPU slot modeling (`[x29, x28, lsl #3]` = `0x90718 + cpu*8`),
run over all three personalities. Scripts: `/tmp/opencode/f37_census_v8.py`
(definitive; supersedes the earlier sweeps), `f37_callers.py`, `f37_case4.py`,
`f37_trampoline.py`. Every claim below is a direct disassembly receipt.

**8.1 — The slot writers (refutes the census's own case-1 claim).** The only
writes to `_arm_hb_context_addr`/`_arm_fp_context_addr` (`0x90718`/`0x90720`)
anywhere in the image, in all three personalities, are
`__arm_arch_hibernate_uat`'s own prologue:

```
0x1278: str x0, [x29=0x90718, x28=cpu, lsl #3]   # _arm_hb_context_addr[cpu] = arg0
0x1284: str x1, [x29=0x90720, x28=cpu, lsl #3]   # _arm_fp_context_addr[cpu] = arg1
```

The slots hold the **hibernate function's own arguments**. Its sole in-image
caller is `__rtk_arch_exception+0x930` (`0x2cb70`), which passes
`x0 = [0x904f8]` (statically the tagged pointer `0x420000000090390` →
`__hb_context` at `0x90390`) and `x1 = [0x90708]` (statically `0x90500`,
firmware `__DATA`). **Statically, the context buffers ARE the image's own
template region.** No kernel-supplied address ever enters the slots through
any in-image path; case 1 (`0x41d7c`) is refuted as the setter (see 8.2).

**8.2 — Case 1 is a descriptor encoder, not a slot setter.** Full decode of
the chain `0x41d7c → 0x446d4 → 0x4166c` (both jump tables, 4+14 entries,
every sub-handler body): the entire block builds a table-descriptor /
permission value from selector bits (bits [15:8] size class, bits [5:0]
sub-index; constructs with `orr x9,x9,x2,lsl #55`, `movk #0x20/#0x60, lsl
#48`, low word `0x401`) and returns it in `x0`. **Zero stores to the
`0x90000` cluster anywhere in the block.** The census's "validate-then-set
the per-CPU context/fp buffer addresses" reading is wrong; the correct
description is "encode descriptor, return (descriptor, status)."

**8.3 — Case 4: the loader-baked call table (new seam, same class as
K1).** `0x41f0c`: `x9 = [__rtk_uppl_client_dispatch]` (the 0x58000 data
pointer), sign-bit check on table ptr and selector, `x8 = [x9 + idx*8]`,
null-check, 4 args from the request block, `blraaz x8`. **The table pointer
is statically null and is never written anywhere in the image** — it is
populated by the AP-side loader at bring-up, exactly the `__rtk_patch_*`
pattern. If the loader fills it with the firmware's own service functions
(likely), case 4 is a kernel-selectable call into any of them with 4
kernel-chosen arguments — a confused-deputy surface whose reach depends on
what the loader puts in the table ([OPEN] — AP-side, kernelcache/loader
census needed). Its validation is only a sign-bit check (`tbnz #0x3f`) on
selector and table pointer, no range/identity check.

**8.4 — Resume dispatch is also loader-baked.** The dispatch at `0x530`
does `adrp x0, 0x49000; add x0, x0, #0x3d8; bl 0x98c` (the BE-load helper
reading patch stub `0x493d8`), null-checks, then `br x2` — **jumps to a
loader-baked absolute address**. The stub is zero in-image. So both the
resume entry and the case-4 call table share the loader-baked-slot pattern
with `__rtk_patch__page_table_base`: one K1-class writability question
covers all three.

**8.5 — Trampoline x0/x1 are slide deltas, not context addresses.** The
dispatch (`0x55c–0x564`) computes `sub x0, x23, x13` / `mov x1, x25` and
passes them to the resume entry; resume uses them as
`slot_addr = 0x90718 + x1 − x0` — a relocation-slide correction for the
image's VA remap on wake, not context-buffer pointers. The census §2
"x0/x1 = hb/fp context addrs" reading is corrected.

**8.6 — Corrected census verdict (what survives).** The unvalidated
execution-state restore (five PAC key pairs, return PC, SP, SPSR, GPRs,
FP state — restored raw from `[0x90718..0x90720]`-pointed buffers with
null-checks only) stands unchanged and is the live Rocket-shaped seam. The
trigger (cases 9/10, kernel-callable) stands. What changed is the
**writability gate**: the context buffers are, statically, the image's own
`__DATA` template region (`0x90390`/`0x90500`), so corrupting them is a
K1-class image-write question, and the resume entry itself is
loader-baked (`br` to a stub value). The seam's whole remaining question is
therefore: **can our KRW write the firmware image pages (or the baked slots)
at runtime?** — the same F3/K1 carveout question already open for
`__rtk_patch_*`. One on-device KRW receipt (read the slots, read
`[0x58000]`, read stub `0x493d8`'s value at runtime) would settle the reach
of this entire family at once.

**8.7 — Priority note (2026-12-30 late-wave).** F37 drops to **#3** in the
campaign ranking behind the publicly-confirmed silentIO/SmartIO vector
(see meeting notes §11). The corrections in this section were committed
before the reprioritization; no further F37 expansion is planned.
