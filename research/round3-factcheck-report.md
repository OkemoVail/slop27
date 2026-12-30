# Round-3 adversarial fact-check — kernelcache reachability (R), consumer/determinism chain (C), doc audit (D)

Round-3 independent verification against the decoded binaries
(`/tmp/opencode/sptm-corpus/27.0.1-24A446/{kernelcache.dec,sptm.dec}`,
`27.2.1-24B156/sptm.dec`, `27.3.1-24C101/sptm.dec`, all six `dt.dec`).
No session-record claims were trusted; every verdict below was re-derived
from the binaries this round.

**Bottom line**: the reachability chain's *binary presence* claims (R1, R3,
R4, R5) all survive. The **sandbox-profile claim (R2) is REFUTED as worded** —
this is the round's material correction: `AGXDeviceUserClient` is **NOT**
allow-listed in the ordinary app-tier (`container`) profile, and the
allow/deny direction of the entries the docs cite is not determinable from
the compiled profile blob. One transferred-evidence overclaim (D3) and two
unit/wording nits (F5 wait-value, Dekker timeout unit) also corrected. The
SAPT-ordering, counter-protocol, determinism, and DT-gating foundations
(C1, C2, D1) survived every check.

---

## R — Kernelcache reachability claims (never independently checked before this round)

### R1 — `AGXDeviceUserClient` class + RTTI in AGXG18P kext — **CONFIRMED**

`AGXDeviceUserClient` @ file `0x12810e` with `site.AGXDeviceUserClient`
@ `0x128127`, inside `__PRELINK_TEXT` (file `0x8000`–`0xdd4000`), in the
AGX kext metadata cluster (`AGXCommandQueue`/`AGXSharedUserClient`/
`AGXAccelerator*` strings at `0x127b4a`–`0x12fd29`). Exactly as documented.

### R2 — "allow-listed in compiled-in app-tier sandbox profiles" — **REFUTED as worded (the round's main correction)**

The claim appears in three docs: DISCOVERIES.md §6 line 111, master doc F9
(line 277), chain doc §4 point 1 (lines 135–149). All three say
`AGXDeviceUserClient` is allow-listed in **app-tier** sandbox profiles and
that the class is "designed to be opened by app-context processes."

What the binary actually shows:

1. **There are 8 `AGXDeviceUserClient` occurrences in the kernelcache, not
   5.** Profile-blob hits: `0xb7d423`, `0xb7d48b`, `0xb7daab`, `0xb7e7fb`,
   **`0xb7f573`, `0xc02933`** (the last two are not cited anywhere in the
   docs), plus the R1 RTTI pair.

2. **The profile blob region (`0xb60000`–`0xd60000`) is the Sandbox kext's
   compiled seatbelt profiles** — confirmed: `com.apple.security.sandbox`
   kext strings, "Seatbelt sandbox policy", `seatbelt-profiles`, dozens of
   `Sandbox:` log strings, filter-name tables (`file-read-data` @
   `0xd5171a`, `mach-lookup`, `process-exec`, `iokit-user-client-class` @
   `0xd5249c` and `com.apple.security.exception.iokit-user-client-class` @
   `0xd570f7`).

3. **Profile boundaries were mapped by the entry grammar**
   (`[u16 L=strlen+1][name][00 00 00 00]`; e.g. `AGXCompilerService` @
   `0xbf647a`, `ANECompilerService`, `AAUIViewService` @ `0xd03812`,
   `container` @ `0xb85b32`, `baseline` @ `0xbf3802`). The six AGX hits fall
   in these profiles:
   - `0xb7d423`, `0xb7d48b`: the **AppleInternal xctest-host profile**
     section — `com.apple.dt.xctest.tool`, dozens of `*.xctrunner` bundles,
     `com.apple.internal.fencelog`, `com.example.MultiTaskApp` (an
     AppleInternal *test* app, not a third-party-app profile),
     `AppleKeyStoreUserClient` in the same section with the **identical
     entry encoding** as AGX.
   - `0xb7daab`: the **obliterator/restore tooling profile**
     (`/usr/libexec/mobile_obliterator`, `AppleSEPUserClient`,
     `AppleAPFSUserClient`, `EffaceableStorageUserClient`).
   - `0xb7e7fb`: **AppleInternal test** profile (`AudioToolboxTests_iOS`
     runner, `/AppleInternal`).
   - `0xb7f573`: **Apple-internal apps profile** (`com.apple.metalAR`,
     `com.apple.recorderapp.recorder.iphone`,
     `com.apple.internal.JasperViewer`, `com.Apple.RgbIrTestApp`).
   - `0xc02933`: the **IMTransferAgent daemon profile**
     (`com.apple.imtransferservices.IMTransferAgent` paths in the same
     section).

