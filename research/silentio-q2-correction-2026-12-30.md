# silentIO Q2 correction — the `+0x28` field is CompTime, not addr64; the F43 gadget target was misidentified

**F48 · INTEGRATION (public technique, our decode) · 2026-12-30 night**
Corpus: `/tmp/opencode/smartio/SmartIO.dec` (27,168 insns, 154 syms, plain
arm64). Scripts (this session): `/tmp/opencode/sio_q2_final.py`,
`sio_q2_vtbl2.py`, `sio_q2_close.py`, `sio_q2_x20.py`, `sio_q2_x8.py`,
`sio_q2_tb.py`, `sio_q2_writers.py`, `sio_q2_fnfull.py`, `sio_q2_slot.py`,
`sio_q2_str.py`, `sio_q2_consumer.py`, `sio_q2_dump.py`, `sio_q2_axi.py`.

**Verdict up front: F43's Q2 gadget mechanism is refuted at the field
level.** The `mov x0,<addr>; ret` return-value-redirect reading does not
hold: the callback it targets is a timebase getter, its return value lands
in a timestamp field, and the F43-cited "channel register block" is
owner-statistics bookkeeping. The Q2 seam (patchbay delivery, 0 PAC, SPTM
dispatch blindness) remains valid and target-qualified — but the gadget
target reverts to the **Data-PA fill path** (`+0x18`), i.e. the
`_getDARTMapping` seam F43 §4.1 originally named. Q2 is **reopened** with
a narrower, better-receipted question.

---

## 1. The ring-descriptor layout, pinned by the firmware's own dump function

The Shim debug-dump function (`0x20f8`) prints a ring descriptor field by
field; each `ldr … [x8, #imm]` immediately before the format string
resolves the layout without interpretation:

| Offset | Dump label | Evidence |
|---|---|---|
| `+0x0` | **Owner** (`Owner: 0x%08llx`, str `0x1aa1c`) | `ldr x8, [x8]` @ `0x2204` (desc = `[x19+0x210]`) |
| `+0x8` | Style (`Style: %d`, str `0x1a9c0`) | `ldr w8, [x8, #8]` @ `0x2178` |
| `+0x10` | **Data VA** (`Data VA: 0x%08llx`, str `0x1a9cc`) | `ldr x8, [x8, #0x10]` @ `0x2194` |
| `+0x18` | **Data PA** (`Data PA: 0x%016llx`, str `0x1a9e0`) | `ldr x8, [x8, #0x18]` @ `0x21b0` |
| `+0x20` | Offset (`Offset: 0x%08x`, str `0x1aa2e`) | `ldr w8, [x8, #0x20]` @ `0x2220` |
| `+0x24` | **Length** (`Length: 0x%08x`, str `0x1a9f5`) | `ldr w8, [x8, #0x24]` @ `0x21cc` |
| `+0x28` | **CompTime** (`CompTime: 0x%016llx`, str `0x1aa06`) | `ldr x8, [x8, #0x28]` @ `0x21e8` |

The string block (`0x1a880–0x1aa2e`) is the Shim subsystem's own
(`Fifo size request not valid`, `Configuring Shim %s(%d)…`, `Shim %s(%d)
Timeout!` at `0x1a965` — the string the `0x1c010`-vtable slot fn `0x2090`
references), so the labels are the firmware's own field names.

**`+0x28` is CompTime — a completion timestamp — not an address.**

## 2. The `0x1be8` "notify callback" is the `_RTK_DEV_TIMEBASE` getter

The F43 §4.1 chain — "addr64 is the return value of the stream consumer's
notify callback (`[ring_obj]→vtable+0x18` at `0x1be8`, stored at
`0x1bf8`)" — decodes differently in full context (fn `0x1a00`, the FIFO
stream consumer: byte-copy loop `0x1aec–0x1ba4`, ring indices at
`desc+0x20`):

```
0x1a54  adrp x8, #0x1c000
0x1a5c  add  x8, x8, #0x450      ; &global @ 0x1c450
0x1a74  ldr  x20, [x8]           ; x20 = [0x1c450] — the RTK timebase device
...
0x1bd8  ldr  x9, [x20]           ; vtable
0x1bdc  mov  x0, x20             ; this = timebase object
0x1be8  ldr  x8, [x9, #0x18]     ; timebase method slot
0x1bec  blr  x8                  ; call it
0x1bf0  ldr  x8, [x19, #0x208]   ; the just-completed ring descriptor
0x1bf8  str  x0, [x8, #0x28]     ; desc->CompTime = timestamp
```

