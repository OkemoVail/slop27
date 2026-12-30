# SAPT re-audit for the cursed-race reconstruction

**F45 · RECONSTRUCTION-FROM-PUBLIC-PATCH · 2026-12-30 night**
Corpus: `/tmp/opencode/sptm-corpus/27.0.1-24A446/sptm.dec` (SPTM-820.0.22, iPhone18,4/d23ap)
Scripts: `/tmp/opencode/sapt1.py` … `sapt22.py` (segment parser, string/xref mapper,
call-graph census, annotated disassembler)

---

## 0. Why this audit

The cursed-race reconstruction (the UAT/GMMU TLBI race Apple patched in
27.2b3, per the operator correction and the SlGJNF fix characterization)
needs to know exactly what the F-series SAPT kill does **not** block. The
meeting §4 verdict killed presscarve on the retype family; the ctx-pool
ep11→ep10 candidate survived (F29c: "the SAPT wall structurally absent — no
SAPT mutation anywhere in the cycle"). This audit re-derives that at the
binary level and bounds the three remaining SAPT questions: permission
classes, double-mapping keying, and the endpoint shape.

---

## 1. SAPT keying: physical address only — no context dimension

`sapt_paddr_to_pai` — inlined variant `0x…ee934`, outer call target
`0x…b0f8c` (both xref'd by the panic site in `sptm_retype`'s family):

- Byte index = `PA >> 16` → **16KB granularity per PAI entry**.
- Slot within byte = `(PA >> 13) & 6` → **4 entries per byte, 2 bits each**.
- Update is a CAS loop over the whole byte with keep-others mask (`mvn`),
  retrying while the byte changed — a correct per-slot CAS.
- The mismatch detector (`bics/ccmp/cset ne`) fires when the existing slot
  value ≠ requested — feeding the violation path.

**Verdict: SAPT is keyed by PA alone. There is no per-context/SID field
anywhere in the PAI encode.** Consequence for the reconstruction:

- Any two contexts (or a context and the kernel) mapping the same PA share
  one PAI entry. SAPT cannot distinguish them.
- A stale-translation attack that keeps the *same* PA mapped across the
  ep11→ep10 slot churn never changes SAPT state at all — the PAI entry
  stays whatever the map path last wrote.
- A same-PA **double mapping** (old ctx's GMMU translation + new ctx's CPU
  mapping) is invisible to SAPT as such; the only structural guard is the
  FTE refcount pair (see §4).

Permission classes observed in the encode: `and w8, w1, #3; cmp w8, #3;
csel w9, wzr, w13, eq` → classes 0–2 valid (0 = NA, 1 = RO, 2 = RW), class
3 rejected/normalized to 0.

## 2. The ep paths never touch SAPT — F7/F29c binary-confirmed

Full `bl` census inside both functions:

- `sptm_uat_remove_ctx_id` `0x…b7ab0` (string-anchored, `uat.c`): calls
  `acquire_uat_state_object` `0x…cc6a8`, the TLBI helper `0x…b7ed0`
  (`generate_rtlbi_param` / `issue_tlbi_by_addr`), `papt_to_phys`
  `0x…e23a4`, and the violation/panic reporters `0x…10511c` /
  `0x…1050dc`. **Zero `sapt_*` calls.**
- `sptm_uat_set_ctx_id` `0x…b80e4` (`validate_uat_context_id` anchored):
  same reporter helpers, `papt_to_phys`. **Zero `sapt_*` calls.**
- The actual SAPT revoker, `sapt_update_permissions_uat_unmap_sync`
  `0x…b8460` (anchored via `release_uat_state_object` +
  `sapt_update_permissions_uat_unmap_sync` strings), has **zero bl
  callers** in `__TEXT_EXEC` — it is reached from the root-table
  **refcount-release** path (`release_uat_state_object` /
  `uat_state_get_root_table_paddr` family, `ttbr0_refcnt` /
  `ttbr1_refcnt` strings at `0x…5 5d7/0x…5e3`), i.e. when a UAT state
  object's root-table refcount hits zero — not on ctx-slot churn.

**Consequence: the ep11→ep10 ctx-pool cycle (A dies → ep11 frees slot →
B's first Metal use → ep10 re-installs a root in the same slot) performs no
SAPT mutation at any point.** F29c is now a binary receipt, not a
structural argument. The SAPT wall cannot interpose on this family.

## 3. `sptm_uat_revoke_sapt_multipage` — endpoint-only, telemetry-soft

- Zero `bl` callers anywhere in `__TEXT_EXEC` → reachable only through the
  SPTM dispatch table, as the `SPTM_UAT_ENDPOINT_REVOKE_SAPT_MULTIPAGE`
  entry (consistent with the F-receipted 12-endpoint dispatch table).
- Guard structure (decoded at `0x…b7360`):
  1. PA-range validate (`sptm_first_phys`/`sptm_last_phys`).
  2. Per-CPU data fetch (`mrs s3_6_c15_c8_0` / `s3_6_c15_c11_1` — the
     standard SPTM per-CPU base registers), loop bound at `+0x17a0`-indexed
     page list.
  3. **FTE CAS:** `casah w17, w23, [x13]` — expects the FTE word to be
     previously 0, then type check `ldrb [x13, #2] == 0xb` (CPU page
     family), then refcnt check at FTE+8/+0xc (`read_refcnt` /
     `write_exec_refcnt` — both must be zero).
  4. On success: four 16KB sub-page SAPT stores (`orr #0x1000/#0x2000/
     #0x3000` accumulated into the PAI slots), `dsb osh`, then the
     TLBI-by-addr range walk (`issue_tlbi_by_addr`).
- **All three violation branches are telemetry-only:** CAS-old≠0 @
  `0x…b75b0`, type≠0xb @ `0x…b75fc`, refcnt≠0 @ `0x…b7670` — each formats
  the violation, calls the reporter `0x…10511c` → `0x…104fd8`, which
  logs `[SPTM] %s: %s`, bumps the code-indexed violation counter, and
  **returns**. No panic tail exists on these branches (E9-class:
  bump-only, no consumer of the counters anywhere in the image).

**Consequence: even the endpoint path's guards are soft.** A hypothetical
attacker able to drive `REVOKE_SAPT_MULTIPAGE` with a refcnt-holding FTE
would get a log line, not a halt — the revoke would proceed around live
holders. The endpoint's reachability is the only hard bound (who may
dispatch it — the 12-endpoint caller-authorization question, already
receipted in the F-series endpoint table work).

## 4. Double-mapping: no per-mapping SAPT refcount — the FTE pair is the guard

- The map path `sapt_update_permissions_uat_map` `0x…b9a90` builds PTE
  encodings from a fixed `0x8000000000000400` template — the AXATTR field
  (PTE bits 53–54, extracted by `ubfx x9, x24, #0x35, #2` in the unmap
  walker) carries the SAPT permission *inside the PTE itself*; the PAI
  table is the secondary/indexed view.
- The unmap path `sapt_update_permissions_uat_unmap(B)` `0x…b87ac` is a
  callback-driven segment walker (`blraa` per segment through the
  caller-supplied callback) — it re-reads PTEs, never CASes a
  per-mapping SAPT refcount.
- The only refcount guard anywhere in the SAPT family is the FTE+6
  request/completed counter pair (E5/E9 receipts) and the FTE+8/+0xc
  `read_refcnt`/`write_exec_refcnt` pair checked (softly, §3) by the
  revoke endpoint.

**Consequence: same-PA double-mapping across the ctx churn is bounded by
FTE refcounts, not by SAPT.** For the ep11→ep10 candidate this is the
favorable case: F23/F24 already receipt that nothing of B's pins A's
frames, so A's frames release their FTE refcounts at death; B's re-map
re-arms them fresh. No refcount residue blocks the cycle.

## 5. `perform_gmmu_tlbi_if_needed` already exists in 27.0.1

String `0x…53ff` (`perform_gmmu_tlbi_if_needed`) plus
`%s: Only CPU pages may need a GMMU TLBI on retype` `0x…541b` are present
and consumed in the 27.0.1 retype path. The b3 fix (SlGJNF §fix
characterization, cross-checked against our
`research/sptm-binary-verification.md` §2–3 and the a446-b3 rerun JSON)
adds the Dekker mutual-exclusion + barrier family **around** this existing
path — the pre-fix image already issues the retype TLBI, unsynchronized.
Combined with our §4–5 DT receipts (the b3 DT arming bits
`verify-gmmu-tlbis-at-sync` / `issue-gmmu-tlbis-at-retype` default 0 on
d23ap and are absent through 27.3.1), **the cursed race stays live on our
device on current builds** — the fix shipped structurally inert there.

## 6. 27.2.1 cross-check — the fix does not add SAPT mutation to the ep paths

Same census against `/tmp/opencode/sptm-corpus/27.2.1-24B156/sptm.dec` (scripts
`sapt23.py` / `sapt24.py`):

- `sptm_uat_remove_ctx_id` `0x…c7acc`: **still zero `sapt_*` calls.** The
  b3 fix's Dekker block is *inside* this function — `uat_dekkerlock_lock`
  xref'd at `0x…c7d24` and `uat_sync_outer_tlb_sapt_flush` at `0x…c801c`,
  plus the new timeout panic string — but the SAPT-touching calls it
  gained are the *sync* path only, not permission mutations.
- `sptm_uat_set_ctx_id` `0x…c82a4`: unchanged, zero SAPT calls.
- `sapt_update_permissions_uat_unmap_sync` `0x…c8620`: **still zero bl
  callers** — same refcount-release anchoring as 27.0.1.
- The Dekker family arms in five functions: `remove_ctx_id` (ep11),
  `unmap_sync`, `0x…c98fc` (map family), `0x…cad88`, and
  `sapt_set_permissions(B)` `0x…10a90c` — the fix wraps the SAPT
  permission-update paths + ep11 in the handshake.

**Consequence: Apple's own fix is a receipt for the reconstruction's
geometry.** The patch closes the TLBI-vs-GMMU *ordering* on the paths that
mutate stage-2 state, and adds nothing SAPT-mutating to the ep11/ep10
cycle — consistent with the race being an ordering bug in the existing
TLBI issue, not a missing permission revocation. On d23ap the DT arming
is absent (binary-verification §4–5), so even the fixed 27.2.1 code runs
the pre-fix ordering on our device.

## 7. Bounds and next steps

- ~~27.0.1-only audit / 27.2.1 cross-check pending~~ → **done, §6.**
- The reconstruction's remaining SAPT-external unknowns are unchanged:
  GMMU silicon re-walk behavior and the true realloc interval — the two
  the on-device experiment measures (F34's closing receipt).
- The write-side variant question (meeting §10.8 residual) is bounded by
  endpoint-table reachability, not SAPT — nothing in this audit changes
  its ranking.

## Receipt index

| Receipt | Where |
|---|---|
| PA-only PAI encode, 2-bit/16KB/CAS | §1, `sapt2/3.py` decode of `0x…ee934`, `0x…b0f8c` |
| ep paths' zero-`sapt_*` bl census | §2, `sapt18.py` |
| unmap_sync zero-callers / refcount-release anchoring | §2, `sapt18.py` + `sapt19.py` string census |
| revoke endpoint guards + soft violations | §3, `sapt20.py` decode `0x…b7360` branches |
| violation reporter tail = log+bump+return | §3, `sapt21/22.py` decode `0x…10511c`→`0x…104fd8` |
| map/unmap PTE-embedded perms, no SAPT refcount | §4, `sapt4.py` decode `0x…b87ac`, `0x…b9a90` |
| `perform_gmmu_tlbi_if_needed` pre-existing | §5, string table `0x…53ff`, `sapt14.py` |
| 27.2.1 ep paths still zero-SAPT; Dekker arms in ep11 | §6, `sapt23.py` / `sapt24.py` |