4. **The ordinary app-tier `container` profile (string section
   `0xb85b32`–`0xb85db0`, bytecode to `0xbf3802`) contains ZERO
   `UserClient` strings — including zero `AGXDeviceUserClient`.** Its only
   iokit-related strings are the two entitlement filters
   `ENTITLEMENT:com.apple.security.exception.iokit-user-client-class` and
   `ENTITLEMENT:com.apple.security.iokit-user-client-class` — the
   container profile gates user-client opens behind an entitlement
   exception, which is the *opposite* of "AGX is allow-listed for apps."
   (Note the master doc's "H11CamInUserClient" list-mate does not even
   exist on this build — it is `H10CamInUserClient` here, and its
   co-occurrence with AGX is again inside the AppleInternal test profiles,
   not an app profile.)

5. **Allow/deny direction of the cited entries is NOT determinable from
   the blob.** The byte before each AGX string (`0x52`) that the docs
   treated as an `iokit-user-client-class` marker is a string-table
   id/backref slot, not a filter opcode: `AppleKeyStoreUserClient` (23
   chars) gets `0x56`, `IOSurfaceRootUserClient` (23) gets `0x56`,
   `AGXDeviceUserClient` (19) gets `0x52`, bundle ids get still other
   values; and duplicate strings appear via literal/back-reference
   encodings (`82 00`/`0f 00` tails). Since `AppleKeyStoreUserClient` —
   which no app can open — appears with the *same encoding* in the *same*
   sections, "same encoding ⇒ allow-listed" would prove too much.
   Resolving direction would require disassembling the Sandbox kext's
   bytecode evaluator, which was not done.

**Corrected wording** (proposed for all three docs):

> `AGXDeviceUserClient` appears as an `iokit-user-client-class` string in
> six compiled-in seatbelt profiles — all Apple-internal (xctest host,
> obliterator/restore, Apple-internal test apps, IMTransferAgent daemon).
> It does **not** appear in the ordinary app-tier `container` profile,
> which gates user-client opens behind the
> `com.apple.security.iokit-user-client-class` entitlement filters. The
> allow/deny direction of the entries is not statically determinable from
> the profile blob. The defensible static statement is: the class is
> compiled in, sandbox-visible by name in several non-app profiles, and
> its openability from a third-party app sandbox is **[OPEN]** —
> resolvable only on-device (or by disassembling the Sandbox kext's
> evaluator).

Consequence for the chain: the master doc's Stage 2 Side A ("your own
Metal app's GPU client teardown") keeps its [HYPOTHESIS] status only if F9
is reworded; the [OPEN — runtime] caveat already in F9 must be widened
from "which selectors are live-exposed" to also cover "whether an
unentitled app can open the user client at all." The refutation of
SlGJNF's negative result stands independently on the R4/R3 evidence
(selectors + IOUAT plumbing), and should not lean on the sandbox-profile
claim. NOTE: chain doc §4 line 144 cites
`com.appleinternal.fencelog`/`com.example.MultiTaskApp` as "ordinary
app-tier profiles" — these are AppleInternal test-host bundles; that is
the specific sentence to fix.

### R3 — IOUAT export-trie symbols + ioctl strings — **CONFIRMED**

All `__ZN26IOUnifiedAddressTranslator…` symbols verified in `__LINKEDIT`
(file `0x4a4f0c7`–`0x4a4f535` region): `gMetaClass`, `superClass`,
`commitUnmapsEv` @ `0x4a4f131`, `prepareFWUnmapEyy` @ `0x4a4f169`,
`getPageTableEntryEy`, `setClientContextIDEjb` @ `0x4a4f1e1`,
`removeClientContextIDEv` @ `0x4a4f260`, `registerTaskForService`,
`createMappingInAperture`, `doMap`, `doUnmap`, `taskDiedEv` @ `0x4a4f514`,
plus `__ZTV26IOUnifiedAddressTranslator` @ `0x4a51093`. Ioctl strings
present with the class: `UAT_PPL_IOCTL_SET_CONTEXT_ID` @ `0xc6b05`,
`UAT_PPL_IOCTL_REMOVE_CONTEXT_ID` @ `0xc6b94`,
`UAT_PPL_IOCTL_PREPARE_UNMAP` @ `0xc6ebd`, alongside
"IOUAT: failed to call PPL ioctl …" strings and the
"task that owns IOUAT object %p has died" / `taskDied` code strings @
`0xc6bf9`. (Minor: the chain doc's "strings around `0xc6ad2`" is the
`setClientContextID` string; the ioctl strings start at `0xc6b05` —
in-range, no correction needed.)

