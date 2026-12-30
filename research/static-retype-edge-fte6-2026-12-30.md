# Static Retype-Edge & FTE+6 Lifetime Decisions — 2026-12-30

**Task:** §8 action-queue item 3 (meeting notes) — the single fact that decides
presscarve's free path: whether `alloc_ptpage → sptm_retype` is receipted on
d23/27.0.1, and whether explicit MTLBuffer dealloc clears the FTE+6 encoding
before pages re-enter the free pool.

**Method:** read-only static decode, `/tmp/opencode/sptm-corpus/27.0.1-24A446/`
(`kernelcache.dec`, `sptm.dec`). No device contact, no builds.

---

## 1. Verdicts (four-part, as requested)

### 1.1 Is `alloc_ptpage → sptm_retype` receipted? — **YES** `[VERIFIED-disasm]`

The kernel-side retype PPL wrapper is `0xfffffe000b47b460`: a plain-`x16`
mailbox call (`mov x16, #1`, no domain movk — the SPTM function-id space, i.e.
`SPTM_FUNCTIONID_RETYPE`) wrapped in the `enter 0x…aba8018` /
`exit 0x…aba8084` trampoline pair. **30 call sites** in kernel `__TEXT_EXEC`.

Register contract at the call: `x0` = page PA, `w1` = old type, `w2` = new type
(decoded from `sptm_retype` head `0xfffffff0270f988c`: `x20=x0` bounds-checked
against phys base/top statics `+0x208/+0x210`; `w23=x1` masked `&0xff` and
checked `<0x44`; `w21=x2` likewise — the type-ID space, 68 entries).

Type constants decoded from the 68-entry type-name table
(`__DATA_CONST` `0xfffffff02701e6b8`, entries `(0x1000<<32)|__TEXT-stroff`),
correcting the earlier session's truncated read:

| type | name |
|---|---|
| 0x09 | SPTM_PAGE_TABLE |
| **0x0b** | **XNU_DEFAULT** (the general free-pool type) |
| 0x12 | XNU_USER_ROOT_TABLE *(not XNU_PAGE_TABLE — earlier decode wrong)* |
| **0x14** | **XNU_PAGE_TABLE** (CPU pmap leaf) |
| 0x16 | XNU_PAGE_TABLE_ROZONE |
| 0x17 | XNU_PAGE_TABLE_COMMPAGE |
| **0x18** | **XNU_IOMMU** (GPU/DART tables) |
| 0x1a | XNU_IO |

The alloc edges, with containing functions:

| edge | site | fn | meaning |
|---|---|---|---|
| `0xb → 0x14` | `0x…ad90ff4` | `0x…ad90814` | CPU pmap leaf-table alloc (`alloc_ptpage` analogue) — XNU_DEFAULT→XNU_PAGE_TABLE |
| `0xb → 0x18` | `0x…ada41dc` | `0x…ada3e4c` | ptd-pool-fed IOMMU/GPU table alloc — XNU_DEFAULT→XNU_IOMMU |
| `0x14 → 0xb` | `0x…ad91058` | `0x…ad90814` | CPU leaf free |
| `0x18 → 0xb` | `0x…ada4444` | `0x…ada426c` | IOMMU table free |

Both alloc edges draw from the general vm free pool and the ptd grow path
zeroes the full 16KB page before linking (F33: `vm_page_alloc`-family
`0x…ad4442c` → aperture KVA `0x…b47ab4c` → `memset 0x…b49f280(kva, 0, 0x4000)`).

**The alloc→retype edge is receipted on this exact build. Presscarve's
premise chain (pool page → in-place retype) stands.**

### 1.2 Does explicit MTLBuffer dealloc clear FTE+6 before pool re-entry? — **NO** `[VERIFIED-disasm]`

This refutes the meeting's *mechanism guess* (F32 prong 1: "the IOUAT teardown
chain plausibly clears the GMMU encoding"). The decode:

**(a) The dealloc/unmap chain only transitions FTE+6 between armed forms.**
The frame-release path `0xfffffff0270b89a4` (the E5-cited TTBAT-recycling
consumer; references `frame_release`/`release_uat_state_object`) resolves the
FTE from the page PA via `0x…ed80c` — the same PA→FTE resolver arithmetic as
retype's own (`[base+0x208/+0x210]` bounds, `paddr>>14 <<4`, frame-table static
`0xfffffff02709d538`), confirming `x0` = the **FTE**. Its CAS
(`cash w17,w16,[x0,#6]` @ `0x…b8b44`) writes exactly two forms:

