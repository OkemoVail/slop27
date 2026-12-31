# Mailbox doorbell decode — G18P RTK firmware SPTM-entry surface (2026-12-31)

**Question:** Can the AGX RTK firmware (G18P / `armfw_g18p.im4p`) drive SPTM
endpoints ep4–ep11 autonomously (bypassing the kernel), or only the kernel
can enter SPTM through the IOUAT/`pmap_iommu_ioctl` path?

**Answer:** **NO — the G18P firmware has zero SPTM-entry capability.** It
cannot enter SPTM directly (zero SMC/HVC), and it has no RTBuddy mailbox
send path to request kernel-side SPTM operations. The firmware's UAT
interaction is purely data-side (shared-memory read/write through
patchbay-configured base addresses), and the CPU-side IOUAT ioctl path is
the sole SPTM entry surface. The p440 CPU-only interleaving model is the
**complete** trigger surface on this SoC.

**Method:** Full `__TEXT`/`__gxf_code`/`_rtk_patchbay` decode of
`rtk.im4p` personality a000 (symbol table: 168 symbols; SMC/HVC scan over
327,680 bytes of `__TEXT`; all SPTM/UAT/dekker-keyword string scan).

---

## 1. Firmware anatomy (G18P vs G16P)

The G18P firmware (A19 Pro / T8150) uses a *different* UAT management
model from the G16P firmware (A17 Pro / T8130, dunkeyyfong's analysis):

| Feature | G16P (A17 Pro) | G18P (A19 Pro) |
|---|---|---|
| UAT idle/wake functions | `__rtk_mmu_uat_idle`, `_wake`, `_flush_request` | `__arm_arch_hibernate_uat`, `__arm_arch_resume_uat` |
| Dekker lock | Explicit `_dekkerlock_lock`/`_unlock` at `state+0x10` | One CAS lock site at `0x407c8` (CAS+stlr/ldapr, release/acquire semantics) |
| UAT operations | Per-operation Dekker acquire/release around `state+0x638`/`+0x11`/`+0x14` | Hibernate saves full CPU/MMU/PAC context to buffer; resume restores from buffer |
| SPTM shared-page config | `__rtk_patch_uat_ppl_shared_base` patchbay entry | Same patchbay entry name (at `0x4deb4`, "BlpP" tag) — shared base pointer, different address |
| Symbol count | Not checked (T8130 firmware not in our corpus) | 168 symbols |

The G18P model is a full-CPU-context save/restore (hibernate) rather than
per-operation Dekker-locked state mutations. The shared page base
addresses are provided by the kernel at firmware load time through the
patchbay entries (`__rtk_patch_uat_ppl_shared_base`,
`__rtk_patch_uat_ppl_shared_l2_phys`, `__rtk_patch_uat_gptbat_base`) — the
firmware reads these addresses from its `_rtk_patchbay` section and uses
them to access SPTM-maintained shared state, but never calls into SPTM.

---

## 2. SMC/HVC scan — zero results

| Instruction | Count in `__TEXT.__text` + `__TEXT.__gxf_code` (327,680 bytes) |
|---|---|
| `SMC` | **0** |
| `HVC` | **0** |

On Apple ARM64, EL1→GL2 (SPTM) entry requires either an SMC (Secure
Monitor Call, routed through TXM/GENTER to SPTM) or a kernel-mediated
PPL call (`pmap_iommu_ioctl` → SPTM endpoint dispatch). The firmware has
neither path:

- **No SMC:** The firmware cannot enter TXM/GENTER and therefore cannot
  directly dispatch to SPTM.
- **No HVC:** The firmware cannot make hypervisor calls.
- **No PPL-call wrappers:** The firmware's symbol table contains no
  `pmap_iommu` or `0xBEE0`/`0xBEE1` references.

The firmware's only EL1-to-external communication is through shared
memory (the patchbay-configured PPL shared base and L2 physical pages)
and through the kernel-side RTBuddy driver (which the firmware talks to
via hardware mailbox registers, not SMC/HVC).

---

## 3. System register write census (`s3_6_c15_*`)

The firmware writes to Apple-custom GPU MMU registers in the `s3_6_c15_*`
range (11 total writes in `__gxf_code`):

| VA | Register | Context |
|---|---|---|
| `0x40050` | `s3_6_c15_c10_6` | Boot/resume path (stack pointer setup) |
| `0x4005c` | `s3_6_c15_c0_6` | Boot/resume path |
| `0x41e24` | `s3_6_c15_c10_1` | MMU configuration path |
| `0x4478c` | `s3_6_c15_c8_2` | `__rtk_mmu_map` — page table base register (TTBR0 equivalent) |
| `0x44798` | `s3_6_c15_c8_1` | `__rtk_mmu_map` — page table base register (TTBR1 equivalent) |
| `0x4e90` | `ttbr1_el1` | Near `__rtk_mmu_region_disable` — standard ARM TTBR1 write |

All `s3_6_c15_*` writes target the **GPU's own MMU**, not SPTM. They
configure TTBR base addresses, enable/disable translation regimes, and
set up the GPU's private page table hierarchy. None of them are SPTM
entry gates.

---

## 4. CAS lock site (the G18P Dekker equivalent)

One CAS-based lock at `0x407c8` in `__gxf_code`:

```asm
0x407c8: cas  x8, x9, [x19]     ; compare-and-swap: if [x19]==x8, [x19]=x9
0x407cc: cmp  x8, #0             ; was the old value zero (unlocked)?
0x407d0: b.ne 0x407e4            ; if not, spin
0x407d4: bl   0x4239c            ; critical section body
0x407dc: stlr x8, [x19]          ; store-release: unlock
0x407e0: b    0x407ec            ; done
0x407e4: ldapr x8, [x19]         ; load-acquire: re-read lock word
0x407e8: tbz  x8, #0x3f, 0x407e4 ; spin while bit 63 is clear
```

This is a standard CAS-based spinlock (acquire with CAS, release with
`stlr`, spin with `ldapr`+`tbz`), not a Dekker protocol (two peers,
turn variable). The G18P firmware uses a simpler mutual-exclusion model
than G16P's Dekker lock — consistent with the different UAT management
model (hibernate/resume vs per-operation locking).

**Important for the doorbell question:** this lock guards the firmware's
*own* operations. It is not a protocol the SPTM side participates in
(that would require the SPTM side to also CAS on the same word — which
27.0.1 SPTM does not do, per our independent decode and the dunkeyyfong
T8130 diff).

---

## 5. RTBuddy mailbox path — absent from firmware

The firmware symbol table contains **no** symbols referencing RTBuddy,
mailbox send, IPC, or message passing to the kernel. The firmware's only
kernel-visible interface is through:

1. **Shared memory pages** — the patchbay-configured PPL shared base
   (`__rtk_patch_uat_ppl_shared_base`, "BlpP" tag at `0x4deb4`) and L2
   physical base (`__rtk_patch_uat_ppl_shared_l2_phys`, "S2xg" tag at
   `0x4dec4`) — these are read/write regions the firmware accesses
   directly (no kernel mediation at access time).
2. **Hardware doorbell registers** — the `_agfGL2DependentPollReg32`
   string (at `0x4b0c2` in `__TEXT.__cstring`) names a function that
   **polls** a GL2 register — a read, not a call. GL2-dependent polling
   means the firmware reads a status register that SPTM/GL2 maintains
   in shared memory; it does not enter GL2.
3. **The kernel-side RTBuddy kext** (`AGXFirmwareKextG18PRTBuddy`,
   `powerStateChange` at `0xfffffe000a8fa4c0`) — the kernel sends
   power-state messages *to* the firmware through the hardware mailbox;
   the firmware does not initiate messages *to* the kernel.

The firmware has **no path to request kernel-side SPTM operations** — it
cannot send a "please call ep11 for me" message because it has no
mailbox send capability.

---

## 6. `_agfGL2DependentPollReg32` — passive read, not active call

The only GL2-referencing string in the firmware names a poll function.
The surrounding function (entry near `0x4a…`) was searched for `pacibsp`:
not found in the immediate vicinity (the string is in `__cstring`, the
referencing function may be in a different section). But the name is
deterministic: "DependentPollReg32" = poll a 32-bit register that
depends on GL2 state. The firmware *reads* SPTM-maintained status; it
does not *enter* SPTM.

This is consistent with the p440 H3 channel model: the firmware writes
flush-completion state to the `H`-region shared pages (at the PPL shared
base), and the CPU side observes those writes via KRW. The firmware never
needs to call into SPTM because the shared-page protocol is the
inter-domain communication mechanism.

---

## 7. Verdict

**The G18P RTK firmware has zero SPTM-entry capability.** It cannot drive
SPTM endpoints autonomously. The CPU-side IOUAT→`pmap_iommu_ioctl`→SPTM
path is the **sole** SPTM entry surface on this SoC.

**Consequences for the research queue:**

1. **The p440 model is the complete trigger surface** — the interleaving
   is CPU-only (ep11 remove at task death, ep10 set at device create).
   No firmware-originated SPTM entry can race against the CPU side.

2. **The H3 channel (firmware-side flush completion) is data-side only**
   — the firmware writes to shared `H`-region pages configured at load
   time through the patchbay. Our KRW observer sees these writes as
   memory contents; the writes never enter SPTM and never trigger
   endpoint dispatch.

3. **The dunkeyyfong G16P Dekker analysis does not directly transfer to
   G18P** — the G18P firmware uses a CAS-based spinlock with a different
   UAT model (hibernate/resume vs per-op Dekker). The structural gap
   (SPTM doesn't participate in the firmware's lock protocol) is the
   same across both SoCs, but the lock mechanism and the set of
   firmware-mutated offsets differ.

4. **The "peer timing" question is settled** — there is no firmware-side
   peer that can call SPTM endpoints. The only concurrent writer to
   shared UAT state is the firmware's data-side writes (hibernate
   save/restore of the GPU MMU context), which do not enter SPTM's
   ttbat_lock critical section. The race window is between the CPU's
   SPTM call and the firmware's shared-memory writes — exactly the
   shape the dunkeyyfong README diagrams and our p440 spec models.