### R4 — selector/teardown signature metadata — **CONFIRMED**

Demangled-signature metadata verified: `IOGPUDeviceUserClient::`
`s_new_command_queue` @ `0x993a11`, `s_delete_command_queue` @
`0x993a8a`, `s_new_resource` @ `0x993b2d` region,
`s_submit_command_buffers` @ `0x993ca4` region, `s_create_io_command_queue`
@ `0x993f2d`, `s_destroy_io_command_queue` @ `0x993fac`,
`s_group_add`/`s_group_remove` @ `0x99442a`/`0x9944a5`;
`AGXSecureGart::unmapFromThisGart` @ `0x1318e1`, `unmapWithAddress` @
`0x131966`, `registerContextID` @ `0x13180a`, `mapInThisGart` @
`0x131867`, plus `init/free/createRestrictedRangeMapping/
getProtectedContext`. The G18
`AGXDeviceUserClient::externalMethod` itself was disassembled at the
rowanwang67-corrected VA `0xfffffe0008509fb4` (file `0x1505fb4`): it
special-cases selector `0x107` (`cmp w1,#0x107`; `csel` a substitute
target) and tail-calls via a PAC-signed GOT slot (`braa` key `0xb352`) —
consistent with the inherited-dispatcher description. The two-table
restricted-entitlement strings exist (`com.apple.private.gpu-restricted` @
`0x99670f`, `com.apple.developer.gpu-restricted` @ `0x996730`), but the
dispatcher's actual target sits behind a chained fixup and its
entitlement gate could not be resolved statically this round —
"table A needs no entitlement" remains [CORPUS/open], not something this
binary alone proves.

### R5 — AGXG18P plist personalities / no `AGXDeviceUserClient` in `__PRELINK_INFO` — **CONFIRMED**

`IOKitPersonalities` in the AGXG18P prelink plist declares
`AGXArmFirmwareMapper` (IOClass, IONameMatch `iommu-mapper,gfx`) and
`AGXAcceleratorG18P` (IOClass, `gpu,t8150` match). All 93
`IOUserClientClass` values across `__PRELINK_INFO` were enumerated: **no
AGX/GPU user-client class is declared via `IOUserClientClass` anywhere**,
and `AGXDeviceUserClient` has zero occurrences in `__PRELINK_INFO`. Per
AGENTS.md gotcha 8 this absence proves nothing either way (user clients
instantiate on `IOServiceOpen`) — but the docs should not cite plist
absence as positive evidence, and currently they don't. No correction
needed; recorded as verified-presence/verified-absence.

---

## C — Consumer/determinism chain (SPTM 27.0.1 disassembly)

### C1 — Does the frame-release TTBAT rewrite matter to GPU translation validity? — **CONFIRMED (with a corrected value detail)**

The frame-release function (`frame_release` @ `0xfffffff027012b85`,
`release_uat_state_object`; entry `0xfffffff0270b89a4`) was re-disassembled
in full. Confirmed, exactly as documented: it iterates 16 KB-strided
frames, reads the global counter pair (`ldr x15,[x25,#0x1f8]`;
`ldrh w15,[x15,#0x102]` @ `0x…b8ac8`), compares request low byte vs
completed high byte (`cmp w16, w15, lsr #8` @ `0x…b8ad8`), and **gates the
CAS rewrite of the descriptor halfword `[x0,#6]` @ `0x…b8b44` on the
match**, retrying on CAS failure.

Correction to the *values* (both docs describe them wrong): the mismatch
"wait" value is **`0xffff8000 | request<<8`** (built at `0x…b8ab4`), not
`0xffffff00`; the match value is
**`0x4000 | count<<8 | completed-low-byte`** (built at `0x…b8ab8` +
`0x…b8b24`), i.e. the "released" descriptor keeps the per-page count and
SID fields — it is a *re-armed, observed* descriptor, not a zeroed one.
The safety-relevance conclusion (F5: the false "done" gates a real
descriptor-reuse decision, not telemetry) **survives** — the counter-match
gate is the load-bearing part, not the specific bit pattern.

Consumers of the rewritten halfword were located: the io-filter range
checker (`ldrh [x,#6]` @ `0x…dfc8c`/`0x…dfdec`, asserting
`io_filter_entry->offset/length` — the FTE+4/+6 halfwords are
offset/length of a physical-address window), the window walker at
`0x…e80b4` (stride-8 entries, both halfwords summed against `0x4000`), the
gate at `0x…ecaa4` (`cbnz` on the halfword), the address-decode bit-tests
at `0x…fc568`, and retype's invariant check @ `0x…f9acc`. So the rewritten
halfword is consumed by real PA-window logic on later accesses — the
C1 answer ("the rewrite matters to translation validity") is CONFIRMED at
the consumer level, with the corrected value semantics above.