- counter match → released: `0x4000 | count<<8 | completed-low-byte`
- mismatch → wait: `0xffff8000 | request<<8`

Both set bits 14–15 of the halfword. **Neither is zero.** No other write to
FTE+6 exists anywhere in the unmap/teardown endpoints (ep4–ep9 walked;
ep5 `PFWU_CONTINUE` `0x…b9594` does PTE-or-8 marking + TLBI + flush-slot
writes — **zero FTE writes**).

**(b) The only FTE+6 zeroing site for these page types is `sptm_retype`
itself**, and it runs *after* the drain-gate read. In `sptm_retype`
(`0xfffffff0270f988c`), the metadata-clear block `0x…f9b64–0x…f9bb0`
conditionally zeroes FTE+4..+8, per-type, gated by the **old** type record's
`+0x60` halfword (type records: 0x90 bytes each @ `0xfffffff02709e240`,
`__LATE_CONST`):

- bit4 → preserve FTE+4 (else zero), bit5 → +5, **bit6 → +6**, bit7 → +7, bit8 → +8
- XNU_DEFAULT (0xb) `+0x60 = 0x0f00` → FTE+4..+7 zeroed, +8 preserved
- XNU_PAGE_TABLE (0x14), XNU_IOMMU (0x18), XNU_IO (0x1a) `+0x60 = 0x0000` → all zeroed
- XNU_USER_ROOT_TABLE (0x12) `+0x60 = 0x0030` → +4/+5 preserved, +6..+8 zeroed

So on **every** alloc-side retype (`0xb→0x14/0x18`) the old type is
XNU_DEFAULT → bit6 clear → **FTE+6 is zeroed inside the retype**, but only
after the drain-gate read at `0x…f9acc` has already sampled it.

**(c) Nothing runs between dealloc and pool re-entry for XNU_DEFAULT pages.**
An MTLBuffer's backing pages are XNU_DEFAULT throughout; freeing them back to
the pool is a pure XNU operation (no SPTM retype — same type both sides).
Therefore the armed FTE+6 written by the unmap chain's frame-release CAS
**rides into the free pool unchanged** and is sampled by the drain gate of
whatever alloc-side retype next claims the page.

**Consequence — the drain gate fires on presscarve's pages too.** Retype's
gate at `0x…f9acc–f9ad4`: `ldrh w10,[x19,#6]; ands w11,w10,#0xc000;
b.ne → GMMU TLBI protocol` (`0x…fa32c+`: request bumps, `sys #0,c9,c1,#2` or
all-SIDs `sys #4,c9,c1,#4`, completed bumps — the F4 race surface). Bits
14–15 set (either armed form) → the protocol runs; bits zero → clean path,
no GMMU TLBI. Since dealloc leaves the arming in place, **explicitly-dealloc'd
GPU-touched pages still traverse the GMMU TLBI protocol on the alloc-side
retype.** The meeting's "freed pages retype cleanly: no drain gate" is wrong
at the instruction level.

### 1.3 Retained-reclaim encoding survival — **CONFIRMED (static half)** `[VERIFIED-disasm]`

For the Run-193 geometry (buffers held live, pages reclaimed under pressure):

- **Encoding:** the reclaim path issues *no* UAT unmap at all (the app holds
  the buffer; nothing drives ep6–ep9), so nothing touches FTE+6 between GPU
  map and the next retype. The armed form written at map/teardown-time bookkeeping
  survives trivially — same conclusion as 1.2(b/c), by the stronger route that
  no SPTM teardown code even runs.
