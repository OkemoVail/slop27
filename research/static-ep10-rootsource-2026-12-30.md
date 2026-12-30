# Static ep10 root-source note — 2026-12-30

Read-only static analysis. All claims traceable to commands run against the corpus at
`/tmp/opencode/sptm-corpus/` (27.0.1-24A446, 27.2.1-24B156, 27.3.1-24C101) on this date.
No device interaction; no devicectl; app sources untouched.

Scope: W1a (BEE0/ep10 seam — who owns the root values), W5a (fw-state global decode),
W1b (ep2 MAP_TABLE barrier census vs ep10, across builds).

---

## Verdicts

| ID | Verdict | One line |
|----|---------|----------|
| W1a | **OPEN** | ep10's root values live in PPL-protected state-object memory (+8/+0x10), but *which* state object is consumed is selected by kernel-writable fields: `wrapper+0x20` (raw PA) and the ioctl arg ctx id. Confused-deputy shape; no forgery of PPL contents needed. |
| W5a | **PAC/packed, decodable without the key** | `0xf5fffe2416201900` decodes to `0xfffffe2416201900` by masking 42 bits + sign-extending bit 41 (equivalently forcing bits[63:48] to 0xffff). Decode is invariant across every plausible PAC-strip boundary (bits 41–47) because bits[47:42] of the stored value are all ones. Candidate is in the same `0xfffffeXX…` kernel VA family as the p428-receipted IOUAT globals. |
| W1b | **IDENTICAL across builds; ungated shape persists** | ep10 and ep2 are byte-identical (function-relative offsets) across 27.0.1 → 27.2.1 → 27.3.1. ep10 still orders its two TTBAT descriptor stores with a single `dmb osh` — no TLBI, no Dekker pairing, no counter. The 27.1+ fix window did not touch these endpoints. |

---

## W1a — the seam is kernel-owned wrapper fields, not PPL-internal state

### Chain (all receipts from 27.0.1)

1. **Kernel entry** `pmap_iommu_ioctl` @ `0xfffffe000adc8d88`, selector dispatch: `0xBEE0`
   (SET_CTX_ID), `0xBEE1` (REMOVE_CTX_ID), `0xBEE6` (init/map family). Wrapper census:
   all 14 SPTM endpoint wrappers at `0xfffffe000b47d4f0…0xfffffe000b47d840`, step `0x40`.
2. **BEE0 handler** @ `0xfffffe000adc9050`: magic-checks the ioctl arg wrapper
   (`[x0+0x18] == 0xbee5_0001_0004`), then
   - `ldr x0, [x0, #0x20]` — **state object pointer from wrapper+0x20**
   - `and w1, w21, #0xffff` — **ctx id masked from the ioctl arg buffer**
   - calls the ep10 wrapper (`bl 0x…adc908c`-family → x16 selector 0xB).
3. **ep10** (SPTM, 27.0.1 entry `0xfffffff0270b80e4`): `mov w1,#2; mov w2,#5; bl 0x…cc6a8`
   (state-resolve helper). The helper:
   - 16KB alignment check on the arg (`tst #0x3fff`), pool-range check against
     `globals+0x208`/`+0x210`, FTE lookup, type-byte check `ldrb [x0]; tst w8, #5`.
   - **PA→VA conversion**: fast path `x8 = arg − [globals+0x208]; x0 = x8 + [0x2709d040]`.
     The kernel passes the state object **as a raw physical address**; SPTM canonicalizes
     it into the PPL pool VA space. This is the pool whose FTEs SPTM owns.
   - latch CAS-acquire at `state+0x1a` (state+26): `casab w10(=2), w9, [x8]` — acquire
     from latch==2 ("ready") to "in-use".
4. **ep10 body**: requires `context_id == 0xFFFF` at `state+0x18` (u16), then installs
   - `str [state+8]  & 0x3ffffffc000` → TTBAT slot
   - `str [state+0x10] & 0x3ffffffc000` → TTBAT slot
   with a single `dmb osh` between validation and the second store. Release:
   `caslb` back to 2.

### Why OPEN

Everything the monitor consumes at the boundary is kernel-writable:

- the ctx id (ioctl arg buffer),
- the state-object PA (**wrapper+0x20**),
- the magic itself (wrapper+0x18) — the magic check reads kernel heap.

The in-PPL gates (alignment, pool range, FTE, type byte, latch==2, ctx==0xFFFF,
root mask) all validate **contents of PPL-protected memory**, which KRW cannot forge.
But they do not bind the state object to the calling client. An attacker with KRW:

- **confused deputy**: repoint `wrapper+0x20` at *any live* state object (a second
  IOUAT client's), whose type byte, latch, and ctx fields are all legitimately valid.
  ep10 then installs *that client's* roots under the attacker's ctx id — or frees/
  swaps the wrong client's context via ep11.
- the TTBAT-slot-occupied check panics on a non-empty slot, so the ctx argument must
  target a free slot; the roots come from the (PPL-legitimate) swapped object.

The **root values themselves** are not kernel-pass-through: they live in the PPL state
object and are masked to `0x3ffffffc000` (bits [45:14]). The kernel-side ep0 caller
(`0xfffffe000adca934` family, `uat_allocate_tables`/`uat_get_root_table_paddr`
strings receipted in `uat.c`) allocates the PT roots via `0xfffffe000ada3e4c`
(16KB page allocator) and passes them into ep0 INIT_STATE (`0xfffffff0270bb21c`),
which writes `state+8`/`state+0x10` after FTE-type validation in the validator helper
`0xfffffff0270cca20` (FTE type word at `[table+8]`, 16KB alignment, high-range
`(arg>>40)==1` check). So the roots are genuine PPL pool PAs at init time — the seam
is the *selection* of the state object, not the roots' provenance.

**W1a field receipts (exact):**

| Item | Location |
|------|----------|
| ctx id source | ioctl arg, masked `and w1, w21, #0xffff` @ BEE0 handler `0xfffffe000adc9050` |
| state-obj PA | `wrapper+0x20` (kernel heap, KRW-writable), loaded `0xfffffe000adc9084` |
| wrapper magic | `wrapper+0x18`, constant `0xbee5_0001_0004` (also KRW-writable) |
| state context_id | `state+0x18` (u16, must be 0xFFFF at ep10 entry) |
| state latch | `state+0x1a` (CAS-acquire from 2, release to 2) |
| root0 / root1 | `state+8` / `state+0x10`, masked `0x3ffffffc000` |
| owner backref | `wrapper+0x0` (stored by ep0 ioctl caller `0xfffffe000adca934`) |

Kernel-side structs receipted: `adcaa88` tail stores the wrapper backref at
`x21+0x2d8` and inits a `0x194`-byte sub-table at wrapper+0x28; the ep0 caller
stores `{magic, root0_PA}` pair via `stp x8, x21, [x25, #0x18]`.

### Bound

27.0.1 kernelcache only. The corpus has no kernelcache for 27.2.1/27.3.1
(`ls /tmp/opencode/sptm-corpus/27.3.1-24C101/` — sptm/dt only), so whether Apple
later added a binding between wrapper and state object is **not statically
determined here**. The SPTM side (ep10 itself) is unchanged through 27.3.1 (W1b
below), which strongly suggests the kernel side is where any fix would live.

---

## W5a — fw-state global decode

Device read (F20): `[slide+0xb8b2aa0] = 0xf5fffe2416201900`. Fails the
`(>>48)==0xffff` raw-KVA gate.

### Decode

```
value           = 0xf5fffe2416201900
bits[63:48]     = 0xf5ff        (≠ 0xffff → not a raw KVA)
mask 42 bits    -> 0x22416201900
sign-ext bit41  -> 0xfffffe2416201900   ← candidate KVA
```

Cross-checks run:

- **Invariance**: stored bits[47:42] are all ones, so *every* PAC-strip boundary
  from bit 41 through bit 47 yields the same `0xfffffe2416201900`. The decode does
  not depend on guessing the exact PAC width. (Receipt: arithmetic walk of masks
  40/42/44/46/47/48 bits — all converge.)
- **VA family**: candidate bits[63:32] = `0xfffffe24`, same `0xfffffeXX` family as
  the p428-receipted IOUAT globals (e.g. `0xfffffe7511098000`). No static
  contradiction with kernel-heap placement on this slide.
- **Object shape**: the global's store site (IOUAT init tail `0xfffffe000b4233a0`
  region) stores the **raw return** of ctor `0xfffffe000b42397c`, which kallocs
  `0x570` bytes (kalloc tag `0x00041004` via `0xfffffe000ac2deb8`) and PAC-signs
  only its internal vtable (`pacda` at `0xfffffe000b423a2c`). Low bits `0x1900`
  are 256-aligned — consistent with a kalloc bucket object.