### C2 — Frame-release counter base identity — **CONFIRMED**

Frame-release's counter access is
`ldr x15,[x25,#0x1f8]` with `x25 = adrp 0xfffffff02709e000`
(`__LATE_CONST`); `remove_ctx_id` uses
`ldr x8,[x21,#0x1f8]` with `x21 = adrp 0xfffffff02709e000`; retype uses
`ldr x11,[x12,#0x1f8]` from the same page. **All three read the same
per-CPU config pointer — same structure, same counter region.** The
producer/consumer oracle coupling is real.

---

## D — Doc audit

### D1 — Address spot-checks (12+ load-bearing addresses re-derived) — **CONFIRMED, two nits**

- `remove_ctx_id` entry `0xfffffff0270b7ab0` (pacibsp), request bump
  `ldaddb` @ `0x…b7bac` (offsets `+0x82+sid*2` verified), TLBI
  `sys #0,c9,c1,#2` @ `0x…b7c08`, `dsb oshnxs` @ `0x…b7c0c`, completed
  bump `ldaddb` @ `0x…b7c30` — **all exact**, and the completed bump is
  unconditionally after only the bare `dsb` (F4/E1 re-confirmed).
- Retype all-SIDs path: request bumps `0x…fa354–370` (offsets
  `0x82..0x100` step 2 — arithmetic verified), global request @
  `0x…fa380`, TLBI `sys #4,c9,c1,#4` @ `0x…fa38c`, completed bumps
  `0x…fa398–3c8` — **exact**.
- SAPT PAI-CAS block `0x…f9dbc–f9e48` (PAI base `+0x198`, `casb` loop,
  proprietary encodings `0x00201328`/`0x00201401` @
  `0x…f9e64`/`0x…f9e6c` + `dsb oshnxs`) — **exact**, still straight-line
  before the counter/TLBI sites.
- 27.2.1 fixed `remove_ctx_id` @ `0xfffffff0270c7acc`: Dekker block shape
  matches §3 of the verification doc line-for-line (`+0x208` per-CPU
  base, `+0x81` gate @ `0x…c7c30`, gate-byte CAS @ `0x…c7ca0`,
  my-flag/peer-flag/turn @ `0x…c7cb0–c7d6c`, `stlurb` release @
  `0x…c7d74`, TLBI-verification MMIO read `0x…c7d40–c7d5c`).
- **Nit 1 (timeout unit)**: the Dekker timeout is **200,000 nanoseconds
  (200 µs)**, printed by
  `%s: UAT Dekker lock acquisition timed out after %llu ns (spun for %llu
  cycles)` (`uat_dekkerlock_lock`, string @ `0xfffffff027005b4b`). The
  spin deadline is `cntvct + cntfrq/5000` (the umulh magic
  `0x000D1B71758E2197` implements **division by 5000**, not "/8" as the
  verification doc §3 says). At 24 MHz that is 4,800 ticks. The
  200,000-vs-15,680 refutation stands; the unit "ticks" is wrong (it's
  ns) and the magic's divisor annotation is wrong (/5000, not /8).
- **DT gating re-verified from scratch across all six builds**:
  `issue-gmmu-tlbis-at-retype` present with value `1` in every d23ap DT
  (27.0.1, 27.2b1, 27.2b3, 27.2.1, 27.3, 27.3.1);
  `verify-gmmu-tlbis-at-sync` present with value `1` **only in 27.2b3**
  and absent in all others; `uat-enforce-gpu-carveout` present with value
  `0` everywhere (so the F2 note "flag==1 path walks GPU VA
  0x1000000000–0x6000000000" describes dead code on this device — docs
  already say the value is 0, consistent). The parser-zeroing instruction
  `strb wzr,[x22,#0x81]` @ `0xfffffff0270cc240` (27.2.1) — **exact**.
  DISCOVERIES.md §5 is CONFIRMED as written.

### D2 — DISCOVERIES.md rounding-up language — **OVERCLAIM-NEEDS-REWORDING (§6 line 111 and the closing line)**

- §6 line 111 "allow-listed in compiled-in app-tier sandbox profiles …
  the class is designed to be opened by app processes" — **REFUTED as
  worded** (see R2). Fix per the corrected wording above.
- The closing one-liner "whose trigger is reachable from an app sandbox"
  inherits the same overclaim; soften to "whose trigger is compiled in
  and sandbox-visibility is established for Apple-internal profiles;
  app-sandbox openability [OPEN]".
