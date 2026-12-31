# Upstream Terminus socket-mbuf KRW carrier — 31 December 2026

Follow-up to `public-sweep-round4-2026-12-30.md` §1.4/§5. Same provenance
convention: [P] = primary fetched this session (raw blobs from
Revealer-team/Terminus @ `0d25e14`, pushed 2026-12-30 19:42Z).

## 1. What upstream shipped [P]

Upstream Revealer-team/Terminus (public since Dec 25) pushed again the evening
of Dec 30. Beyond the refactor commits ("Cut the KRW core to twenty-five
hundred lines", "Recycle completed RemoteCall workers", "Make the KRW path
direct and readable"), `main` now contains the full **socket-mbuf carrier** —
the same mechanism rowanwang67's A15 receipt described ("only 1 ANE
initialization write, then completely off ANE; reads avg 0.48µs"):

- `sources/krw/krw_socket.m` (36.4 KB) — the entire carrier.
- `sources/krw/krw.m` — carrier is now the *primary* primitive:
  `isPrimitiveActive` = ready && socket carrier active;
  `readAtAddress:` dispatches to `socketCarrierReadAtAddress:`.

## 2. Mechanism (from the source, [P])

**Setup — the only phase that touches the ANE** (bounded: one bulk-read
session, hard 256-read cap, plus 2 ANE writes):

1. `socketpair(AF_UNIX, SOCK_STREAM)`; verify empty rcv queue; save
   SO_RCVBUF/SO_RCVLOWAT (XNU rcv memory limit = 8× byte limit — the six
   saved queue words encode these).
2. `mmap`+`mlock` one aligned 16 KiB app page; write marker
   `0x4d4255464f524947` ("MBUFORIG") at +0x300.
3. Find own `proc` by walking the kernel pidhash (descriptor from the
   profile's `socketPIDHashDescriptor`, ≤16-deep chain).
4. Walk own page tables (proc→task→map→pmap→TTBR, 3 levels), translating each
   level's PA through XNU's **physical-aperture table** (≤64 live ranges,
   `socketApertureTablePointer`) to obtain a kernel virtual alias for the
   locked app page; verify the marker through the alias.
5. Locate the kernel `socket` via proc fd table → fileproc → fileglob → data;
   gate on `socket_debug == 0` and flags compatible with message compression.
6. Install: craft a fake mbuf message header in the app page
   (type=1 MT_DATA, flags=1 M_EXT, external extent pointing back at the page
   alias), **one ANE 64-bit write** to the socket's rcv-tail (+0x90), then one
   `send()` through the socket itself installs all six queue words pointing at
   the fake header; normalize to a steady 8-byte receive count.
7. Verify end-to-end: `recv(MSG_PEEK)` reads the marker through the carrier;
   `send()` writes it via the carrier and it lands in the app page; one
   reversible kernel-scratch write with rollback proof.

**Steady state — zero ANE:**

- **Read**: point `message->data = target`, `length = size`, then
  `recv(fd[1], …)` — the kernel's socket path copies from arbitrary kernel VA
  into userspace. ≤8 bytes per call, never crossing a 16 KiB page.
- **Write**: `length = 0`, `send(fd[0], …)` — append copies userspace bytes to
  arbitrary kernel VA (8-byte aligned); a second 8-byte send restores the
  receive count. Read-back verification on every write, with baseline
  rollback on mismatch.
- **Teardown**: restore all six queue words through the carrier, re-verify
  SO_RCVBUF/RCVLOWAT, close fds, munlock/munmap. Setup failure path does
  word-by-word ANE rollback of only the changed queue words.
- After activation, `activatePrimitive` **quiesces the ANE transport
  entirely** (`aneStopped`).

The craft in one sentence: the kernel's own socket code is conscripted into
treating a locked userspace page (whose kernel alias setup derived by walking
the page tables through the physmap aperture) as a live mbuf, so every
recv/send becomes an arbitrary kernel read/write.

## 3. Impact on the two threads

### 3.1 Terminus transport (Stage B/C slot exhaustion) — direct unblock

Run-90 diagnosis: 14 `cleanRead` ops load ~292 ANE programs; unloads are
async and never finish before Stage B needs slots (~15–20 exist); RemoteCall
socket-connect fails. Upstream's carrier is the exact answer: **ANE is touched
only during bounded setup, then stopped**. Stage A reads and all Stage B/C
RemoteCall I/O can run over the carrier at ~0.5 µs/read with zero program
loads. Action: diff the local fork's `sources/krw/` against upstream
(`07816f7` local vs `0d25e14` upstream) and port the carrier + the profile
fields it needs (`socketPIDHashDescriptor`, `socketApertureCountPointer`,
`socketApertureTablePointer`, `socketDebug`).

### 3.2 SPTM realloc-window experiment — the witness side gets fast

Round-4 §1.2 recorded sptm-lab's pain: per-cycle KRW alias scans were too
slow to use as a race-time witness (~60 s/cycle, 1310 `KRW TRANSPORT
THROTTLE` lines, run 199), forcing hit signaling through a shared MTLBuffer
only. With the socket carrier, KRW reads drop to sub-µs — **live KRW polling
of the raced structures becomes feasible again**. That reactivates our
differentiators at race time (F20–F22 live TTBAT-slot observability; leaf-PTE
checks) instead of post-hoc only.

Design delta for the next experiment [HYPOTHESIS, now cheaper to test]:
- Primary hit flag: keep the MTL4 setAddress-style raw-read oracle
  (zero-KRW in the hot path).
- Secondary: poll the TTBAT slot / leaf PTE for the victim page with
  carrier-based KRW at ~kHz rates between GPU bursts — a "before/after"
  bracket on the retype, which the GPU-side oracle alone cannot give.

## 4. How tricky/blind the race still is

Unchanged in kind, better in calibration. What the public record + upstream
now brackets:

| Element | State |
|---|---|
| Stale-translation window | Public positive: ≥1 s plain release; 100–250 ms `detachBacking`, load-widened (ADAM, T8150) |
| Retype reachability | Public positive: sptm-lab Run 193 `PT_LANDED` under device-wide pressure (t8140) |
| Trigger control | `detachBacking` = explicit, compressed, async-teardown trigger |
| Witness | MTL4 raw-read oracle (64/64) + now sub-µs KRW polls (this note) |
| Pressure condition | Device-wide (free <~100 MB), not single-process; `kern.memorystatus_level` metric |
| **Missing everywhere** | A GPU write in flight against the freed PA **during** the retype window — still unachieved by anyone |

The remaining blindness is on the SPTM side: there is no observable signal
for *when* the retype fires (fire-and-forget `dsb`-only TLBI, per our ep11
decode). But the race is now bracketed — the stale oracle says "before",
the alias/PTE scan says "after", and the window duration has public measured
values. It's a narrow, semi-blind race with calibrated edges, not an
unmeasured one.

## 5. Register deltas

- Round-4 §5 tool-leads list gains one item: **socket-mbuf carrier as
  race-time KRW witness** (hardware-receipted upstream + A15 port; [P]).
- No change to F-series statuses; F23 corroboration unchanged.
- 27.0–27.2.1 applicability only (carrier depends on the living KRW tier and
  its layout fields; 27.3 boundary unchanged).