`0x1c450` is `_RTK_DEV_TIMEBASE` (symtab, type 0xf — a global device cell
in the RTK device table alongside `_RTK_DEV_WRAPPER_INBOX/OUTBOX`,
`_RTK_DEV_ASC`). The same `ldr obj,[0x1c450]; ldr vt,[obj]; ldr
fn,[vt,#0x18]; blr` idiom appears at **20+ sites** (`0x1950`, `0x1d80`,
`0x2368`, `0x3984`, `0x71f4`, `0x7234`, `0x7284`, `0x72d4`, `0x7320`,
`0x73c8`, `0x7410`, `0x74f4`, …) — it is the firmware's standard
"read the clock" call, and its return value is a time, stored wherever a
timestamp is needed. At `0x1bf8` the where is `+0x28` = **CompTime**.

The concrete vtables installed for this object family (`0x1c000`/`0x1c010`,
install site `0x67c4` in the device-constructor fn) carry slot `+0x18` =
`0x1918`/`0x2090`; `0x2090`'s string reference is `Shim %s(%d) Timeout!`
— timeout/timing machinery, consistent with a timebase class. (The three
vtables whose `+0x18` = `0x44f0` — `0x1c250`/`0x1c2f8`/`0x1c400` — are a
**different** class family; `0x44f0` is `ret`-at-entry, a default-null
slot, and none of them is the timebase object's vtable.)

## 3. The F43-cited "channel register block `0x3370–0x3388`" is Owner-statistics bookkeeping

Full decode of the region (fn `0x2eb0`, the descriptor-completion
consumer; `x25` = ring descriptor):

```
0x3370  ldr  x8, [x25]           ; x8 = desc->Owner (object ptr, +0x0)
0x3374  ldr  w9, [x25, #0x24]    ; w9 = desc->Length
0x3378  ldr  w10, [x8, #0x14]    ; Owner->byte_count
0x337c  add  w9, w10, w9
0x3380  str  w9, [x8, #0x14]     ; Owner->byte_count += Length   (accumulate)
0x3384  ldr  x9, [x25, #0x28]    ; desc->CompTime
0x3388  str  x9, [x8, #0x28]     ; Owner->last_comp_time = CompTime
```

No MMIO programming occurs here — both stores target the Owner object's
own fields (`+0x14` accumulated transfer count, `+0x28` last completion
time; mirror fields of the descriptor's). The pre-`0x3370` path (`0x3364`)
passes `(desc->DataVA, desc->Length)` to `0x143d8` — by its call shape a
VA-range maintenance op (cache clean/invalidate), not address programming.

## 4. What this does to the Q2 gadget

**Refuted:** patch the `0x1be8` callback to `mov x0,<addr>; ret` → the
only effect is a corrupted CompTime (a timestamp field, consumed by
timeout logic and the debug dump). No address flows through it.

**The address fields are `+0x10` (Data VA) and `+0x18` (Data PA).** The
AXI master's address source is one of these — almost certainly **Data PA
(`+0x18`)**, since a DMA engine consumes physical addresses, with Data VA
(`+0x10`) feeding the AP-side cache-maintenance call. The gadget question
therefore reverts to the seam F43 §4.1 originally named before the
return-value detour: **the `_getDARTMapping` producer — whoever fills
`desc->DataPA (+0x18)`** — which is exactly where a patched mapping lookup
turns an existing DMA op into "write to attacker-chosen physical memory."

**Q2 status: REOPENED, narrower.** Remaining static work: decode the
descriptor-fill path (producer side — configure-op handlers around
`0x3050+` and the `_getDARTMapping` consumer), confirm the AXI master
consumes `+0x18`, and locate the exact instruction whose patch redirects
the PA. The F42 delivery geometry (staged patchbay `0x44000`,
`writeBackPatchBay` pre-`copyToTarget`, zero content validation) and the
0-PAC/SPTM-blindness receipts are untouched by this correction — the
seam stands; only the gadget's target instruction moves.

## 5. Honest ledger

- Layout receipts are the firmware's own dump-function decodes — string
  labels cited, `ldr`-offset pairing shown — not inferred (§1).
- The timebase identification is symtab-grounded (`_RTK_DEV_TIMEBASE`,
  20+ idiom sites) and vtable-slot-consistent (§2).
- `0x143d8` is identified by call shape only `(DataVA, Length)` —
  not disassembled this session.
- Which of `+0x10`/`+0x18` the AXI engine actually consumes is
  [OPEN-static] pending the producer decode (§4).
- F43's Q2 doc is annotated in place with a `[CORRECTED 2026-12-30]`
  pointer to this doc; the meeting-notes queue row is updated.

## 6. Q2b resolution — the Data-PA producer is decoded: it is `req->addr + consumed`, zero validation (RX direction)

**F49 addendum (2026-12-30 night, same session).** The [OPEN-static]
producer question from §4 is closed for the RX path — and the answer
moves the trust boundary out of the firmware entirely.

### 6.1 The producer chain (receipts)

The descriptor is built in **fn `0x2bd8`** (RX producer; request source
pinned at entry: `x20 = [dma->+0xc00] + (idx+6)*12`, inbox index at
`+0xc4c`, 12-byte request entries `{u64 addr, u32 len}` — the same RTK
mailbox geometry as the AP→ASC message rings decoded in F37):

```
0x2c5c  bl   0x3cd0              ; compute desc fields from the request
0x2cb0  str  x23, [x26, #0x18]   ; desc->DataPA  = outPA
0x2cd0  str  x21, [x26, #0x10]   ; desc->DataVA  = (bfxil low 12 bits of PA)
0x2cc0  bl   _RTK_mmu_map        ; map pa_page -> va_page, npages
```

**Fn `0x3cd0` — the field computer — is not a translation:**

```
0x3ce4  ldr  x8, [x1]           ; x8  = req->addr       (AP-posted)
0x3cec  ldr  w9, [x0, #0xc50]   ; w9  = dma->consumed   (bytes so far)
0x3cf4  ldr  w10, [x1, #8]      ; w10 = req->len
0x3d00  add  x24, x8, x9        ; PA = req->addr + consumed
0x3d08  str  x24, [x2]          ; *outPA = PA
0x3d04  sub  w23, w10, w9        ; remaining = req->len - consumed
        ... page-boundary clamp (0x1433c = page-size getter), min() ...
0x3d48  str  w8, [x19]          ; *outStatus = 0x41b / 0x2009 / 0x201b
```

No DART lookup, no range check, no validation of any kind: **`desc->DataPA
= req->addr + consumed_offset`, and `_RTK_mmu_map` writes that raw value
into the ASC's page tables as a physical address** (`0x2c9c`: `lsr x0,
x23, #0xc` → PA page; `x1` = VA page; `x2` = page count).

### 6.2 The consumer confirms the direction (receipts)

Fn `0x1a00` (the FIFO stream consumer, §2) copies **from** `DataVA +
Offset` (`0x1a98`: `x23 = [desc+0x10] + [desc+0x20]` — the mapped
attacker-chosen PA) **to** the ASC-local channel FIFO (`0x1adc`: `x8 =
[shim+0x18]->+0x8 + [shim+0x24]`). The byte-copy loop `0x1aec–0x1ba4`
streams `min(avail, remaining)` bytes per iteration. Inbound: AP buffer →
ASC channel.

### 6.3 Consequences for the Q2 gadget

1. **The F43 `mov x0,<addr>; ret` gadget is now doubly dead** — not just
   misnamed (F48: the callback is a clock getter), but unnecessary: the
   address the DMA path consumes was never firmware-computed. It is
   AP-supplied by construction.
2. **The real seam is the request ring, not the firmware.** A KRW-positioned
   attacker corrupting `req->addr` (or the `+0xc50` consumed counter) gets
   the ASC to map an **arbitrary physical address** into its MMU and stream
   that memory's contents into the SIO channel — an **arbitrary-PA read
   primitive with zero firmware patches**, deliverable whenever the channel
   is active. This is strictly simpler than the patchbay-delivery endgame
   (F42), which stays relevant only for firmware-*behavior* modification.
3. **The write direction (TX producer) is [OPEN-static].** The RX producer
   is decoded; whether DMASHIM has an outbound path (ASC→AP desc fill, or
   the SIO-side AXI master consuming `desc->DataPA` from shared memory for
   hardware writes) is one more decode pass. If a TX equivalent exists,
   the same zero-validation request seam is an arbitrary-PA **write** —
   the original Q2 goal, reached without touching the firmware at all.
4. Device-gated dependency unchanged: the channel must be live and the
   request ring KRW-reachable post-boot (feeds Q4's inventory and Q3's
   staging-lifetime question).

### 6.5 TX-hunt receipts (partial — where the next pass starts) — CLOSED same session

The request machinery is now mapped one level up. **Fn `0x3b90`** is the
request pump: pops the next request from the `+0x8d0[i]` ring (indices
`+0x8cc`/`+0x8c8`, cap `#0x1e`) into the `+0xc00` current slot
(`0x3bb8`), also parks it in an 8-deep history ring at `+0xc08`
(`0x3bd0–0x3be8`), cache-invalidates the request's first two pages
(`0x3bf4–0x3c1c`, sizes from `[req+0x3c]`), zeroes the request's
accumulators (`req->+0x14`, `req->+0x18` — `0x3c58`/`0x3c68`), and
re-sums the 12-byte sub-entry `+8` fields into `req->+0x18`
(`0x3c44–0x3c64`). So the request object is a *header with 12-byte
sub-descriptors* — and fn `0x2bd8`'s `req->addr` (`[req+0x0]`, read at
`0x3ce4`) is the header's address field. **Fn `0x4054`** is the dump/log
side of the same ring (request-count arithmetic at `0x4088–0x40b4`).

What was *not* found: any copy loop with `[desc+0x10]`-derived
destination (ASC→AP data movement). The 12-byte sub-entries' `+8` field
(likely a per-sub-entry length, summed into `req->+0x18`) and the
`{u64 addr, u32 len}` reading of fn `0x2bd8`'s inbox entries are the two
competing sub-descriptor layouts — the next decode pass should disambigute
at `0x2c3c` (`umaddl x20, w8, w24, x27` — entry stride 12 from the
`+0xc4c` index) and follow the *style/opcode* dispatch in fn `0x2eb0`
(`[req+2]`: opcodes 1–8 receipted at `0x2ec4–0x2f2c`) to see whether any
opcode drives an outbound data path. If none does, DMASHIM is RX-only in
this image and Q2's write side moves to a different shim or stays with
the F42 firmware-patch endgame.

| Receipt (Q2c) | Source |
|---|---|
| Request pump fn `0x3b90`: pop `+0x8d0[i]` → `+0xc00`, 8-deep history at `+0xc08`, counters `+0x8cc`/`+0x8c8`, cap `#0x1e` | `0x3b98–0x3be8` decode |
| Request = header + 12-byte sub-entries; `req->+0x3c` count, `req->+0x14`/`+0x18` accumulators (zeroed then re-summed) | `0x3c2c–0x3c68` decode |
| Op dispatch on `[req+2]`, opcodes 1–8 receipted, handlers at `0x3af0`/`0x3050`/`0x30e0`/`0x4594`/`0x3194` | fn `0x2eb0` head decode |
| No ASC→AP copy loop found in the `+0xc00` site census | `0x36b4`–`0x412c` dumps (all are pump/dispatch/log, not data movement) |

**Q2c close (same session).** The opcode handlers decode as a control
state machine, not data paths: ops 2/3 (`0x3af0`) are reply/error steps
(`bl 0x4594` with code `0x65`, status transitions on `[shim+0xb4]`, log
strings via `0x19aec`); op 7 (`0x30e0`) is a configure-state transition
tree on `[shim+0xb4]` (states 1→4, 2→`0x38a0`, 3→reply). Combined with
the §6.2 direction receipt (the only data-movement loop in the image
streams **from** the mmu-mapped PA **into** the ASC channel FIFO), the
verdict is: **this shim is a data *ingress* path in this image — no
TX/write data-movement exists in the SmartIO request path.** The
arbitrary-PA **read** (F49) is the receipted primitive; the write side
of the original Q2 goal is **not reachable through this seam** and
reverts to (a) a different coprocessor's DMA shim or (b) the F42
patchbay firmware-patch endgame (firmware-behavior modification —
e.g., patching the ingress copy loop's source or the FIFO drain target
remains the in-image option). Q2 status: **closed for the read
primitive; write side re-scoped to F42 delivery or out-of-image
targets.**

### 6.6 Receipt index (Q2b)

| Receipt | Source |
|---|---|
| Producer fn `0x2bd8`; request = inbox `[dma+0xc00]`, idx `+0xc4c`, 12B entries | `0x2c18–0x2c3c` decode |
| `0x3cd0`: `*outPA = req->addr + [dma+0xc50]`, page-boundary clamp only, status `0x41b/0x2009/0x201b` | full fn decode |
| `_RTK_mmu_map(pa_page, va_page, npages)` consumes PA raw | `0x2c9c–0x2cc0` decode; symtab `0x14758` |
| Consumer copies DataVA+Offset → ASC FIFO (inbound) | `0x1a88–0x1adc` decode |
| TX/write-side producer absent from the `str [x*,#0x18]` co-field census | 44-site scan, co-field filter |

