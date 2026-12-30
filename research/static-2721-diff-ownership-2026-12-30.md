# Static analysis: 27.2.1 torn-pair / ep10 ownership / FTE refcnt dispute

**Date:** 2026-12-30
**Target:** d23ap (iPhone18,4), SPTM firmware, iOS builds ≤ 27.2.1
**Method:** read-only static analysis; no device contact, no builds.
**Corpus:**

| Build | Source | sptm build ID |
|---|---|---|
| 27.0.1-24A446 | local corpus `/tmp/opencode/sptm-corpus/27.0.1-24A446/` | SPTM-820.40.x (24A446 family) |
| 27.2.1-24B156 | extracted from local `iPhone18,4_27.2.1_24B156_Restore.ipsw` (`sptm.im4p`, `dt.im4p` → `sptm.dec`, `dt.dec`) | `SPTM-820.40.24\|2026-10-03…` (24B156) |
| 27.3.1-24C101 | local corpus `/tmp/opencode/sptm-corpus/27.3.1-24C101/` | 24C101 family |

Device tree (27.2.1, `dt.dec`): `verify-gmmu-tlbis-at-sync` **absent**; `issue-gmmu-tlbis-at-retype = 1`; `uat-enforce-gpu-carveout = 0`. The ep11 hardware GMMU TLBI drain-wait is therefore present in code but the *sync-verification* DT gate is not armed in 27.2.1.

Endpoint anchors (ep10 = UAT set/claim ctx id, ep11 = UAT remove/clear ctx id):

| Build | ep10 entry | ep11 entry | perCPU cfg ptr slot | ctx cross-check table slot |
|---|---|---|---|---|
| 27.0.1 | `0xfffffff0270b80e4` | `0xfffffff0270b7ab0` | globals `[x8,#0x1f8]` | cfg `+0x138` |
| 27.2.1 | `0xfffffff0270c82a4` | `0xfffffff0270c7acc` | globals `[x8,#0x208]` | cfg `+0x148` |
| 27.3.1 | `0xfffffff0270c82a4` | `0xfffffff0270c7acc` | globals `[x8,#0x208]` | cfg `+0x148` |

---

## Task 1 — Torn-pair store in ep10 (27.2.1): UNCHANGED

### 1.1 The site

27.2.1 ep10, occupied-slot path onward (`0xfffffff0270c82a4` entry):

```
0xfffffff0270c8330: add        x11, x10, w19, uxth #4      ; x11 = TTBAT base + ctx*16
0xfffffff0270c8334: ldp        x12, x14, [x11]            ; load both entry words
0xfffffff0270c8338: orr        w15, w12, w14
0xfffffff0270c833c: tbnz       w15, #0, …c84cc            ; occupied → panic (see Task 2)
...
0xfffffff0270c839c: str        x12, [x11]                 ; word 0 store  ┐ torn pair:
0xfffffff0270c83a0: add        x9, x10, x9, lsl #4        ;                │ two independent
0xfffffff0270c83a4: str        x13, [x9, #8]              ; word 1 store  ┘ 8B stores
0xfffffff0270c83a8: dmb        osh                        ; barrier only AFTER both
```