### Conclusion

**PAC-signed/packed pointer, decodable to `0xfffffe2416201900` without the key.**
The 42-bit-mask + bit-41-sign-extend recipe is the canonical decode; it is stable
under PAC-width uncertainty. Two honest caveats:

1. The ctor returns an un-PAC'd kalloc pointer and the store is a plain `str` —
   so a stored value with non-`0xffff` top bits is unexpected on its face. Either
   the F20 read path surfaced PAC residue (read-side artifact), or the global is
   repurposed/packed beyond a plain pointer. On-device confirmation requires a
   second read or the PAC key — **static analysis ends at the candidate KVA**.
2. The decode proves the *address recipe*, not object identity. For seam-location
   purposes the stable anchor is the **wrapper magic constant** `0xbee5_0001_0004`
   (build-stable, appears in the ioctl head compare at `0xfffffe000adc8de4`-family)
   — not this global.

---

## W1b — MAP_TABLE / SET_CTX_ID barrier census across builds

Full-extent sync-class census (every `dmb/dsb/isb/sys/tlbi/cas*`, every non-stack
store), same criteria applied to all three builds. Function-relative offsets are
identical across builds; 27.0.1 differs from 27.2.1/27.3.1 only in `__TEXT_EXEC`
base (`0xfffffff0270a4000` vs `0xfffffff0270b4000`).

### ep10 SET_CTX_ID

| Event | 27.0.1 | 27.2.1 | 27.3.1 | fn-rel |
|-------|--------|--------|--------|--------|
| `casab` acquire (state+0x1a latch) | `0xfffffff0270b8154` | `0xfffffff0270c8314` | `0xfffffff0270c8314` | +0x70 |
| `strh` ctx→state+0x18 | `0xfffffff0270b8160` | `0xfffffff0270c8320` | `0xfffffff0270c8320` | +0x7c |
| `str` descriptor | `0xfffffff0270b81dc` | `0xfffffff0270c839c` | `0xfffffff0270c839c` | +0x1f8 |
| `str` descriptor | `0xfffffff0270b81e4` | `0xfffffff0270c83a4` | `0xfffffff0270c83a4` | +0x200 |
| `dmb osh` (sole barrier) | `0xfffffff0270b81e8` | `0xfffffff0270c83a8` | `0xfffffff0270c83a8` | +0x204 |
| `caslb` release ×2 | `0xfffffff0270b8218/0x…22c` | `0xfffffff0270c83d8/0x…3ec` | `0xfffffff0270c83d8/0x…3ec` | +0x234/+0x248 |

### ep2 MAP_TABLE

| Event | 27.0.1 | 27.2.1 | 27.3.1 | fn-rel |
|-------|--------|--------|--------|--------|
| `dmb oshst` | `0xfffffff0270baca0` | `0xfffffff0270cb350` | `0xfffffff0270cb350` | +0x128 |
| `str` descriptor | `0xfffffff0270bacac` | `0xfffffff0270cb35c` | `0xfffffff0270cb35c` | +0x134 |
| `caslb` release | `0xfffffff0270bacc0` | `0xfffffff0270cb370` | `0xfffffff0270cb370` | +0x148 |

(Ep2 walk helper `0xfffffff0270b8d24` extent `0x…b8f98`: zero sync-class
instructions, one non-stack store `str x23,[x3]` at `0x…b8e9c`. Ep2's PT-arg
validator `0xfffffff0270ccbc4` performs range/overflow/FTE-type checks with no
barrier — its protection is the FTE type word, not a fence.)

