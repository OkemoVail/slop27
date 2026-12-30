# Public KRW primitives and kernel exploits relevant to iOS 27.0.1 / iPhone18,4 (A19 Pro / T8150)

**Date of research:** 2026-12-30
**Scope:** Read-only public research (websearch/webfetch). No exploit development, no testing, no firmware downloads. Report only.
**Target:** iOS 27.0.1 (build 24A446), iPhone Air (iPhone18,4), Apple A19 Pro (T8150), arm64e — for a KRW-based attack-surface analysis feeding an SPTM race analysis.

## Provenance labels used

- **[P] Primary, directly fetched** — content retrieved and verified directly from the origin (Mastodon REST API, GitHub repo README, Apple support advisory pages).
- **[X] Search-index excerpt** — quote or paraphrase surfaced via websearch results (e.g., X/Twitter posts, news articles); original not fetched directly. Wording may be truncated or re-rendered by the index.
- **[C] Self-reported claim** — author/project claim in a third-party repo or post, not independently verified and not part of an upstream tested matrix.

---

## Executive summary

| Primitive / exploit | Type | Versions (public claim) | A19 / iPhone18,4 status | SPTM bypass included? | Status |
|---|---|---|---|---|---|
| **Terminus** (Revealer Project / 0xjohnny) | ANE kernel read/write | iOS 27.0–27.2.1 | **Yes in principle** (range covers 27.0.1); official tested matrix covers iPhone 18 Pro (iPhone19,2) on 24A446 but **not** iPhone18,4; unofficial iPhone Air profiles exist | **No** (explicit: "krw exploit only") | **Public code** (GPL-3.0, published ~Dec 25, 2026) |
| **Calif kernel exploit** (pwnlambda / Anna Groza) | KRW (claimed) | iOS ≤27.0.1 demonstrated (iPhone 18 Pro, Hexacon Oct 16) | Demonstrated on A19-class (iPhone 18 Pro) hardware | **No** (per opa334: "does not use an SPTM bypass") | **Private demo only** — never released; no writeup |
| **momentarius** (staturnzz/TheRealClarity) | PPL/SPTM bypass | A12/A13: iOS 16.6–18.7.1, 26.0–26.0.1 | **N/A** — A12/A13 only | Yes (it *is* one) | Public repo, minimal docs; integrated in Dopamine 3.0 |
| **Titan** (alfiecg24) | PPL/SPTM bypass | A14–A17: iOS 16.1–17.4 beta 3 | **N/A** — A14–A17 only | Yes (it *is* one) | Public repo, integrated in Dopamine 3.0 |
| CVE-2026-113928 (APFS OOB write, Jacob Hazak) | Advisory-level kernel write claim | fixed in 27.3; absent ≤27.2.1 | Bug present on 27.0.1 (advisory "iPhone 11 and later") | n/a | **Advisory only** — no PoC, no public description as KRW |
| CVE-2026-145426 (AVEVideoEncoder OOB write, Groza/Belman) | Advisory-level "write kernel memory" | fixed in 27.3; absent ≤27.2.1 | Bug present on 27.0.1 (advisory "iPhone 11 and later") | n/a | **Advisory only** — no PoC; likely related to Calif's unreleased work (inference) |

**Bottom line for the SPTM race analysis:** the only publicly available KRW primitive covering iOS 27.0.1 is **Terminus**. It is public code, achieves KRW (not code execution, not an SPTM bypass), and its supported range (27.0–27.2.1) includes 27.0.1 on A19-class hardware. It satisfies the "attacker has kernel read/write" prerequisite; the SPTM boundary itself remains intact and is exactly the remaining gap. There is **no public SPTM/PPL bypass for A19 on any version** — momentarius (A12/A13) and Titan (A14–A17) both stop well short of A19/iOS 27.

---

## 1. opa334's Mastodon posts (verified primary)

