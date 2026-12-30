# SlGJNF prior-art cross-check — F46 reconstruction vs their b1→b3 fix characterization

**F47 · RECONSTRUCTION-FROM-PUBLIC-PATCH · 2026-12-30 night**
Sources: SlGJNF/iOS27.0.1-SPTM-Research README (fetched in full this session,
their corpus 24B5084k/24B5099f); our corpus 27.0.1-24A446 (SPTM-820.0.22),
27.2.1-24B156 (820.40.24), 27.3.1-24C101 (820.60.12); scripts
`/tmp/opencode/sapt27.py`, `/tmp/opencode/ep10_xbuild.py`,
`/tmp/opencode/retype2721.py` (this session).

Scope: reconcile their fix characterization against the F46 reconstruction.
Verdict up front: **their mechanism characterization matches our decode
everywhere we can check it — but their §4 guarded-function table contains one
misidentification and two dropped rows, and the misidentification is
load-bearing in our favor: their "unchanged read-only accessor" is actually
ep10 `sptm_uat_set_ctx_id`, the one translation mutator Apple left
unguarded.** Their own table, correctly read, corroborates F36.

---

## 1. What matches (no action needed)

| Their claim | Our receipt | Status |
|---|---|---|
| Fix = per-CPU Dekker gate + barriers + optional GMMU TLBI verification around translation mutation | binary-verification §3; F46 §4 | match |
| `+24 dmb ish`, `+3,320 B` text growth | binary-verification §3 (same census) | match |
| Gate byte `state+0x91`, five test sites, one clear site | binary-verification §3 | match |
| Spin budget 200,000 ticks (their corrections-log item 3) | our D1 receipt — same correction, same value | match (both initially misread, both corrected) |
| Peer is the GPU GMMU (string cluster inference) | F45/F46: `perform_gmmu_tlbi_if_needed` in 27.0.1, TLBI-by-ASID `sys #0,c9,c1,#2` at both race sites, counter protocol decoded | match, ours is now decode-level not inference |
| Verification is opt-in via boot properties; "Failed to verify TLBI" is engineering panic | binary-verification §4 (DT table: armed only in b3's DT, disarmed on d23ap through 27.3.1) | match, and we settled their open question "is verification enabled on production devices?" — **no** |
| 27.0.1/b1 ship the same SPTM so a 27.0.1→b3 diff equals the b1→b3 delta | shape-match confirmed; version identity corrected (their `820.40.18` for 27.0.1 is wrong — 27.0.1 ships `820.0.22`, our F12) | match on structure, correction on identity |
| AGX user client excluded as reachability driver (their §11 negative result) | consistent with our ctx-pool geometry (F34/F36): the raced functions are driven by the IOUAT lifecycle endpoints (ep10 at first Metal use, ep11 at task death), not by any AGX user-client selector | complementary — their exclusion and our driver are different surfaces; no conflict |

## 2. Correction 1 — their "unchanged accessor" row is ep10 `sptm_uat_set_ctx_id`

Their §4 table's fourth row pairs b1 `0x…0b8100` → b3 `0x…0c82a4` as
`uat_state_get_root_table_paddr`, size `0x37c → 0x37c` (**unchanged**), and
their headline reads: "the read-only accessor grew by exactly zero — the
guard is placed where translations change, not where they are inspected."

Our decode of `0x…0c82a4` in **both 27.2.1 and 27.3.1**:

- Entry `0xfffffff0270c82a4`, size `0x37c`, assert-anchored by the strings
  **`sptm_uat_set_ctx_id`**, `validate_uat_context_id`,
  `state_object->context_id`, `ttba0_entry`, `ttba1_entry` — the F11
  [VERIFIED] ep10 identification.
- The `uat_state_get_root_table_paddr` string is **referenced inside it**
  (`0x…c8530`/`0x…c8548` in 27.2.1) — the install path validates the root
  paddr it is about to install.
- 27.0.1's ep10 entry is `0x…b80e4`, size `0x37c`, same string cluster.
  Their b1 address `0x…b8100` is `+0x1c` inside it — a walk-back misfire,
  same class as their own corrections-log item 2.
- The misfire mechanism is visible in their own Appendix B Step 6: the
  pairing method is `func_start(xrefs(anchor)[0])`. For the accessor anchor,
  `xrefs[0]` lands **inside `set_ctx_id`** (the install path's validation
  reference), so `func_start` returns `set_ctx_id`'s entry — and the anchor
  *name* was trusted over the code that references it. This is precisely the
  error class their own §12 lesson names: "resolve the access pattern before
  naming the thing."
- `0x…c82a4` is **not** among the five `uat_sync_outer_tlb_sapt_flush` xref
  sites (their own Step-4 output, and our 27.2.1 census — the five sites
  are `0x…c8018`, `0x…c8afc`, `0x…c9d94`, `0x…cb1d0`, `0x…10b804`). The
  "unchanged accessor" was never a guarded function at all.

**Consequence.** Correctly read, their table says: *a function of size 0x37c
that references the accessor string and lives at the ep10 entry is byte-for-
byte unchanged across the fix.* That function is the ep10 mutator that
installs TTBAT descriptor pairs — the F36 torn pair (`str x12,[x11]` /
`str x13,[x9,#8]` + single `dmb osh`, no TLBI, no Dekker, no counter
participation) survives the fix **through 27.3.1** (re-measured this session:
`0x37c` in all three builds; the F11 §4 figure of `0x17c` was a
transcription error, annotated in place). Apple guarded five mutators and
left the sixth alone — prior-art agreement with F36, from their own data.

## 3. Correction 2 — the dropped rows: the fourth and fifth guarded functions

Their Step-4 xref list has **five** sites; their §4 table lists **four** and
drops two of the real ones:

- **`0x…cad88` = `sptm_uat_unmap_table`** (27.2.1: size `0x4a0`, strings
  `uat_dekkerlock_lock`, `uat_dekker_gate_lock`,
  `uat_state_get_root_table_paddr` + `%s: %d is not a valid UAT state object
  type when getting TTBR%d`, `*ttep`/`ttep`/`target_level`/`vaddr`, and the
  `sptm_uat_unmap_table` assert string). A table-unmapping mutator — guarded,
  grew post-fix.
- **The fifth site's function is `0x…10a90c`** (27.2.1: size `0xf10`,
  strings `sptm_last_phys`/`sptm_first_phys`, `validate_managed_page`,
  `N_FRAME_TYPES`, `frame_type`, `sptm_validation.h` — the
  retype/managed-page family, F46 §6's second site). Their Step-4 output
  names `func 0x…10a354` — mid-function; `0x…10a354` is not a `pacibsp`
  start (nearest true start below: `0x…109f78`; `0x…10a90c` is the start
  that contains the xref at `0x…10b804`). Same walk-back misfire class.

So the correct guarded set is **five mutators**: `remove_ctx_id` (ep11),
`sapt_update_permissions_uat_unmap_sync`, `sptm_uat_prepare_fw_unmap_continue`,
`sptm_uat_unmap_table`, and the retype family. There is no read-only
accessor row. Their structural conclusion ("the guard is placed where
translations change") survives — but it is *stronger* than they stated:
every guarded function is a mutator, and one mutator (ep10) is conspicuously
absent.

## 4. Their open questions, our receipts

| Their §10 question | Our answer |
|---|---|
| Which second party does the Dekker gate name? | GPU GMMU — decode-level (F45/F46), not string-cluster inference |
| Is verification enabled on production devices? | No — DT-receipted: `verify-gmmu-tlbis-at-sync` exists only in b3's DT; absent on d23ap in 27.0.1/27.2.1/27.3.1 (binary-verification §4–5). The fix ships **disarmed** on this device. |
| Can the race be triggered from userland? | Their AGX exclusion stands; our leading driver is the IOUAT lifecycle (device-create → ep10, task death → ep11) — userland-controllable timing without touching the AGX user client. Trigger placement unproven on-device (F46 §9). |
| How wide is the b1 window on silicon? | Still the on-device unknown #1 (GMMU translation survival across the ep11 TLBI on T8150). The p438 spec (next doc) targets exactly this. |

## 5. Attribution receipt (this session)

The public find is **SL4TER (@S14T3R)**; **0xjohnny** confirmed and
integrated it with Terminus (X receipts: status 2138201305084842131 and
0xjohnny's confirmation naming "real SPTM bypass … congrats to @S14T3R",
fetched 2026-12-30 night). Meeting-notes §11 credited the confirmation
under the silentIO reading; the technique identity per the §12 correction is
our inference (the 27.2b3-patched cursed race), not a public statement —
the X posts do not name the technique. §11 now carries a
`[CORRECTED 2026-12-30]` annotation separating the attribution (grounded)
from the technique identity (our inference).

## 6. Ledger of standing corrections, both directions

| Item | Their value | Our value | Resolution |
|---|---|---|---|
| 27.0.1 SPTM version | `820.40.18` (byte-identical to b1) | `820.0.22` (F12) | ours (version-string receipt) |
| Spin budget | 7,488 → 200,000 (their own correction) | 200,000 (D1) | converged |
| Guarded fn #4 identity | `uat_state_get_root_table_paddr` (unchanged accessor) | `sptm_uat_set_ctx_id` (ep10, unchanged **mutator**) | ours (this doc §2) |
| Guarded fn #5 | (dropped; `0x…10a354` mid-fn) | `0x…10a90c` retype family | ours (this doc §3) |
| Guarded fn #4' | (absent from their table) | `0x…cad88` `sptm_uat_unmap_table` | ours (this doc §3) |
| ep10 size in 27.3.1 (our F11 §4) | — | `0x17c` → measured `0x37c` in all three builds | ours, self-corrected this session |

## 7. Honest ledger for F47

- The two §2/§3 corrections are decode-level (string-anchored function
  identity, three builds, scripts cited); the misfire *mechanism* is
  receipted from their own published method (Appendix B Step 6) and our
  xref scan.
- Their b1 image (820.40.18) is not in our corpus; the b1-side address
  `0x…b8100` is attributed to them and consistent with our walk-back-
  misfire reading of 27.0.1's `0x…b80e4` entry, but not re-measured locally.
- Technique identity for SL4TER's find remains our §12 inference; no public
  statement names the mechanism.

## Receipt index

| Receipt | Source |
|---|---|
| `0x…c82a4` = `sptm_uat_set_ctx_id`, size `0x37c`, strings | this session, `/tmp/opencode/sapt27.py` + `/tmp/opencode/ep10_xbuild.py`, 27.2.1 + 27.3.1 |
| 27.0.1 ep10 entry `0x…b80e4`, size `0x37c` | `/tmp/opencode/ep10_xbuild.py`; F11 [VERIFIED] |
| Accessor-string xrefs inside `set_ctx_id` (`0x…c8530`/`0x…c8548`) | `/tmp/opencode/sapt27.py` |
| Torn pair + single `dmb osh` inside `0x…c82a4` (27.2.1) | `/tmp/opencode/sapt27.py` store/barrier census; F36 |
| `0x…cad88` = `sptm_uat_unmap_table`, `0x4a0` | `/tmp/opencode/retype2721.py` string decode |
| Fifth guarded fn `0x…10a90c` (`0xf10`, validate_managed_page family); `0x…10a354` not a fn start | `/tmp/opencode/retype2721.py` |
| Five `uat_sync` xref sites, 27.2.1 | `/tmp/opencode/retype2721.py` (matches their Step-4 list modulo b3↔27.2.1 drift) |
| Their pairing method (the misfire mechanism) | their README Appendix B Step 6 |
| SL4TER/0xjohnny attribution | X posts fetched this session (§5) |