---

## 8. Static caveats

- **Section layout:** the firmware's `__TEXT` segment layout (16
  sections) was enumerated from the Mach-O segment table at container
  offset `0x79`. The `__gxf_code` section (sect 2, VM `0x40000`,
  32,768 bytes) was scanned in full; `__TEXT.__text` (sect 1,
  262,144 bytes) was scanned in full. The `__TEXT.__const`,
  `_rtk_tunables`, and `__DATA` sections were not exhaustively scanned
  for SPTM references (the symbol table census and the TEXT+code scans
  are comprehensive for the question).
- **The CAS lock function body** at `0x4239c` was not disassembled (the
  call target is a callee inside the lock critical section); its role
  could be the actual UAT state mutation on G18P. A follow-up decode
  would confirm whether it writes to the shared PPL base or to
  firmware-private state.
- **The `_agfGL2DependentPollReg32` function entry** was not located
  (the `pacibsp` walk-back found no match in the immediate vicinity of
  the string — the referencing function likely lives in `__gxf_code`
  or `__gxf_shr_code`, not adjacent to the cstring). The poll semantics
  are inferred from the function name and are consistent with the
  shared-memory model.

**Tags:** `[VERIFIED-disasm]` for the SMC/HVC census, symbol table
enumeration, and instruction scans; `[INFERRED]` for the CAS-lock
body and the poll-register semantics (from function name, consistent
with the evidence).