Method: fetched `https://infosec.exchange/api/v1/accounts/109536372445845756/statuses?limit=40&exclude_reblogs=true` and one `max_id` pagination page (`max_id=117712415040769930`), covering roughly Aug 2026 → Dec 24, 2026. All quotes below are **[P] directly fetched from the public REST API**.

### Dec 24, 2026 — 17:50 UTC (id 117842550097451424)
> "While many interesting things will probably release in the coming weeks and jailbreaking will feel somewhat alive again, with the amount of severe bugs appearing left and right I'm wondering whether I can even recommend anyone to jailbreak anymore..."

(General state-of-the-scene; confirms expectation of near-term releases, no specifics.)

### Dec 15, 2026 — 21:20 UTC (id 117792415480583228, edited Dec 16) — the "December 15 post"
> "**Jailbreak Updating Advice:** If you are on A12Z/A13: You can update to 27.2.1 if you want. If you are on A14+, stay where you are."

This is the A14+ limitation post: opa334's guidance implies the new kernel exploit (Terminus) plus momentarius is the viable path for A12Z/A13 on 27.2.1 (i.e., Dopamine integration is foreseeable for those chips), while A14+ — which includes A19 — has no public SPTM bypass and gains nothing from updating. **Note:** the post itself does not name the exploit or momentarius; the connection is contextual from the Dec 14 post and the Nov 3 post below.

### Dec 14, 2026 — 16:54 UTC (id 117785706302765826)
> "The kernel exploit showcased by johnnys team will most likely be able to be backported to earlier versions, do not panic upgrade to 27.2.1, especially not on A14+."

Confirms opa334's assessment of the Revealer/0xjohnny exploit: backportable to earlier versions (which in practice happened — range later corrected to 27.0–27.2.1), and explicitly not a solution for A14+.

### Nov 3, 2026 — 18:34 UTC (id 117553947632435234) — Calif + momentarius integration statement
> "It looks like Calif's kernel exploit will drop within the week. I will be able to add support for up to the version it supports for A12/A13 devices to Dopamine pretty quickly using momentarius, but A14+ still needs the n-day SPTM bypass. Also I believe the SPTM bypass to be above the silicon ceiling in that I don't think an LLM will be any help with it..."

**[P]** This is opa334's clearest integration commitment: fast Dopamine support for A12/A13 via momentarius once a kernel exploit lands; A14+ (including A19) blocked on a (then nonexistent) public SPTM bypass. This post was about Calif's exploit; Calif's exploit never dropped (see §2).