- **Translation:** with no unmap, the UAT PTEs stay installed — the GMMU
  translation for the reclaimed PA is **live**, not a stale-TLB remnant. The
  in-flight writer (v102's shader polling its own still-mapped pages) has a
  live path through the retype window.

The *dynamic* half (XNU actually reclaims a still-GPU-mapped anonymous page
without unmapping it, at free ≈ 312 pages) is [CORPUS] — 16e Run 193, never
receipted on T8150; static analysis cannot settle the kernel's reclaim
behavior. The static preconditions are all favorable.

### 1.4 Presscarve free-path verdict (one line)

**Explicit dealloc forfeits the live GMMU translation (ep8/ep9 clear the UAT
PTEs; F23/F24 receipt that post-teardown GPU writes never land) even though
the FTE+6 drain arming survives into the pool — so presscarve's freed pages
race the retype with a dead translation and no in-flight writer, while the
Run-193 retained-reclaim geometry (live translation + armed FTE+6 + pressure
reclaim) is the only free path that reaches the vulnerable retype with a live
translation: presscarve's free path stays dead, and the rebuild must be
retain-and-reclaim.**

---

## 2. Register corrections this decode forces

1. **F32 prong 1's mechanism is wrong; the kill verdict survives on corrected
   grounds.** "IOUAT teardown plausibly clears the GMMU encoding → freed pages
   retype cleanly → no drain gate, no race" — refuted: dealloc does not clear
   FTE+6 (§1.2), and the drain gate *does* fire for explicitly-dealloc'd
   pages. The kill stands on **translation liveness** instead: the unmap
   endpoints clear the UAT PTEs (on-device corroborated by F23/F24's
   canary-refault and zero post-death writes), so there is no live translation
   left to race with; the armed FTE+6 merely makes the alloc retype issue
   harmless TLBIs against an already-unmapped page.
2. **Prior session's type-constant decode corrected:** 0x12 is
   XNU_USER_ROOT_TABLE, not XNU_PAGE_TABLE; 0x14 is XNU_PAGE_TABLE; 0x18 is
   XNU_IOMMU. The `0xb↔0x18` edge is the **GPU/IOMMU table** alloc (ptd-pool
   fed), the `0xb↔0x14` edge the **CPU pmap leaf** alloc — this resolves the
   "w2=0x18 vs type 0x12" confusion in the earlier session's notes.
3. **FTE+6 write-site census (whole image):** armed writes only from the
   frame-release CAS (`0x…b8b44`); zeroing only from retype's metadata-clear
   (`0x…f9b98` strb, +0x60-bit6-gated). No MAP-side (ep4/ep5) FTE+6 writer
   found — the arming is written by the unmap/release bookkeeping, not by
   mapping.

## 3. Limitations / rebuttal items

- The frame-release path `0x…b89a4` has **no direct `bl` callers** (called via
  function table / authenticated pointer); its membership in the ep8/ep9 chain
  rests on the E5-established decode (TTBAT recycling consumer), the
  `frame_release`/`release_uat_state_object` string refs, and the
  krw-callers endpoint table — not on a statically-traced call edge from the
  UNMAP endpoints. One session could close this.
- The PTE-clear inside the ep8/ep9 unmap walker (`0x…b87ac` helper, per-PTE
  work via `blraa` auth-call) was not instruction-receipted this session; the
  translation-death claim leans on F23/F24 device receipts. Flagged for the
  same follow-up.
- Whether XNU's page reclaim under pressure can take a still-GPU-UAT-mapped
  anonymous page (Run 193's dynamic premise) is [OPEN] statically — only a
  device receipt (the rebuilt presscarve v2, retain-and-reclaim) can settle it.

## 4. Evidence index (this session)

- Kernel retype wrapper `0xfffffe000b47b460` (x16=#1); 30 call sites;
  type-immediate pairs enumerated per site.
- `sptm_retype` `0xfffffff0270f988c`: PA bounds (`+0x208/+0x210`), type-ID
  checks (`&0xff < 0x44`), FTE computation `0x…f9924–30` (frame static
  `0xfffffff02709d538`, `paddr>>14 <<4`), drain gate `0x…f9acc–d4`
  (`ldrh [x19,#6]`, bits 14–15), TLBI protocol `0x…fa32c–fa470`
  (all-SIDs `sys #4,c9,c1,#4` @ `0x…fa38c`; per-SID `sys #0,c9,c1,#2,x8` @
  `0x…fa41c`), metadata-clear `0x…f9b64–bb0` (+0x60 bits 4–8).
- Type records @ `0xfffffff02709e240` (`__LATE_CONST`), 0x90 bytes/type:
  class byte +1, transition matrix +0x40, `+0x60` preserve-mask.
- Type-name table @ `0xfffffff02701e6b8`, 68 entries, `(0x1000<<32)|__TEXT off`.
- Frame-release `0xfffffff0270b89a4`: FTE resolve via `0x…ed80c`, counter
  match `0x…b8ac8–dc`, CAS `0x…b8b44` with released/wait forms; post-CAS
  `0x…f02d4(page, 0x18)` — an XNU_IOMMU type-assert path that reads FTE+6
  (`ldrb [x0,#6]` @ `0x…f0344`) and panics on mismatch (fatal formatter
  `0x…10511c`).
- ep5 `PFWU_CONTINUE` `0xfffffff0270b9594`: PTE-or-8 loop, TLBI `0x…b7ed0`,
  flush-slot writes — no FTE writes.