- §6's other bullets (teardown chain compiled in; `taskDied` trigger)
  are CONFIRMED per R3/R4.

### D3 — Transferred-evidence overclaim (chain doc §5 candidate 1, line ~315) — **REFUTED as worded**

Chain doc §5, candidate 1, requirement (a): "the ctx-teardown TLBI must
actually miss (**the 93.75%-trigger data says it does**)." The 93.75%
(30/32) figure was measured (AzozzALFiras, A18 Pro/d94ap) against the
**retype** path — `krw-gmmu-paths.md` line 164 says so explicitly ("race
between GPU reads and kernel **retype**"). It says nothing about whether
the **ctx-teardown** TLBI misses. The master doc does **not** repeat this
phrase (Stage 3/F6 correctly attribute the 0/64 to the retype path), so
the correction is needed **only in the chain doc**: annotate
in place per repo convention:

> `[CORRECTED 2026-12-30: the 93.75% trigger rate was measured on the
> retype path (A18 Pro); it is not evidence that the ctx-teardown TLBI
> misses. Whether the ctx-teardown TLBI misses is unmeasured — the
> requirement stands as a hypothesis.]`

While in §5, note the master doc's Stage 3 heading ("it is a delay scan,
not a lottery") is *derived* from F4/F5/F7 and does not depend on the
93.75% figure — it survives; only the chain doc's parenthetical needs the
annotation.

### D4 — F9 register row (master doc) — **CONFIRMED with the R2 rewording**

F9's evidence bullets 2–5 (selectors, gart teardown, IOUAT symbols,
taskDied) all verified (R3/R4). Bullet 1 needs the R2 rewording and the
status tag should move from `[VERIFIED static]` to
`[VERIFIED presence; sandbox-direction OPEN]`.

---

## Summary verdict table

| Claim | Verdict |
|---|---|
| R1 AGX class/RTTI in AGXG18P @ 0x12810e | **CONFIRMED** |
| R2 "allow-listed in app-tier profiles / designed for app processes" | **REFUTED as worded** — hits are Apple-internal/xctest/obliterator/daemon profiles; container profile has zero UserClient strings and entitlement-gates UC opens; direction not statically determinable; 2 uncited hits (0xb7f573, 0xc02933) |
| R3 IOUAT export symbols + UAT_PPL_IOCTL strings | **CONFIRMED** |
| R4 selector/Gart signature metadata; externalMethod shape | **CONFIRMED** (entitlement-gate of dispatcher unresolved — stays [OPEN]) |
| R5 AGXG18P personalities; zero AGXDeviceUserClient in plists; 93 IOUserClientClass values non-GPU | **CONFIRMED** |
| C1 frame-release CAS gates descriptor reuse on counter match; halfword consumed by PA-window logic | **CONFIRMED** — values corrected: wait = `0xffff8000\|req<<8` (not `0xffffff00`); released = `0x4000\|count<<8\|completed` |
| C2 same per-CPU config (`[adrp 0xfffffff02709e000,#0x1f8]`) in remove_ctx_id, frame-release, retype | **CONFIRMED** |
| D1 spot-checked addresses (12+) | **CONFIRMED** — Dekker timeout is 200,000 **ns** (not "ticks"); magic divisor is 5000 (not "/8") |
| D2 DISCOVERIES.md §6/"reachable from an app sandbox" | **OVERCLAIM-NEEDS-REWORDING** (R2) |
| D3 chain doc §5 "93.75% says the ctx-teardown TLBI misses" | **REFUTED as worded** — transferred evidence; annotate in chain doc only |

## Required corrections (ranked)

1. **R2 rewording** in `DISCOVERIES.md` §6, master doc F9 (+ register row),
   and chain doc §4 — the "app-tier allow-list" claim must become
   "present in Apple-internal profiles; absent from the container
   profile; direction and app-openability [OPEN]."
2. **D3 annotation** in `research/sptm-jailbreak-chain.md` §5 candidate 1
   (the 93.75% parenthetical) — transferred-evidence correction, chain
   doc only.
3. **F5 value correction** in master doc F5 and
   `sptm-binary-verification.md` §2 consumer paragraph: mismatch value is
   `0xffff8000|request<<8`, not `0xffffff00`; match value carries the
   completed count in its low byte.
4. **Timeout unit** in `sptm-binary-verification.md` §3: 200,000 ns;
   umulh magic divides by 5000 (not /8).
5. Optional: add the two uncited profile hits (`0xb7f573`, `0xc02933`)
   wherever the profile evidence is listed, with their profile
   identifications (Apple-internal apps; IMTransferAgent).