### Nov 3, 2026 — 22:14 UTC (reply, id 117554809583926503)
> "It patched one but we don't have it" (re: whether an iOS update patched an SPTM bypass opa334 referenced — the 27.2 Beta 3 SPTM bypass rumor; see his Oct 31/Nov 3 posts about "an SPTM bypass patched in 27.2 Beta 3" being "unrelated" to Calif's chain and "allegedly incredibly cursed").

**[P]** Confirms: an SPTM bypass existed as a private/rumored n-day patched in 27.2 Beta 3, but the scene (opa334 included) does not have it publicly. Not usable for a public A19 analysis.

### Oct 31 / Nov 1, 2026 — vocabulary and "Kernel R/W now" posts
> "KRW + non native code exec (Calif/Ikotas Labs): 'Quasi' Jailbreak" (Oct 31, edited Nov 12) **[P]**
> "With everyone and their mum apparently having Kernel R/W now... just PR the exploit into Dopamine. And tbh I don't really care if your exploit is written by AI aslong as it gives Dopamine stable kernel R/W." (Nov 1) **[P]**
> "This is of course referring to A12/A13 which need just a Kernel exploit for a full jailbreak due to having hardware PPL/SPTM bypasses." (Nov 1 reply) **[P]**

### Coverage limit
Across both fetched pages (Aug 7 → Dec 24, 2026), **opa334 did not post**:
- any confirmation that Terminus has been integrated into Dopamine (as of Dec 24; Dopamine remains on 3.0.13 per a third-party X roundup **[X]**),
- any post naming "Terminus" explicitly,
- any post addressing the iPhone Air / iPhone18,4 / A19 Pro specifically,
- any post stating Terminus supports 27.0.1 (the Dec 14 post only says "backported to earlier versions" is likely).

The Dec 15 advice post is the closest statement about A14+/A19 implications, and it is advice (stay where you are), not an integration announcement.

---

## 2. The kernel exploit: Terminus (Revealer Project / 0xjohnny)

### 2.1 The announcement — X posts, Dec 14, 2026 **[X]**

Search-index excerpts of johnny (@0xjohnny) on X (status 2132525536609988844 and related):
> "Introducing Terminus: an iOS kernel read/write exploit supporting 27.1–27.2.1, tested on iPhone 11 through iPhone Duo (!) A @Revealer_us effort by @0xjohnny, with @forcequitOS..."

> "To be abundantly clear, this is a krw exploit only. We do not have an SPTM bypass."

> "We can most likely backport this to earlier versions of iOS, so there's no need to rush to 27.2.1. If you're waiting for a full jailbreak w/ SPTM bypass, the guidance remains, stay on the lowest [version]..."

Key facts from the announcement (as reported): KRW only, explicitly **no SPTM bypass**; initial range 27.1–27.2.1, later corrected (per nextjailbreak **[X]**, via the project's Dec 15 correction) to **27.0–27.2.1**.

### 2.2 The public code — Revealer-team/Terminus on GitHub **[P]**

Fetched `https://raw.githubusercontent.com/Revealer-team/Terminus/main/readme.md` directly. Verified facts:

- **What it is:** "Terminus is an Apple Neural Engine kernel read/write primitive supporting iOS 27.0 through 27.2.1." Public code, published ~Dec 25, 2026 UTC (per threatlandscape/techfeatured **[X]**; repo live when fetched).
- **Bug class:** ANE HWX model parser — "ANE models describe their inputs and outputs as numbered planes"; through 27.2.1 the parser "trusted the plane ID supplied through property 0x581 without checking it, then used that number to index tables in kernel stack and heap memory" (techfeatured **[X]**). Fixed in **iOS 27.3 beta 1 (24C5037i)** "by rejecting plane IDs above 3."
- **Primitive:** ANE operations redirect a `host_statistics64` cache for kernel reads and compose kernel writes; KASLR slide recovered from freed kernel-stack pages leaked via a truncated LZFSE `bvxn` stream (that LZFSE disclosure is also fixed in 27.3). Per-call granularity at most 8 bytes within one 16 KiB kernel page.
- **KRW vs code execution:** KRW only. The bundled Demo shows "RemoteCall access to" SpringBoard (a persistent overlay), not arbitrary kernel code execution, and no SPTM defeat.
- **Official tested device/build matrix [P]:** iPad mini (A17 Pro) 27.2.1/24B156; iPhone 11 27.2.1/24B156; iPhone 11 Pro 27.2.1/24B156; iPhone SE 2 (iPhone12,8) 27.0.1/24A446 and 27.2.1/24B156; **iPhone 18 Pro (iPhone19,2) 27.0.1/24A446**; iPhone Duo (iPhone19,4) 27.1/24A94425.
- **Not affected:** "iOS 26.x and iOS 18.x are not susceptible to this bug" **[P]**.
- **Support model:** "Support is tied to an exact device and OS build, not an iOS version alone" — each target needs derived offsets, ANE subtype/HWX templates and a profile. Unknown combinations fail before the exploit starts.
- **Credits [P]:** 0xjohnny (ANE kernel exploit), @ecc521 (KASLR slide resolver), forcequit (RemoteCall), htrowii (ANE research), weezerOSINT (facilitation/Zword).
- **License:** GPL-3.0 "with exceptions to Dopamine and any open-source, MIT licensed forks derived from Dopamine" — i.e., designed to be integrable into Dopamine (techfeatured **[X]** calls the carve-out "the tell").
- **CVE linkage:** none named by the project. Apple's 27.3 advisory lists two Neural Engine OOB writes (CVE-2026-132465, CVE-2026-113923) and two Compression kernel-disclosure bugs; third parties (threatlandscape **[X]**) call the linkage inference only, "not a confirmed link."

### 2.3 iPhone Air (iPhone18,4) applicability

- **Upstream Terminus does not ship an iPhone18,4 profile.** Its tested matrix has no iPhone Air row **[P]**. iPhone 18 Pro (iPhone19,2) on 24A446 is the closest officially validated A19 Pro-class target — same SoC family and same build (24A446), but a different device, kernelcache and (per the fork below) different ANE interface naming.
- **Unofficial iPhone Air port — Cheese333334/terminus-iphone-air [C]:** created 2026-12-27; provides iPhone Air profiles for 27.0 (24A437), **27.0.1 (24A446)**, 27.2 (24B119), 27.2.1 (24B156), derived statically from the four iPhone Air kernelcaches. Claims: "iOS 27.0.1 (24A446) has been validated on an actual iPhone Air: the arm64e Demo (and the KRW/KASLR initialization it performs) completed successfully" (2026-12-27). Also notes the iPhone Air's ANE driver as `com.apple.driver.AppleH16ANEInterface`, HWX CPU subtype 10. Self-reported, single maintainer, not upstream-verified; only 24A446 claimed on-device, other builds "static-derived only."
- **Third-party research repo — Zichao-xu/ADAM, docs/PROGRESS_A19_IOS27.md [C]:** claims a working chain on a physical iPhone Air on iOS 27.0 (24A437) built from "Terminus ANE KRW, ported to iPhone18,4," including KASLR recovery, KRW, filesystem sandbox escape and "borrowed root" execution — while documenting that SPTM/AMFI still block trustcache appends, direct ucred overwrite, and posix_spawn of unsigned binaries. Self-reported, not upstream-verified. Notably it also states: "there is no public full jailbreak for iOS 27 on any device, and no public jailbreak of any iOS version for A18/A19 devices. The Terminus authors [']... public offset table did not include iPhone18,4."

**Assessment for iPhone18,4 on 27.0.1:** the underlying ANE bug is in the 27.0.1 range and the device is within the "iPhone 11 and later" advisory scope of the Neural Engine fixes; upstream-tested A19 Pro hardware (iPhone 18 Pro, same build 24A446) demonstrates the primitive on the SoC generation; but iPhone Air support specifically exists only as unofficial, self-reported profiles **[C]**. Treat "Terminus works on iPhone18,4/27.0.1" as a well-supported but not upstream-verified claim.

---

## 3. momentarius and Titan — bypass primitives, and why they don't reach A19/27.0.1

### momentarius (staturnzz & TheRealClarity) **[P]**
- Repo: `github.com/staturnzz/momentarius` (fetched). README is one line: "A12/A13 PPL Bypass by me and Clarity. More info to follow soon." MIT license, created 2026-08-07. Minimal public documentation.
- Dopamine 3.0 release notes (fetched directly from GitHub, **[P]**): "Add momentarius PPL bypass by @staturnzz and @TheRealClarity, introduces support for **A12/A13 devices running 16.6 - 18.7.1, 26.0 - 26.0.1**."
- Apple Wiki (**[X]** search excerpt): describes it as "an effectively unpatchable Page Protection Layer (PPL) and Secure Page Table Monitor (SPTM) bypass for A12 and A13 SoCs," used in Dopamine.
- opa334's POC2026 talk (YouTube, **[X]** auto-transcript excerpt): A12/A13 have hardware PPL/SPTM weaknesses, so "a kernel exploit is enough for a jailbreak on its own" on those chips.
- **Relevance to A19: none.** It is a bypass, not a KRW primitive, and it is chip-specific to A12/A13. Its role in the 27.0.1 picture is only via opa334's plan: KRW exploit (Calif's, later Terminus) + momentarius ⇒ Dopamine support for A12/A13 on 27.x. It does nothing for iPhone18,4.

### Titan (alfiecg24) **[P]**
- Repo: `github.com/alfiecg24/Titan` (fetched, full README). "Titan is a PPL & SPTM bypass for iOS 16.1 - 17.4 beta 3, supporting **A14 - A17**," based on the Rocket exploit from the Coruna in-the-wild kit; gains AGX coprocessor code execution, stages a microPPL bypass (abusing AGX hibernation TTBR restore), then writes a self-referencing page-table entry for a "full defeat of PPL & SPTM." Requires `kalloc`/`kmap` secondary primitives. microPPL part patched in 17.4 beta 4; AGX instruction PAC added in iOS 18.1 beta 4. "Available to use in Dopamine 3.0 and newer on supported devices."
- Dopamine 3.0 notes (**[P]**): "Add Titan PPL/SPTM bypass by @alfiecg24, introduces support for all devices running 16.5.1 - 17.3.1."
- **Relevance to A19/iOS 27.0.1: none.** Ends at A17 / 17.4 beta 3, and its AGX primitives were PAC-hardened in iOS 18.1+. It is the public illustration of *what an SPTM bypass looks like*, not a usable one for the target.

**Gap confirmed by both repos + opa334's Nov 3 post [P]: there is no public SPTM/PPL bypass for A14+ on anything above 17.3.1, let alone A19 on 27.0.1. The only A19-adjacent SPTM bypass is the private, "incredibly cursed" one patched in 27.2 Beta 3, which the public scene does not have.**

---

## 4. The two CVEs (fixed in 27.3, present on 27.0.1)

Both appear in Apple's "About the security content of iOS 27.3 and iPadOS 27.3" (support.apple.com/en-us/150141), fetched via search excerpts of the advisory pages **[P-advisory]** (advisory text verified across the iOS 27.3, 26.7.4, macOS, tvOS and visionOS advisories, which carry identical CVE entries).

### CVE-2026-113928 — APFS out-of-bounds write
- Advisory text: "An out-of-bounds write was addressed with improved input validation. CVE-2026-113928: Jacob Hazak from Zero-Defense Labs." Listed under **APFS**, "Available for: iPhone 11 and later..." Impact (per sibling platform advisories): "unexpected system termination or **write kernel memory**." Fixed in iOS 27.3 / 26.7.4 and counterparts (released 2026-12-14).
- **Public description as a KRW primitive for ≤27.0.1? No.** Advisory-only. No PoC, no writeup, no tool located in any search. The researcher has no public iOS KRW publication surfaced by this research. Since 27.0.1 predates the 27.3 fix, the bug is presumptively *present* on 27.0.1 (it affects "iPhone 11 and later," which includes iPhone18,4), but exploitability (attacker-controlled write, addressability, reliability) is entirely unevaluated in public. Status: **advisory claim only.**

### CVE-2026-145426 — AVEVideoEncoder out-of-bounds write
- Advisory text: "An out-of-bounds write issue was addressed with improved input validation. CVE-2026-145426: **Anna Groza (@pwnlambda) of Calif.io, Franco Belman at Blackwing Intelligence**." (iOS 27.3 advisory lists Groza of Calif.io first; the 26.7.4/macOS advisories list Belman first.) Listed under **AVEVideoEncoder**, "iPhone 11 and later." Impact: "unexpected system termination or **write kernel memory**." Fixed in 27.3.
- **Blackwing/Calif publication? No.** Calif's research index (calif.io/research, fetched **[P]** — full write-up list through Dec 24, 2026) contains **no** AVEVideoEncoder/kernel-exploit writeup; the only Dec 2026 iOS posts are the AirDrop 0-click chain (Dec 24, "AirDrop Me If You Can," which explicitly *withholds* its kernel exploit: "The last three links are our own exploits for iOS 27.3 and we won't describe them" **[P]** via calif.io/research/airdrop) and Endpoint Security/Big Fish items. Anna Groza's promised KRW exploit + writeup (ETA'd ~Nov 3, delayed Nov 13–16 per onejailbreak **[X]**) never shipped. A CVE-database sweep reported by a third-party repo found "0 repositories" referencing CVE-2026-145426 **[X]**.
- **Relation to Calif's Hexacon demo:** plausible but unconfirmed. Calif demoed an untethered jailbreak on an iPhone 18 Pro running iOS 27.0.1 at Hexacon (Oct 16, 2026) with a private chain (kernel exploit not released). CVE-2026-145426 credits a Calif researcher with an advisory-level "write kernel memory" bug in 27.0.1's range. This is consistent with the bug being part of, or adjacent to, Calif's private chain — **inference only; no public source states it.**
- Status: **advisory claim only** — no public PoC, no details, no tool.

### Other 27.3-fix kernel bugs worth noting (same advisory cluster)
- **CVE-2026-113926** (Kernel): "An attacker with kernel read and write capability may be able to bypass Pointer Authentication" — explicitly post-KRW, PAC-related; relevant context for what a KRW holder still lacks on 27.0.1, but no public details.
- **CVE-2026-145396 / 145402** (Secure Exclaves, credited Stefan Esser (Calif)): "An attacker that has already achieved kernel code execution may be able to bypass kernel memory protections" — post-code-exec bugs, not KRW entry points.
- **worse_query / CVE-2026-132413** (sandbox escape via App Group containers, forcequitOS + 0xjohnny, fixed 27.3 beta 2): adjacent Terminus-team work; a sandbox escape, not KRW.

---

## 5. Other public kernel-exploit/KRW announcements applicable to 27.0.1 / A19

- **Calif's Hexacon chain (private):** untethered jailbreak demo, iPhone 18 Pro, iOS 27.0.1 (Hexacon Paris, Oct 16, 2026); repeated on iPhone Duo at 27.1 release. Per opa334 **[P]** (Oct 31 vocabulary post and Nov 3 analysis post): Calif's project "does not use an SPTM bypass," runs WebAssembly-based tweaks ("KRW + non native code exec," opa334's "Quasi Jailbreak"), similar in spirit to DarkSword but on newer versions. Never released; no writeup. **Status: verified demo, private exploit.**
- **Calif AirDrop chain (Dec 24, 2026 writeup) [P]:** the published writeup details the TLS/AirDrop entry and consent bypass, but explicitly withholds the PDF exploit, sandbox escape and kernel exploit ("we won't describe them"). Not a KRW disclosure.
- **DarkSword / ClearSword (TheRealClarity):** public kernel exploits up to iOS 26.0.1 (Dopamine 3.x); do not reach 27.0.1 (Terminus's range "not affected" for 26.x confirms different bug).
- **Community/derivative Terminus ports [C]:** iPad 9 profile (27.0.1, static-derived, untested on device, from a sploitus-indexed repo); DopaminePW iPhone 11 Pro 27.2 build (claims Terminus + momentarius A13 bypass on 24B119, self-reported). None are upstream-verified; none target iPhone18,4 beyond the two claims in §2.3.
- **No public SPTM bypass for 27.x on any chip** as of Dec 30, 2026: the only candidate (patched in 27.2 Beta 3) is private; opa334 states the public scene does not have it **[P]**.

---

## 6. What this means for the SPTM race analysis (synthesis)

1. **The KRW prerequisite is publicly satisfied for 27.0.1.** Terminus is public code (GPL-3.0), covers 27.0–27.2.1, is KRW-only, and is upstream-validated on A19 Pro hardware (iPhone 18 Pro, 24A446). iPhone Air (iPhone18,4) specifically is supported only by unofficial self-reported profiles [C], but nothing in the upstream model (bug class, build range, per-device offsets) suggests the device is excluded — it simply needs a derived profile, and two independent third parties claim exactly that, one with an on-device run on 24A446.
2. **KRW ≠ jailbreak on A19.** 0xjohnny's own statement ("krw exploit only. We do not have an SPTM bypass") and opa334's Dec 15 advice ("If you are on A14+, stay where you are") both confirm: on A14+ — including A19/T8150 — kernel read/write does not cross the SPTM boundary. momentarius and Titan demonstrate that crossing SPTM publicly requires a *separate* bypass primitive, and both stop at A13 / A17 respectively.
3. **Therefore the concrete attack surface for an SPTM race on 27.0.1/iPhone18,4 starts where Terminus ends:** an attacker holding Terminus-class KRW (attacker-controlled kernel read/write, per-call ~8-byte granularity within a 16 KiB page, KASLR defeated via the LZFSE freed-stack leak) with SPTM fully intact. That is precisely the threat model in which an SPTM race condition (a window where SPTM-protected state is transiently accessible/modifiable via normal kernel execution paths) becomes the missing privilege-escalation step. Public evidence that this is the real remaining gap: opa334's Nov 3 post [P] ("A14+ still needs the n-day SPTM bypass"), the ADAM repo's documented failures [C] (KRW cannot append trustcache entries, ucred overwrite blocked, posix_spawn EPERM — "All are closed on A19 Pro / iOS 27.0 by SPTM or AMFI policy"), and the Terminus README itself (RemoteCall/SpringBoard demo rather than a jailbreak).
4. **Timing caveat:** the ANE parser bug and the LZFSE leak are both fixed in 27.3 (beta 1), so the public KRW primitive is scoped to 27.0–27.2.1 — matching the target build (24A446) exactly. Signing status: 27.2.1 stopped being signed after 27.3.1 (Dec 21) per techfeatured [X]; 27.0.1's signing window closed earlier (onejailbreak/iMaxTomas tracker [X], early-to-mid Nov). The target version is effectively a frozen, unsupported window.

---

## Search queries used (coverage log)

Websearch:
- `0xjohnny kernel exploit iOS 27 December 2026 Calif`
- `Calif.io blog kernel exploit iOS 27 KRW iPhone Air A19`
- `momentarius staturnzz TheRealClarity kernel exploit Dopamine`
- `CVE-2026-145426 AVEVideoEncoder kernel memory Anna Groza Franco Belman`
- `CVE-2026-113928 APFS out-of-bounds write Jacob Hazak Zero-Defense Labs`
- `Terminus github Revealer iOS 27 kernel read/write exploit repository offsets`
- `staturnzz momentarius github repository PPL bypass`

Direct fetches (webfetch):
- Mastodon REST API: opa334 account 109536372445845756 statuses, `limit=40&exclude_reblogs=true`, plus `max_id` page 2 — **primary**
- `github.com/alfiecg24/Titan` (full README) — **primary**
- `github.com/opa334/Dopamine/releases/tag/3.0` — **primary**
- `calif.io/research` (full write-up index) — **primary**
- `raw.githubusercontent.com/Revealer-team/Terminus/main/readme.md` (via search result fetch) — **primary**
- Apple advisory pages (support.apple.com 150141/150142/150143/150146/150148 etc., via search excerpts of the advisory text) — **primary advisory text, excerpted**

### Coverage limits
- X/Twitter posts (0xjohnny's announcement, MasterMike88's summary, justAT3chGuy's roundup) were **not** fetched directly (X blocks unauthenticated fetch); all X quotes are search-index excerpts [X].
- opa334's Mastodon pagination covered Aug 7 → Dec 24, 2026 (both fetched pages); any post after Dec 24, 2026 (none known; account's `last_status_at` = 2026-12-24 per API **[P]**) or followers-only posts are out of scope.
- No firmware was downloaded; no exploit code was built or run; device claims marked [C] were not independently verified.
- The Calif blog (blog.calif.io) was not separately paginated; the calif.io/reresearch index fetched is the canonical write-up list and contains no kernel-exploit writeup.