### Conclusion

- **Byte-identical endpoints across all three builds.** Nothing in the 27.1+
  fix window touched ep2 or ep10's memory-ordering shape.
- **ep10 remains ungated**: two plain descriptor stores separated by a single
  `dmb osh`, no TLBI, no Dekker pairing, no global counter. The CAS latch at
  state+0x1a serializes *concurrent endpoint calls on the same state object* —
  it does not order the TTBAT stores against an external reader (GMMU walk,
  cache flush race). The W1b window (descriptor pair visible half-installed to
  hardware walking TTBAT between the two stores) is unchanged through 27.3.1.
- **ep2 is better-shaped, not safe**: `dmb oshst` (store-release ordering) before
  its single descriptor store, plus `caslb` release — same latch discipline, but
  only one store to order, so the half-installed-pair hazard doesn't apply to it.

---

## Command receipts (representative)

```
# Segment maps (all builds)
python - <<PYEOF  # parse LC_SEGMENT_64 from sptm.dec
# 27.0.1 __TEXT_EXEC VM 0xfffffff0270a4000 fileoff 0xa0000
# 27.2.1/27.3.1 __TEXT_EXEC VM 0xfffffff0270b4000 fileoff 0xb0000
PYEOF

# Endpoint location (string anchors 'sptm_uat_set_ctx_id'/'sptm_uat_map_table'
# + adrp/add xref scan of __TEXT_EXEC):
#   27.2.1/27.3.1 ep10 xrefs 0x...c84a4… -> entry 0xfffffff0270c82a4
#   27.2.1/27.3.1 ep2  xrefs 0x...cb420  -> entry 0xfffffff0270cb228
#   27.0.1 entries: ep10 0xfffffff0270b80e4, ep2 0xfffffff0270bab78

# Full-extent sync census (all three builds, identical criteria):
#   capstone walk from pacibsp to next pacibsp; record dmb/dsb/isb/sys/tlbi/cas*
#   and non-stack str/strb/strh/stp. Tables above are the raw output.

# W1a kernel chain:
#   pmap_iommu_ioctl 0xfffffe000adc8d88; BEE0 handler 0xfffffe000adc9050;
#   ep0 caller 0xfffffe000adca934 (uat.c strings receipted at 0x...adca430-0x...adca4d0:
#     'uat_get_ptep', 'uat_allocate_tables', 'uat_get_root_table_paddr');
#   PT allocator 0xfffffe000ada3e4c; wrapper registrar 0xfffffe000ada3b38;
#   state wrapper alloc/lookup 0xfffffe000adcaa88 (+0x2d8 store, +0x28 sub-table);
#   IOUAT init 0xfffffe000b4231a0; fw obj ctor 0xfffffe000b42397c (kalloc 0x570,
#     tag 0x00041004); IOUAT global cluster 0xfffffe000b8a0290/0x2c8/0x2d0/0x2d8.

# W5a decode arithmetic:
#   0xf5fffe2416201900 & 0x3ffffffffff = 0x22416201900; sign-ext bit41 ->
#   0xfffffe2416201900; mask-boundary sweep 40..48 bits converges.
```

Scripts used (pre-existing, run unmodified or with inline equivalents):
`/tmp/opencode/find_ep10.py`, `/tmp/opencode/sptm_endpoint_dispatch.py`,
`/tmp/opencode/kc_ppl_wrappers.py`, `/tmp/opencode/kc_iouat_globals.py`,
`/tmp/opencode/kc_fw_global_confirm.py`. Inline capstone one-offs for the
census/decode legs (source preserved in this session's shell receipts).

---

## Open bounds

1. Kernel-side seam state on 27.2.1/27.3.1 unknown — no kernelcache in corpus.
2. W5a object identity at `0xfffffe2416201900` unconfirmed without an on-device
   read or the PAC key; the magic constant is the preferred anchor either way.
3. The `+0x138` per-CPU table (ctx flush/registration, indexed
   `base + 0x20 + ctx*24`) is receipted as read-path for ep11-family flush; its
   interaction with the W1a confused-deputy swap (which client's flush slots
   get cleared) is a device-runtime question, not statically decidable.