Structure is identical in 27.0.1 (`0x…b81dc/b81e0/b81e4`, `dmb osh` at `0x…b81e8`) and 27.3.1. Two independent 8-byte stores publish the 16-byte TTBAT entry; the `dmb osh` orders them only against *subsequent* observers. Any interleaved reader between the two stores sees a half-published entry: valid low word (with bit0 set → "mapped"), stale/uncommitted high word (the previous occupant's PA/attrs). This is the torn-pair primitive, unmodified across all three builds.

### 1.2 Diff tables

**ep10, 27.2.1 vs 27.3.1 (same VAs, 392 B compared): 5 differing bytes, all branch immediates**

| off | 27.2.1 | 27.3.1 | instruction |
|---|---|---|---|
| 0x20–0x21 | `f7 53` | `4e 54` | `bl` helper (state-resolve) — callee relocated |
| 0x164 | `95` | `fd` | `bl` (IOMMU-cache flush helper, `0x…f325c` family) |
| 0x178–0x179 | `fa e3` | `04 e5` | tail `b` (post-return path) |

Zero semantic differences. 27.2.1 ep10 is instruction-for-instruction the 27.3.1 ep10 apart from relocated call targets.

**ep10, 27.0.1 vs 27.2.1 (offset-aligned, 98 instructions compared): 6 differing instructions, all positional**

| # | 27.0.1 | 27.2.1 | cause |
|---|---|---|---|
| 8 | `bl 0x…cc6a8` | `bl 0x…dd2a0` | state-resolve helper relocated (+0x10c38) |
| 26 | `ldr x11,[x8,#0x1f8]` | `ldr x11,[x8,#0x208]` | perCPU globals descriptor slot shifted |
| 32 | `ldr x13,[x8,#0x1f8]` | `ldr x13,[x8,#0x208]` | same |
| 74 | `ldr x8,[x8,#0x1f8]` | `ldr x8,[x8,#0x208]` | same |
| 89 | `bl 0x…e23a4` | `bl 0x…f325c` | IOMMU-cache flush helper relocated |
| 94 | `b 0x…f0518` | `b 0x…101404` | tail branch relocated |

The `0x1f8 → 0x208` slot shift is part of a perCPU config-struct relayout (it also moved the ctx cross-check table from cfg `+0x138` to `+0x148`, +0x10 — new perCPU fields inserted, consistent with the 27.2 fix-family additions). No change to the store sequence, barrier placement, or check order.

**ep11, 27.2.1 vs 27.3.1 (928 B): 7 differing bytes** — same story (helper `bl` at 0x20–0x21, two inner immediates at 0x26c–0x26d, assert/tail targets 0x35c/0x374–0x375). The fix-family material in 27.2.1 ep11 — gate lock, `+0x208` perCPU base, the cntvctss/cntfrq timeout spin on `cfg+0x91` (`0x…c7c54–c7cac`: `dsb sy; mrs cntvctss_el0; … ldrb w14,[x13,#0x91]!; tbnz w14,#0 → spin`, `casab` acquire) — is byte-identical to 27.3.1's.

### 1.3 Verdict (Task 1)

**UNCHANGED.** 27.2.1-24B156 ep10 carries the identical torn-pair store structure (`str x12,[x11]` / `str x13,[x9,#8]` / `dmb osh`) as 27.0.1 and 27.3.1. All cross-build byte differences are relocation artifacts (branch immediates, perCPU descriptor slot). The 27.2 fix family landed in ep11 and the DART/retype paths, not in ep10's TTBAT publish path.

---

## Task 2 — Ownership check on the ep10 ctx-claim path: MISSING

### 2.1 What ep10 actually validates (27.2.1, identical logic in 27.0.1/27.3.1)

1. **Caller-supplied ctx id range:** `and w8,w19,#0xffff; cmp w8,#0x40; b.hs → panic` (`0x…c82c8–d0`). Only `< 0x40` (64 slots).
2. **Caller unassigned:** `ldrh w8,[x0,#0x18]` (state->context_id) `== 0xffff`, else OOL assert → panic (`b.ne → 0x…c8474`). OOL block packs assert code `w0 = 0x4000018` and calls the SPTM panic (`0x…116418`); 27.0.1 counterpart `0x…b82b4` uses the identical encoding and panic fn (`0x…10511c`).
3. **Gate lock acquire:** `casab` Dekker acquire on perCPU `cfg+0x60` (`0x…c830c–c831c`).
4. **Eager ctx-id publish:** `strh w19,[x0,#0x18]` — state->context_id is set *before* the TTBAT slot is examined (`0x…c8320`).
5. **Slot-occupancy check:** `ldp x12,x14,[x11]; orr w15,w12,w14; tbnz w15,#0 → 0x…c84cc` — if *either* word of the 16-byte TTBAT slot has bit0 set, branch OOL.

### 2.2 The occupied-slot branch is an unconditional panic, not an ownership check

27.2.1 OOL block `0x…c84cc`:

```
0xfffffff0270c856c: adrp/add x9 → string 0xfffffff027005929:
    "Valid context ID but the TTBAT already contains invalid entries %p %d"
0xfffffff0270c8520: mov  w0, #0x18
0xfffffff0270c8524: movk w0, #0x400, lsl #16      ; assert code 0x4000018
0xfffffff0270c8528: bl   #0xfffffff027116418      ; SPTM panic
```

The 27.0.1 counterpart `0x…b830c` references the same full string (slice `…entries %p %d` at `0x…5929`) with the same assert code and panic call. **There is no comparison against the previous occupant's state-object pointer, no root-space ownership check, and no release/cleanup of a previous occupant anywhere on this path.** An occupied slot is treated as a corrupt invariant and halts the machine.

### 2.3 The ctx cross-check table is not consulted by ep10

Census of all `ldr [xN, #imm]` hitting the ctx cross-check table pointer (perCPU cfg `+0x138` in 27.0.1, `+0x148` in 27.2.1/27.3.1):

| Build | sites (functions) |
|---|---|
| 27.0.1 `+0x138` | `0x…b7af4` (ep11), `0x…b7c40` (ep11 tail), `0x…b8608` (ctx clear path), `0x…b92c4` (dispatch/validate), `0x…b9708` (multipage revoke), `0x…b9938` (revoke helper), `0x…c54d4`, `0x…c64ec`, `0x…c6608`, `0x…da2b4` |
| 27.2.1 `+0x148` | `0x…c7b10` (ep11), `0x…c7c38` (ep11 tail), `0x…c7db4` (ep11 tail), `0x…c8790`, `0x…c8924`, `0x…c962c`, `0x…c9a70`, `0x…c9b04`, `0x…c9e44`, `0x…cae84`, `0x…eb0e4`, `0x…f0398`, `0x…f7b2c`, `0x…10b420`, `0x…10b520` |

**No ep10 site appears in either build.** ep10 touches only the perCPU gate (`cfg+0x60`) and the TTBAT (`cfg+0x78` base). The ctx-table validation (entries at `table+0x20+ctx*24`; the "current ctx" field at `table+0x18`) lives on the *remove/revoke* side: ep11 (`0x…c7b10–c7b24` rejects ctx whose table entry is nonzero; `0x…c7db4–c7dc0` compares `table->[0x18] == ctx` before clearing) and the multipage-revoke path (`0x…b7af4`-analog). i.e. the closest thing SPTM has to an ownership check on ctx ids is enforced on the **release** path, never on the **claim** path.

### 2.4 Verdict (Task 2)

**MISSING.** The ep10 claim path validates (a) ctx id range, (b) that the *caller's own* state is unassigned, and (c) that the destination slot is empty — the last enforced by panic, not by comparison. It never validates that the caller owns the right to the slot, never checks root-space ownership, and never releases/identifies a previous occupant. Combined with Task 1: an interrupted claim (between the two `str`s) leaves a half-published TTBAT entry with bit0 set in the low word, and a subsequent claim for that ctx id will take the occupied-slot **panic**, not a recovery path. The ownership-shaped check (table cross-validation) exists only in ep11/revoke, i.e. on the clear path.

---

## Task 3 — FTE refcnt dispute: RESOLVED (FTE+5, byte, new in the 27.2 family)

### 3.1 Authoritative FTE layout (from the FTE-type validation helper `0x…f02d4`, the invariant fn `0x…fd67c` (27.2.1), the retype handler, and the full `ldaddb` census)

| Offset | Size | Field | Evidence |
|---|---|---|---|
| +0 | byte(s) | page flags/attrs (`tst w12,#5` on `[x0]`) | ep10 retype guard `0x…c8340–c8` |
| +2 | byte | page type (indexes the 9-entry type table at `0x…ae250`; validated `== 3` in invariant fn, `== 7` in map paths) | `ldrb w9,[x0,#2]` everywhere |
| +4 | byte | atomic counter field A — incremented (`ldaddb +1`) on map, decremented (`ldaddb -1`) on unmap. **Exists in 27.0.1** | 27.0.1 `0x…fd830` (`add x9,x19,#4; ldaddb w11,w9`) and `0x…fdecc` (`add x8,x19,#4; mov w9,#-1; ldaddb`); 27.2.1 counterparts `0x…10eb40` / `0x…10f1c8` |
| +5 | byte | **`iommu_read_refcnt`** — incremented/decremented by `ldaddb` on the IOMMU map/unmap path. **Does not exist in 27.0.1; present in 27.2.1 and 27.3.1** | 27.2.1/27.3.1 only: `0x…101f78` (`add x11,x0,#5; ldaddb w12,w11` guarded by type `==3` check) and `0x…102008` (`add x8,x0,#5; mov w9,#-1; ldaddb` — decrement in unmap, panic path) |
| +6 | halfword | secondary request/count field (halfword reads in retype) | `ldrh` sites in retype handler |
| +8 | u32 | `read_refcnt` | trace string `"%s(%s:%d) - fte(%p), new_type(%s), page_flags(%u), read_refcnt(%d)"` (all builds); invariant fn `ldr w8,[x0,#8]` |
| +0xc | u32 | `write_exec_refcnt` | trace string (all builds); invariant fn `ldr w11,[x0,#0xc]` |

### 3.2 The new 27.2 guard, decoded

27.2.1 invariant fn `0xfffffff0270fd67c` (absent in 27.0.1):

```
0xfffffff0270fd68c: ldrb  w9, [x0, #2]        ; FTE type
0xfffffff0270fd6a4: cmp   w8, #3              ; type gate
0xfffffff0270fd6ac: ldr   w8, [x0, #8]        ; read_refcnt      (u32)
0xfffffff0270fd6b0: ldr   w11, [x0, #0xc]     ; write_exec_refcnt
0xfffffff0270fd6b4: ldrb  w10, [x0, #4]       ; page_flags
0xfffffff0270fd6b8: ldrb  w9, [x0, #5]        ; iommu_read_refcnt (byte)
0xfffffff0270fd6bc: cmp   w8, w9              ; read_refcnt < iommu_read_refcnt?
0xfffffff0270fd6c0: b.lt  → panic "…iommu_read_refcnt (0x%hhx) > read_refcnt(0x%x) for FTE %p"
```

The `%hhx` format confirms byte width at **FTE+5**. Invariant enforced: `read_refcnt ≥ iommu_read_refcnt` (plus a `page_flags` bit fix-up at `0x…fd6c4–cc`).

String census across builds:

| string | 27.0.1 | 27.2.1 | 27.3.1 |
|---|---|---|---|
| `iommu_read_refcnt` | **0** | 2 | 2 |
| `read_refcnt` | 4 | 7 | 7 |
| `write_exec_refcnt` | 3 | 3 | 3 |

`ldaddb` census: 27.0.1 has 10 sites — the only FTE-relative ones are the FTE+4 pair; **no atomic touches FTE+5 in 27.0.1**. 27.2.1 and 27.3.1 each have 12 sites, adding the FTE+5 increment/decrement pair (`0x…101f78`/`0x…102008`, 27.3.1 at `0x…1023a0`/`0x…102430`). The remaining sites in all builds are the perCPU GMMU stat arrays (`cfg+0x82/+0x92` indexed by ctx id) — **not FTE fields**.

### 3.3 Verdict (Task 3)

**Resolved in favor of AzozzALFiras/iOS-Research F2.**

- `iommu_read_refcnt` is a **byte at FTE+5**. The competing claim of "FTE+0x42" (sptm-dart-diff) is a misdecode — no FTE field exists at +0x42; the +0x82/+0x92-relative byte atomics it likely conflated are the perCPU GMMU stat arrays indexed by *ctx id*, unrelated to the FTE.
- The field **and its guard are new in the 27.2 family**: zero `iommu_read_refcnt` strings and zero FTE+5 atomics in 27.0.1; both present in 27.2.1-24B156 and 27.3.1-24C101. It is defense-in-depth accounting (an IOMMU-specific counter checked against the combined `read_refcnt`), **not** the remediation of a 27.0.1 bug — in 27.0.1 there is no field to guard; the same site checks only `read_refcnt`(+8)/`write_exec_refcnt`(+0xc).
- The genuinely new *hard* remediation in the 27.2 family is elsewhere: the ep11 gate/TLBI-drain-wait family (with DT-gated `verify-gmmu-tlbis-at-sync` — which 27.2.1's device tree does **not** arm — and `issue-gmmu-tlbis-at-retype = 1`), plus the DART retype path's world-check/casab/guard additions. The sptm-dart-diff narrative attributes to the FTE+5 field a role that actually belongs to those changes.

---

## Verdict summary

| # | Question | Verdict |
|---|---|---|
| 1 | Torn-pair store in 27.2.1 ep10 — changed? | **UNCHANGED.** Same `str x12,[x11]` / `str x13,[x9,#8]` / `dmb osh` sequence as 27.0.1 and 27.3.1. 27.2.1↔27.3.1: 5 differing bytes, all branch immediates (relocations). 27.0.1↔27.2.1: 6 differing instructions — relocated callees + perCPU descriptor slot shift `0x1f8→0x208`. Zero semantic deltas. |
| 2 | Ownership check on the ep10 ctx-claim path? | **MISSING.** Range check + caller-unassigned check + slot-emptiness check only; occupied slot → unconditional panic ("Valid context ID but the TTBAT already contains invalid entries %p %d"), no owner comparison, no previous-occupant release. The ctx cross-check table (cfg `+0x138`/`+0x148`) is consulted only by ep11/revoke (release side), never by ep10 (claim side). |
| 3 | FTE refcnt dispute (FTE+8/+0xc vs FTE+5; "new in 27.2") | **RESOLVED.** `read_refcnt` = FTE+8 (u32), `write_exec_refcnt` = FTE+0xc (u32) — pre-existing in all builds. `iommu_read_refcnt` = **FTE+5 (byte)**, new in the 27.2 family (0 strings/0 atomics in 27.0.1; present in 27.2.1 and 27.3.1), guarded by `read_refcnt ≥ iommu_read_refcnt` in `0x…fd67c`. "FTE+0x42" claim is a misdecode of the perCPU ctx-indexed stat arrays. AzozzALFiras F2 confirmed; sptm-dart-diff's framing of it as a 27.0.1-bug fix is wrong — it is new defense-in-depth. |

**Combined exploitation read:** the 27.2/27.2.1 fix family hardened the *release* side (ep11 gate + TLBI drain wait, DART retype guards, FTE+5 accounting) but left the *claim* side (ep10) byte-identical to 27.0.1: torn-pair publish intact, no ownership validation, occupancy handled by panic. The claim path remains the primitive of interest on 27.2.1, with the caveat that a half-published slot now leads to a detectable panic rather than silent aliasing on the next claim of the same ctx id.
