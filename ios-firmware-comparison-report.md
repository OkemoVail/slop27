# iPhone Air: public SPTM evidence for iOS 27.0.1

## Scope and corrected comparison

The user requests a report only. No new firmware download, exploit implementation, or device test is part of the revised scope. The earlier 27.2.1/27.3 download job was stopped; its artifacts were retained, not deleted. Its log verified acquisition of the 27.2.1 archive, but no completed two-version diff was produced.

Target: iPhone Air (`iPhone18,4`, catalog board `D23AP`, platform `t8150`), iOS **27.0.1 (`24A446`)**. The relevant reported patch boundary is **27.2 Beta 3 (`24B5099f`)**, not 27.3. A closer pre-patch baseline, **27.2 Beta 1 (`24B5084k`)**, is described by public research. Beta identifiers and component observations remain researcher-reported unless independently verified.

## Outcome

**This report does not establish a working SPTM bypass for iOS 27.0.1 on iPhone Air.** Public author statements identify a reported patch boundary, and public static research identifies candidate synchronization changes. Neither is device-level proof of exploitability. The historical Rocket/Titan bypass targets older hardware/software and cannot be applied to this target merely because it bypasses the same protection class.

## Why the original version pair was unsuitable

Both 27.2.1 and 27.3 follow the 27.2 Beta 3 patch boundary reported by opa334. Their differences cannot be treated as the before/after evidence for that specific reported fix. Public research instead describes 27.0.1 → 27.2 Beta 3 and the narrower Beta 1 → Beta 3 boundary. This is a correction of the analytical comparison, not a claim that a new binary diff has been performed.

## Verified target-release metadata

The [IPSW.me device API](https://api.ipsw.me/v4/device/iPhone18,4?type=ipsw), a third-party catalog retrieved during this session, lists 27.0.1 as build `24A446`, released September 28, 2026, size **12,508,232,245 bytes**, SHA-256 `31bb0febff538c8f5c7695216bc2e4f3f55c66c489b8835d035428000fe55693`, and unsigned according to the catalog. These are metadata, not a locally verified archive or independent Apple signing check.

Catalog-listed [Apple CDN archive](https://updates.cdn-apple.com/2026FallFCS/91255a6b-fab1-4e33-a38a-6de41a2bb61c/iPhone18,4_27.0.1_24A446_Restore.ipsw). No 27.0.1 archive was downloaded under the revised report-only scope.

<!-- PUBLIC-SPTM-RESEARCH -->
# Consolidated public SPTM research

## Evidence summary and relevance to this comparison

- opa334's recovered first-party October 17, 2026 statement names **27.2 Beta 3** and explicitly describes the patch claim as a **rumor**. His October 18 clarification separates it from Calif's demo; his November 3 follow-up says no sample was available. The exact recovered source is Mastodon, not an opa334 X status.
- A comparison of **27.2.1 → 27.3** is not the pre/post boundary named in that statement. Both requested releases come after the reported beta patch. Chronology alone does not prove the patch's presence or persistence, but it prevents treating this pair as a verified before/after test of that rumor.
- Apple's CNA ranges identify 27.2.1 as affected by **CVE-2026-145402 and CVE-2026-145396**, fixed in 27.3, requiring prior kernel code execution. Apple labels the advisory component **Secure Exclaves** and does not explicitly attribute either to SPTM/TXM. No mapping between these CVEs and opa334's October claim has been established.
- **Rocket/Titan** is a public historical protection-bypass disclosure, with researcher sample analysis and implementation artifacts. Apple's stable fix is **17.4**; Titan's claimed device/beta matrix remains author-reported, and this does not establish applicability to iPhone Air or iOS 27.
- Public iOS 27.2 synchronization patch-diff projects provide static research leads, not demonstrated bypasses. SmartIO/silentIO success wording is not substantiated by its stated evidence and unresolved prerequisites.
- **The requested diff is included below** as a source-reported, researcher-authored diff of the SPTM image across 27.0.1 / 27.2 beta 1 → beta 3 (`research/sptm-b1-b3-diff.md`), with verified beta acquisition metadata (`research/corrected-comparison-sources.md`). It was **not independently run** under the report-only scope: no firmware was downloaded, decoded, or compared locally. Its reachability analysis is a negative result, and it presents no working bypass.
- **27.0.1 relevance:** ~~27.0.1 ships a byte-identical SPTM image to 27.2 beta 1 per the same researcher analysis~~ **[CORRECTED 2026-12-30 by independent decode — see [`research/sptm-binary-verification.md`](research/sptm-binary-verification.md) §1]**: 27.0.1 ships its own older-branch build, `SPTM-820.0.22` (1,261,600 B), not b1's `820.40.18` (1,261,646 B). The two are *not* byte-identical. However, `sptm_uat_remove_ctx_id` has the same unprotected window shape in both (independently verified at the instruction level), so the b1→b3 delta still correctly represents the fix for the race that exists in 27.0.1. That supports "candidate fix relevant to 27.0.1," not "exploitable bypass on 27.0.1."
- **With a KRW primitive assumed,** a separate attack-strategy analysis (`research/krw-exploitation-analysis.md`) maps how KRW changes reachability, candidate trigger shapes for the race, and the blockers that keep it unproven. It develops no exploit and concludes **no working bypass** — consistent with opa334's "no sample available" and "incredibly cursed" characterization.
- **The KRW prerequisite is now concretely satisfied in public:** **Terminus** (Revealer Project / 0xjohnny, GPL-3.0, published ~Dec 25, 2026) is a public ANE-based KRW primitive covering **iOS 27.0–27.2.1**, officially tested on iPhone 18 Pro at the same build as the target (`24A446`). Upstream ships **no iPhone Air profile**; iPhone18,4 support exists only as unofficial self-reported ports (Cheese333334/terminus-iphone-air, Zichao-xu/ADAM). Its authors state explicitly: **"We do not have an SPTM bypass."** No public SPTM/PPL bypass exists for A19 on any version; momentarius (A12/A13) and Titan (A14–A17) do not reach the target.
- **The vulnerability surface is mapped and hypothesized** in `research/vulnerability-surface-hypotheses.md`: version axis (pre-fix SPTM 820.40.18 on ≤27.0.1 and 27.2 beta 1; fix 820.40.23 from beta 3; beta 2 boundary unresolved), hardware axis (T8150 fully characterized; T8110 and A17 Pro suggested by sibling research), and six labeled, falsifiable hypotheses (structural collision, window scale, transient primitive, in-kernel callers, cross-SoC family, fix persistence).
- **Concrete follow-up research has been merged** (three subagent workstreams, all provenance-labeled):
  - **Callers (`krw-callers.md`):** the guarded SPTM mutators are driven by XNU's IOUAT layer (`doMap/doUnmap/prepareFWUnmap/...` → `pmap_iommu_*`, ioctl `0xBEE1`) with kext drivers `AGXGartG16/14` and `AGXSecureGart` (carveout window `0xFFFFFFA0C0000000–0xFFFFFFA17FFFFFFF`), triggered by queue/resource lifecycle, command-buffer submit, task death, and GPU idle/wake. In 27.0.1 there is **no common lock between SPTM and GPU firmware** — the Dekker peer exists only in beta 3+. Notably, SlGJNF's "AGX user client excluded" negative result is **disputed** by a fetched correction (rowanwang67): the real `AGXDeviceUserClient` inherits a 56-selector `IOGPUDeviceUserClient` table with live unentitled selectors; SlGJNF allegedly analyzed a telemetry method instead.
  - **GMMU paths (`krw-gmmu-paths.md`):** the second party is the GMMU TLBI engine driven by GFX/RTK firmware; SPTM's own PE TLBI is properly ordered but the GMMU sits outside its shareability domain (`tlbi-flushes-smmu` only on display DARTs, never `sgx`). The **same-range collision hypothesis (H1) is supported**: `perform_gmmu_tlbi_if_needed` is inlined pre-fix in the retype path. However, the one public on-device race test (93.75% trigger rate) reports **SAPT hardware blocked every stale access** (AccessRevoked, 0/64 stale samples) on that hardware — relocating the problem from TLBI to SAPT.
  - **KRW landscape (`krw-primitives-27.0.1.md`):** Terminus publicly satisfies the KRW prerequisite in-range (27.0–27.2.1; iPhone 18 Pro tested at the same `24A446` build; iPhone Air only via unofficial self-reported ports), with its authors explicit that it includes **no SPTM bypass**. No public SPTM/PPL bypass exists for A19 on any version.
*** End Patch*** End Patch*** End Patch*** End Patch- Historical bypass disclosures and project compatibility statements must retain their original version/hardware scope; they are not proof of a bypass on iPhone Air running either requested version.
- This is broad public-source research, not an exhaustive internet archive. Author statements, vendor advisories, released artifacts, secondary reports, and speculative interpretations are distinguished in the notes below. No runtime bypass was demonstrated by this work.

## Source notes

The full cited workstreams are included below and retained separately in `research/`. Dates use the harness research date unless explicitly labeled as source timestamps.

---

Source note: `research/opa334-sptm.md`

# opa334: public SPTM/TXM statements and version-evidence audit

Research date: **2026-12-30** (harness date). Scope: publicly accessible author statements, official project release records, and provenance checks; **no exploit implementation or actionable bypass instructions**. This section does not inspect or modify firmware.

## Bottom line

- The central “opa334 tweet” is verifiable as an **opa334 Mastodon post**, not a recovered X/Twitter status: [2026-10-17 PSA](https://infosec.exchange/@opa334/117456791363298956). Its exact wording says **iOS 27.2 Beta 3 is “rumored to have patched an SPTM bypass.”**
- In a [2026-10-18 clarification](https://infosec.exchange/@opa334/117461272770416402), opa334 explicitly separates that alleged bypass from Calif’s demonstration, saying Calif’s project **does not use an SPTM bypass** and describing combination with a kernel exploit as theoretical. This is an author statement about somebody else’s demonstration, **not opa334 demonstrating the bypass**.
- A [2026-11-03 follow-up](https://infosec.exchange/@opa334/117553947632435234) still says A14+ needs the n-day SPTM bypass and says **“we don’t have a sample available.”** It does not announce a public bypass release.
- For **27.2.1**, there are direct December author posts about kernel-exploit expectations and chip-specific update advice, but **no SPTM-bypass demonstration or compatibility announcement** in those posts.
- No retrieved opa334 primary post explicitly names **27.3** as the fix version for this bypass. Secondary articles that change “27.2 Beta 3” to “27.3 Beta 3” conflict with the recovered primary wording.
- Official Dopamine 3.0 release notes distinguish **Corellium support up to 27.0 betas** from real-device SPTM support only through **17.3.1** at that release. These are not evidence of a real-device iOS 27 bypass.

## Provenance and recovery method

The browser-facing Mastodon status URLs returned no usable body through `webfetch`. The same instance’s **public REST API successfully returned status JSON**, including `content`, `created_at`, `edited_at`, author account, canonical URL, and attachment list. This is first-party-hosted source content, not a third-party quotation.

The account is `opa334@infosec.exchange`, account ID `109536372445845756`. Its API profile describes the author as the developer of Dopamine and TrollStore and an employee of Cellebrite Labs, with opinions their own. Its GitHub profile field links `https://github.com/opa334` and includes an instance-recorded verification timestamp. The official GitHub releases below identify `opa334` as release author. These provide cross-source identity context, not independent validation of a vulnerability.

For each status, the API URL is `https://infosec.exchange/api/v1/statuses/<status-id>`. Dates below are **UTC**, directly from the API. Quotations preserve wording; HTML paragraph tags and entity escaping are rendered as text. Edited statuses are the **current edited text**, not a reconstruction of the original pre-edit version.

## Exact central posts

### 1. October 17 PSA — patch claim explicitly framed as rumor

**Canonical URL:** https://infosec.exchange/@opa334/117456791363298956  
**First-party API:** https://infosec.exchange/api/v1/statuses/117456791363298956  
**Created:** 2026-10-17 14:46:43.375 UTC  
**Edited:** 2026-10-17 14:52:11.665 UTC  
**Attachments:** none.

> If you care about jailbreaking, I strongly recommend against updating to iOS 27.2 when it drops, as 27.2 Beta 3 is rumored to have patched an SPTM bypass.
>
> Feel free to spread the word on this.
>
> While this doesn't have anything to do with what Calif showed off, it could still be used for a jailbreak on it's own (of course support for >26.0.1 requires a new kernel exploit).

**Evidence classification:** verified existence and wording of an author statement; underlying bypass/patch is **reported**, with the author’s own “rumored” qualification. There is no PoC, video, CVE, mechanism, affected-device matrix, or bypass sample attached. The post does **not** explicitly state a complete affected-version interval such as “all versions through 27.0.1.” Do not manufacture that interval from update advice.

### 2. October 18 clarification — Calif demonstration is not the bypass

**Canonical URL:** https://infosec.exchange/@opa334/117461272770416402  
**First-party API:** https://infosec.exchange/api/v1/statuses/117461272770416402  
**Created:** 2026-10-18 09:46:24.216 UTC  
**Edited:** no edit recorded.  
**Attachments:** none.

> Califs project does not use an SPTM bypass which is why in the demo they only showcased a webassembly tweak. To my best understanding it's similar to what was done with DarkSword, just a more developed environment around it and on newer versions by utilizing a new kernel exploit.
>
> The SPTM bypass patched in 27.2 Beta 3 is unrelated to that however and could in theory be combined with Califs Kernel exploit to achieve a full jailbreak (e.g. Dopamine). Note however that this SPTM bypass is allegedly incredibly cursed and it won't be easy to reconstruct it using patchdiffing.

**Evidence classification:** author interpretation of another team’s demonstration, explicitly qualified by “To my best understanding,” “in theory,” and “allegedly.” The second paragraph is more assertive about the patch than the October 17 PSA, but still does not supply independent technical proof or identify the bypass author. **“Full jailbreak possible in theory” is not “full jailbreak demonstrated/released.”**

### 3. November 3 follow-up — missing public sample and conditional integration

**Canonical URL:** https://infosec.exchange/@opa334/117553947632435234  
**First-party API:** https://infosec.exchange/api/v1/statuses/117553947632435234  
**Created:** 2026-11-03 18:34:50.387 UTC  
**Edited:** no edit recorded.  
**Attachments:** none.

> It looks like Calif's kernel exploit will drop within the week.
>
> I will be able to add support for up to the version it supports for A12/A13 devices to Dopamine pretty quickly using momentarius, but A14+ still needs the n-day SPTM bypass. Also I believe the SPTM bypass to be above the silicon ceiling in that I don't think an LLM will be any help with it (happy to be proven wrong though). This situation isn't comparable to Coruna since we don't have a sample available.

**Evidence classification:** forecast and conditional project intention, not a release record. The kernel exploit’s version ceiling is **not specified**. The statement about LLMs is the author’s opinion, not a measured impossibility result. The UTC date is **November 3**; secondary sources labeling this November 4 may reflect time-zone conversion or reporting date rather than a different source post.

## Direct December evidence for 27.2.1

### December 14 — backport expectation, not bypass proof

**URL:** https://infosec.exchange/@opa334/117785706302765826  
**API:** https://infosec.exchange/api/v1/statuses/117785706302765826  
**Created:** 2026-12-14 16:54:07.053 UTC; no edit recorded; no attachments.

> The kernel exploit showcased by johnnys team will most likely be able to be backported to earlier versions, do not panic upgrade to 27.2.1, especially not on A14+.

This is a **prediction concerning a kernel exploit** and preservation advice. It does not name an SPTM/TXM flaw, claim a bypass on 27.2.1, establish the exploit’s full version range, or announce a public release.

### December 15, edited December 16 — chip-specific update advice

**URL:** https://infosec.exchange/@opa334/117792415480583228  
**API:** https://infosec.exchange/api/v1/statuses/117792415480583228  
**Created:** 2026-12-15 21:20:20.979 UTC  
**Edited:** 2026-12-16 09:25:01.151 UTC; no attachments.

> Jailbreak Updating Advice:
>
> - If you are on A12Z/A13: You can update to 27.2.1 if you want
>
> If you are on A14+, stay where you are.

The current edited text says **A12Z/A13**, not unrestricted A12/A13 and not all supported iPhones. This is author advice only: it does not say Dopamine has been released for those devices on 27.2.1 or that an SPTM bypass works there. It is not general security-update advice.

## TXM and virtual-device context

In a [2026-08-29 post](https://infosec.exchange/@opa334/117180863884948779), created 21:14:44.179 UTC and edited 21:19:27.215 UTC, opa334 discusses implementation work and an AI-assisted jailbreak fork. Relevant exact excerpt:

> Basically I was already mostly finished with implementing SPTM support on Corellium myself at the point of their announcement, but I was already targeting higher versions, since iOS 18 was already out when I started with these efforts. iOS 18+ in particular requires non trivial new logic to make forkfix work again because starting that version, it is required to modify the TXM address space.

**Provenance:** the public account timeline API returned this status and its complete current text. It has no media attachments. The excerpt concerns jailbreak-environment adaptation **on Corellium**, not a newly demonstrated real-device TXM/SPTM vulnerability. It explicitly associates the TXM-related implementation change with **iOS 18+**, not a first introduction or fix in 27.2.1/27.3.

A first-party-hosted **POC2026 talk slide PDF** was discovered in search at https://powerofcommunity.net/uploads/2026/slides/2571ef7659fc95df.pdf, titled *iOS Jailbreaking: From P(PL)ast to PreS(PTM)ent* and attributed to Lars Fröder (@opa334). Search excerpts discuss SPTM/TXM and existing jailbreak components. **Direct `webfetch` of the PDF failed**, so no exact slide/page-level claims, talk date, or vulnerability-version conclusions are based on it here.

## Official GitHub project evidence

### Dopamine 3.0 release

**Release:** https://github.com/opa334/Dopamine/releases/tag/3.0  
**API:** https://api.github.com/repos/opa334/Dopamine/releases/tags/3.0  
**Published:** 2026-08-07 18:51:04 UTC; release metadata updated 2026-08-15 03:41:22 UTC. Release body is the retrieved current text.

Relevant exact release-note bullets:

> - Add Titan PPL/SPTM bypass by @alfiecg24, introduces support for all devices running 16.5.1 - 17.3.1
> - Add momentarius PPL bypass by @staturnzz and @TheRealClarity, introduces support for A12/A13 devices running 16.6 - 18.7.1, 26.0 - 26.0.1
> - Add support for SPTM devices up to 27.0 betas in general, can be tested on Corellium devices using the install script at Standalone/Corellium, obviously only works up to 17.3.1 on real devices due to lack of an SPTM bypass on >=17.4

These are explicit **project support statements at that release**, not an Apple affected/fixed-version advisory. The Titan supported range cannot be repurposed as a claim of applicability to iOS 27. The virtual/real-device distinction is essential.

The [retrieved `3.x` README](https://raw.githubusercontent.com/opa334/Dopamine/3.x/README.md) states arm64e support **15.0–17.3.1**, A12/A13 support **15.0–18.7.1 and 26.0–26.0.1**, and arm64 support **15.0–18.7.1**. It does not list 27.2.1 or 27.3. This branch URL is mutable, so it is a retrieval-time observation, not an immutable historical snapshot.

The [GitHub releases API](https://api.github.com/repos/opa334/Dopamine/releases) returned **3.0.13**, published **2026-11-03 16:28:05 UTC**, as the first/latest entry. Its notes concern bug fixes and do not announce iOS 27 SPTM compatibility. This review does not claim to have audited every source commit or unpublished branch.

The author’s personal [repository homepage](https://opa334.github.io/) was also fetched. It contains package-manager repository links, not a recovered SPTM/TXM bypass disclosure.

## Version findings: stated versus not established

| Version/topic | What this primary evidence explicitly supports | What it does not establish |
|---|---|---|
| 27.2 Beta 3 | October 17 patch rumor; October 18 discussion referring to the bypass as patched there | Apple confirmation, CVE identity, root cause, independently validated fix, full affected-device/version matrix |
| 27.0.1 | Not explicitly named in the three central recovered posts | An exact affected ceiling of “≤27.0.1” solely from those posts |
| >26.0.1 | October 17 says a new kernel exploit would be required | A released combined jailbreak or universal bypass compatibility |
| 27.2.1 | December author advice for A12Z/A13 and warning for A14+; kernel backport expectation | A public SPTM bypass, TXM vulnerability, bypass demo, or released Dopamine support on 27.2.1 |
| 27.3 / 27.3 Beta 3 | No matching explicit primary opa334 statement recovered | That 27.3 Beta 3 fixed the October bypass, or an opa334 demonstration on 27.3 |
| 27.0 betas | Dopamine 3.0 release notes explicitly describe Corellium testing | Real-device iOS 27 SPTM bypass |
| 16.5.1–17.3.1 | Dopamine 3.0 Titan project support range | A modern iOS 27 bypass or Apple-confirmed affected interval |

**Do not extrapolate a patch’s persistence into 27.2.1/27.3 from chronology alone.** A separate firmware comparison or an explicit vendor statement is needed for that question; neither is performed here. Likewise, kernel read/write, WebAssembly tweak execution, CoreTrust/Cryptex paths, SPTM read/write, and a full jailbreak are different claims.

## X/Twitter: precise limits

Search located the author profile at https://x.com/opa334dev (indexed bio says “I do not use this platform” and points to Mastodon). Direct fetching of that profile and https://twitter.com/opa334dev/with_replies returned no usable body.

No exact **opa334 X status URL/date/text for the October 2026 PSA** was recovered. Accordingly, none is invented or substituted for the Mastodon URL. Search also surfaced undated profile/reply snippets about SPTM, but without a matching exact status URL and verified date they are **not used as quotations or contemporary compatibility evidence**.

A secondary X repost by The Jailbreak Hub, https://x.com/thejailbreakhub/status/2111793789702664453, links the two central Mastodon statuses in its indexed excerpt. It is not an opa334-authored tweet or an independent technical demonstration.

## Secondary-source discrepancy worth flagging

Search results for https://m.i4.cn/article/56328.html and https://iphoneplay.cn/course/jailbreak/ios-273-security-cves-jailbreak attribute a **“27.3 Beta 3”** SPTM fix to opa334. The retrieved primary October PSA and clarification both say **“27.2 Beta 3.”** Treat the 27.3 attribution as unsupported/misquoted by these primary sources; this does not rule out a different, unrelated fix in 27.3.

Several public tracker repositories report “≤27.0.1,” infer a specific race or patch family, or cite opa334 without recovering the original. Those may supply leads, but their interpretations are not converted into author statements, Apple confirmations, or bypass demonstrations in this section.

## Search and coverage log

`websearch` queries used:

1. `opa334 SPTM bypass TXM tweet`
2. `opa334 SPTM "27.3" "27.2.1"`
3. `"opa334" "SPTM" "status" "27.2"`
4. `site:x.com/opa334dev SPTM bypass`
5. `"opa334" "27.3" SPTM`
6. `"opa334" "27.2.1" SPTM`
7. `site:twitter.com/opa334dev "SPTM"`
8. `"opa334" "SPTM remains publicly undefeated"`
9. `"opa334" "offering the big sum" "SPTM"`
10. `"opa334dev/status" "SPTM"`

In addition to targeted `webfetch` calls, first-party Mastodon public account pagination was traversed read-only via HTTP: `https://infosec.exchange/api/v1/accounts/109536372445845756/statuses?limit=40&exclude_reblogs=true`, following `max_id` from each last returned status until an empty page. This returned **197 non-reblog statuses**, spanning **2023-01-27 through 2026-12-24**, in pages of 40, 40, 40, 40, and 37. Current content was filtered for `SPTM`, `TXM`, `27.3`, and `27.2.1`. This pass recovered the December posts missed by the initial search and **no status with literal `27.3`**.

Limits: public instance-visible statuses only; no deleted/private posts, X archive, private Discord/Telegram material, or video-frame audit. Non-reblog coverage is not the same as a complete lifetime account archive. Search indexing may omit posts. No public release absence is proved universally. API content, edited statuses, GitHub release bodies, and branch READMEs are mutable. The official talk PDF was not retrieved. The underlying alleged SPTM bypass remains **unverified by a public sample or technical demonstration in the author sources recovered here**.

---

Source note: `research/public-sptm-disclosures.md`

# Public SPTM/TXM technical disclosures: evidence review

**Research cutoff:** 30 December 2026. **Scope:** public researcher disclosures, repositories, papers, conference material, and vendor corroboration. Opa334 posts and their interpretation are deliberately excluded; a separate research workstream owns them. This is a non-exhaustive literature review, not an exploit validation exercise. No exploit code, reproduction instructions, or actionable bypass procedure is included.

## Main conclusions

1. **A public, technically described SPTM bypass does exist: Rocket, reimplemented as Titan.** Rocket was recovered from the Coruna in-the-wild exploit kit; independent sample analysis and the Titan author's public repository explain a GPU-coprocessor trust-boundary failure that defeats application-processor page protections. Apple's RTKit advisory corroborates the underlying post-kernel memory-protection vulnerability, CVE-2024-23296, fixed in iOS 17.4. Titan explicitly supports A14–A17 and iOS 16.1–17.4 beta 3; on chips/OS configurations using PPL, this is a PPL bypass, not an SPTM bypass. [S1–S5]
2. **The precise Rocket fix boundary must not be copied uncritically from GTIG's initial table.** The fetched GTIG article lists Rocket as targeting 17.1–17.4 and fixed in 16.7.8/17.5, but labels associations preliminary. Apple lists CVE-2024-23296 in the March 5, 2024 iOS 17.4 release; littlelailo independently flags this discrepancy, and Titan identifies the coprocessor fix at **17.4 beta 4**. The strongest supported stable-release boundary is therefore **fixed in 17.4**, not 17.5. [S1–S4]
3. **Later iOS 27.x repository claims are not equivalent to a demonstrated bypass.** Retrieved patch-diff projects describe UAT/GMMU/DART synchronization changes in 27.2 beta 3, but the more careful projects explicitly report no working exploit, unresolved reachability, or no reliable primitive. A repository calling a SmartIO route “CONFIRMED VIABLE” simultaneously says its required kernel-write primitive remains blocked; its published evidence does not establish a successful protected-memory write. [S8–S11]
4. **Apple's December 2026 advisories confirm additional post-kernel protection vulnerabilities, but not their exact attribution to SPTM or TXM.** CVE-2026-145396 and CVE-2026-145402, under **Secure Exclaves**, describe bypass of kernel memory protections after kernel code execution, fixed in 27.3. This is credible vendor evidence of a protection-boundary issue, not public technical proof of an SPTM implementation exploit or a standalone TXM bypass. [S12]
5. **No independently substantiated standalone TXM vulnerability/bypass was established by this search.** TXM firmware patching in a research VM is not evidence of a production-device runtime vulnerability; ordinary root/kernel-RW/MIE demonstrations also do not themselves establish SPTM/TXM defeat. This is a statement about the retrieved evidence, not a universal claim that none exists. [S6, S7, S13, S14]

## Definitions that prevent conflating different capabilities

- **Kernel read/write (KRW):** access to ordinary XNU memory. This can permit powerful data-only attacks without changing protected page tables or modifying TXM. It is a prerequisite/enabler in several chains, not proof of an SPTM bypass.
- **SPTM defeat:** a demonstrated violation of protection properties enforced outside XNU, such as unauthorized access to protected physical pages/page tables or invalid cross-domain mapping/retyping. Defeat of the security property need not mean arbitrary execution inside the SPTM binary itself.
- **TXM defeat:** an unauthorized code-signing/entitlement decision or compromise of its isolated execution/data boundary. An SPTM property violation may enable code-integrity defeat without identifying a separate bug inside TXM.
- **PPL bypass:** defeat of the older protection layer. A tool advertised as “PPL & SPTM” may support both architectures, but does not imply both are active on every device/build.
- **MIE/EMTE bypass or survival:** a memory-safety mitigation result distinct from SPTM's page/domain protection and TXM's code-signing enforcement.
- **Panic, static firmware patch, added lock, missing PAC instructions:** each can be useful evidence, but none alone demonstrates attacker-controlled protected-memory access.

Apple explicitly says SPTM/TXM protect page tables even against kernel writes and control-flow bypass, run at different privilege levels, and are designed so a TXM compromise does **not automatically** yield an SPTM bypass. SPTM replaces PPL on supported A15-or-later/M2-or-later platforms. Apple also distinguishes macOS's willingness to run arbitrary code from the continued page-table security properties. [S7]

## Evidence ledger

### 1. Rocket / Coruna / Titan — established public protection bypass

**Disclosure and evidence:** GTIG recovered hundreds of samples representing five full chains/23 exploits, tracked use during 2025, and publicly described Coruna in March 2026. The fetched article is dated **March 4**, while the search index and littlelailo refer to **March 3**; record this as March 3–4 rather than silently resolving it. GTIG calls Rocket a PPL bypass and associates it with CVE-2024-23296. [S1]

**Independent primary technical analysis:** littlelailo's write-up is based on a capture targeting iOS 17.1, not on a second-hand community summary. It distinguishes Gruber's KRW stage from Rocket's subsequent PPL/SPTM stage. Its Rocket section explains that the graphics coprocessor has its own microPPL boundary and that the vulnerable resume-state handling permits a breach of that boundary with downstream application-processor protected-memory impact. The author does not claim complete understanding of every chain component and lists open questions. [S2]

**Researcher reimplementation:** Alfie CG's Titan repository states support for **A14–A17, iOS 16.1–17.4 beta 3**, and integration with Dopamine 3.0+. It explicitly requires preexisting kernel-memory allocation and bounded physical-mapping capabilities; its narrative also relies on existing KRW. It is not a standalone app-to-kernel exploit. The author's public account identifies a microPPL fix at **17.4 beta 4**, and separately identifies coprocessor instruction-PAC hardening at **18.1 beta 4**. These are different mitigation events, not interchangeable fixes. Repository source exists, but no code was executed or reproduced during this review. [S3]

**Vendor corroboration:** Apple's iOS 17.4 advisory lists **RTKit, CVE-2024-23296**, with impact: “An attacker with arbitrary kernel read and write capability may be able to bypass kernel memory protections,” and notes a report of possible exploitation. It describes memory corruption fixed with improved validation. Apple's broad “available for” list is not proof that SPTM is present on all affected devices. The advisory alone does not name Rocket or explain the GPU route; that mapping comes from researcher analysis and GTIG. [S4]

**Conference:** POC2026's official program names Alfie CG (Cellebrite Labs), *How a Nation State Broke the Last Line of Defence: Inside Coruna’s PPL & SPTM bypasses*. The official abstract describes reverse engineering of four protection bypasses. Search-indexed official slides identify Rocket as the PPL/SPTM route, while Quark/Gallium/Sparrow are described as PPL routes. The slides corroborate Rocket's pre-17.4 boundary and associate it with CVE-2024-23296, but direct PDF retrieval failed in this session: slide-level statements are **indexed primary material**, not a locally reviewed slide deck. [S5]

**Impact/prerequisites:** post-kernel defeat of protected-memory access and code-integrity barriers, enabling an already-compromised chain to proceed beyond ordinary KRW. Coruna's browser delivery depends on other entry, sandbox, and KRW stages. Rocket is not itself a browser remote-code-execution vulnerability.

**Confidence:** high that a publicly described/reimplemented SPTM property bypass exists; high for stable iOS 17.4 vendor fix; author-supported rather than independently tested for Titan's entire chip/beta support matrix. Do not turn this into a claim of support for iOS 18/26/27.

### 2. Hetyey/Coruna — additional author-reported device reimplementation

The repository says **tested on iPhone 13 / iOS 17.0**, includes a test-run log, and describes a modified delivery because the original path did not work on the author's device. That is relevant public reproduction evidence for the Rocket class on an A15 device, but the README does not establish broad compatibility and no independent verification was performed here. Treat it as **author-reported device testing**, not an additional distinct vulnerability or a verified general-purpose jailbreak. [S6]

### 3. iOS 27.2 UAT/GMMU synchronization patch — static evidence, exploit not established

The original `IvanIVGrozny/iOS27.0.1-SPTM-Research` URL redirected to **SlGJNF/iOS27.0.1-SPTM-Research** when fetched. Its README analyzes **iPhone18,4/T8150**, comparing **27.2 beta 1 (24B5084k) → beta 3 (24B5099f)**; it says 27.0.1 (24A446) and beta 1 have byte-identical SPTM images, version 820.40.18, versus 820.40.23 in beta 3. It describes new locking, barriers, and optional GMMU invalidation verification. Crucially: “It does not present a working exploit.” It also records corrections to previous offset/timing interpretations and a negative result for the obvious AGX user-client reachability route. [S8]

This supports a **researcher-observed synchronization hardening/fix candidate** in a precise firmware comparison. It does not establish exploitability, an attacker capability, production activation of optional verification, fleet-wide scope, or a particular CVE.

`reyyanbereka2010-dotcom/sptm-dart-diff` describes **T8110/A15**, target **27.0.1/24A446, SPTM-820.0.22**, and patched **27.2/24B5099f, 820.40.23**. It claims a DART/retyping TOCTOU protection bypass from static analysis. However, its conclusion uses stronger words (“conclusive proof,” “resolved”) than its presented static methodology can establish about live exploitation. Its repository description identifies AI-assisted analysis; this is not itself grounds to reject it, but it makes source-level validation especially important. It contains no reported successful device bypass in the retrieved README. [S9]

`dunkeyyfong/ios27-sptm-agx-uat-race` targets **A17 Pro/iPhone16,2, 27.0.1/24A446**, compares with **27.2/24B119** and references beta 3 **24B5099f**. Its own status is “static analysis only,” “No on-device proof of concept, no reliable primitive yet.” It marks unresolved shared-state aliasing, firmware-layout issues, and other uncertainties. It explicitly says a panic is not a bypass. Its claim of added cross-domain locking is a candidate patch observation, not a demonstrated exploit. Some architectural phrasing (“above EL2”) is imprecise relative to guarded-level architecture and should not be copied as authoritative. [S10]

**Prerequisites:** reachability and the necessary attacker control remain unresolved across these publications. The A17 project proposes a KRW-assisted research context but does not demonstrate it. **CVE:** none established by these sources. **Confidence:** medium for the existence of a meaningful researcher-observed synchronization change; low/unestablished for a working bypass, exact affected-device range, or clean CVE mapping. Parent firmware research should independently validate binary/build identities before adopting numerical claims.

### 4. SmartIO / “silentIO” claim — not demonstrated by the retrieved evidence

`AzozzALFiras/iOS-Research` labels a **December 2, 2026** SmartIO route on **iPhone17,2/A18 Pro, 27.0.1/24A446** “CONFIRMED VIABLE (post-kRW).” Its evidence summary is a firmware instruction scan (no PAC instructions) and absence of a SmartIO-specific SPTM dispatch entry. It concurrently states that full KRW is required first and **kwrite remains a blocker**. [S11]

Those facts do not demonstrate that an attacker can alter firmware, control its execution, or DMA into a protected page in a production system. Absence of an explicitly named dispatch entry does not prove absence of IOMMU/other hardware protection. The same README reports its alternative stale-GMMU route being blocked by SAPT despite timing hits, a useful negative result that should not be relabeled success. **Assessment:** public hypothesis with overstrong success labeling, not an established SPTM bypass. **CVE/fix:** none substantiated.

### 5. December 2026 Secure Exclaves CVEs — confirmed protection issue, mechanism undisclosed

Apple's iOS/iPadOS **27.3 advisory, released December 14, 2026**, provides: [S12]

| CVE | Vendor component and impact | Fix description / credit | What can be concluded |
|---|---|---|---|
| CVE-2026-145396 | Secure Exclaves; attacker already with kernel code execution may bypass kernel memory protections | Integer overflow; improved input validation; Stefan Esser (Calif) | Confirmed post-kernel protection vulnerability fixed in 27.3; no retrieved technical disclosure proves exact SPTM/TXM mechanism |
| CVE-2026-145402 | Secure Exclaves; same post-kernel impact | Memory corruption; improved memory handling; Apple | Same distinction; not a separately established public TXM exploit |
| CVE-2026-145421 | Secure Exclaves; attacker may elevate privileges | Permissions issue; additional restrictions; Apple | Related secure-world authorization issue; advisory does not itself claim SPTM defeat |
| CVE-2026-113926 | Kernel; app with arbitrary KRW may bypass Pointer Authentication | Improved memory handling; Team PAC/BoB, Adrien Sacco, Nebula Security | PAC result, **not by itself SPTM/TXM bypass** |
| CVE-2026-145426 | AVEVideoEncoder; app may terminate system or write kernel memory | Out-of-bounds write; improved input validation; Anna Groza/Calif and Franco Belman/Blackwing Intelligence | KRW-related entry/enabler, **not by itself monitor bypass** |

The advisory's general device availability is not a technical affected-SoC matrix. Exact introduction versions, affected beta builds, successful demonstrations, and linkage to particular public jailbreak claims were not established here. Do not infer from “fixed in 27.3” that every earlier build or chip was exploitable, or equate “Secure Exclaves” mechanically with SPTM's binary.

### 6. Root/MIE demos and research VM patches — important non-bypass comparisons

Calif's primary **May 14, 2026** post describes a **data-only** kernel LPE on **macOS 26.4.1 (25E253), bare-metal M5, kernel MIE enabled**, from unprivileged local user to root shell, using two vulnerabilities. It says detailed disclosure will follow a fix. It does not claim SPTM page-table compromise or TXM compromise. Root and survival of MIE do not make this a monitor bypass. Search indices gave inconsistent May dates; the fetched primary article's date is used here. [S13]

`Lakr233/vphone-cli` records patches to a **research TXM** in a cloudOS/research VM environment and discusses firmware-pairing/boot compatibility. That is deliberate firmware modification under a research setup, not proof of a vulnerability enabling an ordinary production app to change TXM or SPTM. No patching instructions are reproduced here. [S14]

For Chollima specifically, search surfaced an initial `0xjohnny` claim and a **later October 18 clarification** saying a potential 27.2b3 bug was real but Calif might not have used an SPTM bypass in its demo. Direct X retrieval yielded only an empty shell. Therefore this review does **not** treat the indexed social statement, its correction, or third-party jailbreak headlines as confirmed technical evidence. The parent report should use independently retrieved primary demonstration/author clarification evidence and the separately assigned opa334 research. [D1]

## Architecture literature, not bypass disclosures

Moritz Steffin and Jiska Classen's **October 10, 2025 arXiv paper**, based on Steffin's M.Sc. thesis, is a substantial primary reverse-engineering study. It analyzes **iPhone 16 iOS 18.4 (22E240)** firmware and an **iPhone 16 SRD running 18.5**. It places SPTM in **GL2**, secure kernel in **GL1**, and TXM in **GL0**, with GXF horizontal guarded levels supplementing ordinary exception levels. It describes domain/frame-retyping and mapping restrictions that isolate TXM/secure-world memory from XNU. [S15]

The authors explicitly exclude a full code-signing analysis, omit significant remapping logic, and say the work is an architectural overview rather than a comprehensive security analysis. Their sensor/privacy-indicator interaction work must not be counted as SPTM/TXM compromise. An SRD permits authorized investigation without first bypassing production security; SRD access is not a bypass demonstration. [S15]

## Sources and retrieval quality

All sources below were retrieved through `webfetch` unless noted. “Primary” means vendor, original researcher, or official conference host; it does not mean every claim was independently reproduced.

- **S1 — Primary recovered-kit investigation:** Google Threat Intelligence Group, [Coruna: The Mysterious Journey of a Powerful iOS Exploit Kit](https://cloud.google.com/blog/en/topics/threat-intelligence/coruna-powerful-ios-exploit-kit). Fetched full text; displayed March 4, 2026; index displayed March 3. Explicit preliminary-CVE caveat.
- **S2 — Primary independent sample analysis:** littlelailo, [Deep dive and technical analysis of the Coruna exploit framework](https://littlelailo.github.io/writeups/coruna.html). Fetched full text, especially §§2, 3.5, 3.6, 4. No reliable publication date shown in retrieved article; do not borrow a date from secondary descriptions.
- **S3 — Primary researcher repository:** Alfie CG, [Titan README](https://raw.githubusercontent.com/alfiecg24/Titan/main/README.md) / [repository](https://github.com/alfiecg24/Titan). Fetched README; source not run. Search indexed August 7, 2026; exact release history not separately audited here.
- **S4 — Primary vendor fix:** Apple, [iOS 17.4 and iPadOS 17.4 security content](https://support.apple.com/en-us/120893). Full text retrieved; release March 5, 2024; RTKit/Kernel entries reviewed.
- **S5 — Official conference:** POC2026, [Inside Coruna](https://powerofcommunity.net/talk/2026/inside-coruna), full abstract retrieved; [official slides](https://powerofcommunity.net/uploads/2026/slides/d00277a3449e0323.pdf) **search-index text only**, direct PDF fetch failed.
- **S6 — Primary author-reported reimplementation:** [Hetyey/Coruna](https://github.com/Hetyey/Coruna), fetched README; test log advertised but not inspected in this review.
- **S7 — Primary architecture specification:** Apple, [Operating system integrity](https://support.apple.com/guide/security/operating-system-integrity-sec8b776536b/web). Full text retrieved; displayed published January 28, 2026.
- **S8 — Primary static researcher repository:** [SlGJNF/iOS27.0.1-SPTM-Research](https://github.com/SlGJNF/iOS27.0.1-SPTM-Research), obtained by fetching original [IvanIVGrozny URL](https://github.com/IvanIVGrozny/iOS27.0.1-SPTM-Research). Full README retrieved; independent binary reproduction not performed.
- **S9 — Primary static claim:** [reyyanbereka2010-dotcom/sptm-dart-diff](https://github.com/reyyanbereka2010-dotcom/sptm-dart-diff). Full README retrieved; not live-exploit proof.
- **S10 — Primary static/unfinished research:** [dunkeyyfong/ios27-sptm-agx-uat-race](https://github.com/dunkeyyfong/ios27-sptm-agx-uat-race). Full README retrieved; index creation date December 29, 2026 not independently audited.
- **S11 — Primary speculative claim and negative test account:** [SmartIO/silentIO README](https://raw.githubusercontent.com/AzozzALFiras/iOS-Research/main/27.0.1/sptm-bypass/README.md). Full text retrieved; contradiction between “confirmed” label and unmet KRW prerequisite retained.
- **S12 — Primary vendor:** Apple, [iOS 27.3 and iPadOS 27.3 security content](https://support.apple.com/en-us/150141). Full text retrieved and Secure Exclaves entries inspected; December 14, 2026.
- **S13 — Primary demonstration claim:** Calif, [First public macOS kernel memory corruption exploit on Apple M5](https://blog.calif.io/p/first-public-kernel-memory-corruption). Full text retrieved; embedded PoC video not independently watched/validated.
- **S14 — Primary research-VM notes:** [vphone-cli TXM patch notes](https://github.com/Lakr233/vphone-cli/blob/main/Research/Firmware/txm_jb_patches.md), search-indexed primary excerpts; [firmware-pairing investigation](https://raw.githubusercontent.com/Lakr233/vphone-cli/main/Research/Firmware/txm_selector24_cms_gate.md), search-indexed primary excerpts. Not production exploit evidence.
- **S15 — Primary academic reverse engineering:** [Modern iOS Security Features — A Deep Dive into SPTM, TXM, and Exclaves](https://arxiv.org/html/2510.09272v1), [abstract](https://arxiv.org/abs/2510.09272). Full HTML retrieved; §§8–10, 37–44 reviewed for scope/limitations.
- **D1 — Indexed social claim, not confirmed:** [`0xjohnny` October 18 clarification](https://x.com/0xjohnny/status/2111637572732563741). Search excerpt only; direct fetch gave no usable post. Secondary Chollima articles were discovery aids only.

## Search coverage and limitations

Representative executed search queries:

```text
SPTM bypass TXM public research CVE
SPTM bypass security conference slides 2025 2026
site.alfiecg.uk Rocket SPTM Coruna 2026
SPTM TXM bypass Black Hat 2026 Calif Chollima
site.cloud.google.com Coruna March 2026 Rocket SPTM
littlelailo Coruna Rocket writeup SPTM
SPTM TXM bypass CVE research -opa334 -site:reddit.com -site:t.me
site.support.apple.com "23296" "17.4"
SPTM TXM bypass conference 2024 2025
site.blog.calif.io "Chollima"
site.blog.calif.io "M5"
SPTM bypass research CVE-2026-145396 TXM
"TXM" "bypass" "CVE" -site:reddit.com -site:raw.githubusercontent.com -site:tin-z.github.io
"SPTM" "bypass" "Black Hat"
```

Some searches failed and search ranking overrepresented recently created research notebooks and secondary jailbreak summaries. Secondary sources (The Apple Wiki, news/community articles, aggregate research notebooks) were used to discover original links, not as proof of exploitability. Broad TXM searches also returned **Eclipse ThreadX “txm_module” vulnerabilities**, unrelated to Apple's TXM and excluded.

No malware infrastructure, exploit payloads, or user devices were contacted or tested. No GitHub source was compiled/run. Mutable README/main-branch URLs were not pinned to commits, so this is a dated retrieval snapshot, not a guarantee of historical content. The parent firmware workstream should validate precise binaries, stable/beta build identities, and CVE mappings separately. Official slide PDF direct retrieval and X content access were limited; indexed snippets are labeled as such. Detailed conference recordings and all CVE databases were not exhaustively surveyed. Material dated after the cutoff is excluded (for example a search hit advertising a 27.3.1 TXM corpus was not adopted). No claim of exhaustiveness or absence of private/unindexed/unpublished bypasses is warranted.

---

Source note: `research/apple-sptm-advisories.md`

# Apple advisories, CVE records, and SPTM attribution

Research date: **30 December 2026** (harness date). Scope: public Apple advisories, Apple Platform Security, Apple Security Research, and Apple-authored CVE records. This note contains no exploit-development instructions. Researcher technical reports, opa334 material, and firmware analysis are intentionally outside this workstream.

## Bottom line

- **Confirmed:** Apple lists **CVE-2026-145402** and **CVE-2026-145396** under **Secure Exclaves** in the security content of **iOS/iPadOS 27.3**, released **14 December 2026**. Both explicitly require an attacker who **“has already achieved kernel code execution”** and describe possible bypass of **“kernel memory protections.”** [A1]
- **Confirmed affected/fixed comparison:** Apple's current CNA records mark **iOS and iPadOS versions below 27.3 as affected** and identify 27.3 as fixed. Thus **27.2.1 falls inside the stated affected range**. This is a vendor version-range statement, not an independently reproduced bypass on every model. [C1][C2]
- **Not confirmed by these sources:** Neither entry nor either Apple CNA description calls the issue an **SPTM bypass**, identifies a vulnerable SPTM function, or states that the monitor itself is compromised. The supported conclusion is **post-kernel-execution kernel-memory-protection bypass, attributed by Apple to Secure Exclaves**. Converting that to a named SPTM bypass requires additional evidence. [A1][C1][C2]
- Apple explicitly distinguishes SPTM from TXM and says a TXM compromise does **not automatically translate** into an SPTM bypass. Apple also places SPTM on **A15-or-later and M2-or-later SoCs**. The advisory's much broader “Available for” list must not be treated as an SPTM hardware list. [P1]

## 1. iOS 27.3 versus 27.2.1

### Release evidence

| Release | Date stated in Apple's advisory | Relevant content |
|---|---|---|
| iOS 27.2.1 / iPadOS 27.2.1 | **9 November 2026** | Nine listed CVEs across AirPlay, App Intents, Bluetooth, brotli, CoreUtils, Messages, rapportd. No Secure Exclaves/SPTM entry and neither 145402 nor 145396 appears. [A2] |
| iOS 27.3 / iPadOS 27.3 | **14 December 2026** | Secure Exclaves entries for both 145402 and 145396, plus separate privilege-elevation CVE-2026-145421. [A1] |

Absence from 27.2.1's advisory alone would not prove vulnerability. **The affirmative affected-version evidence comes from Apple's CNA ranges**, below. Also, release date, advisory publication date, and CVE publication date are separate events: the two current CVE records were published on **14 December 2026**, and updated on **16 December 2026**. [C1][C2]

### Exact relevant entries

| CVE | Apple component | Prerequisite and impact (verbatim) | Fix description (verbatim) | Credit |
|---|---|---|---|---|
| CVE-2026-145402 | Secure Exclaves | “An attacker that has already achieved kernel code execution may be able to bypass kernel memory protections” | “A memory corruption issue was addressed with improved memory handling.” | Apple |
| CVE-2026-145396 | Secure Exclaves | Same prerequisite and impact | “An integer overflow was addressed with improved input validation.” | Stefan Esser (Calif) |

Source for all cells: Apple's iOS/iPadOS 27.3 advisory. [A1]

Both entries state availability for **iPhone 11 and later; iPad Pro 12.9-inch 4th generation and later; iPad Pro 11-inch 2nd generation and later; iPad Air 4th generation and later; iPad 9th generation and later; iPad mini 6th generation and later**. This describes the update/entry availability; it does not explicitly demonstrate identical reachability on every listed device. [A1]

**Separate issue:** CVE-2026-145421 is also under Secure Exclaves, but its wording is simply “An attacker may be able to elevate their privileges,” addressed with additional restrictions for a permissions issue, credited to Apple. It does not state the same kernel-execution prerequisite or memory-protection-bypass outcome. Do not conflate the three. [A1]

### Current Apple CNA affected ranges and fixes

Both records have the same product ranges and fix list. They use `versionType: custom`, with a lower value of `0` and `lessThan` the listed fixed version. [C1][C2]

| Product / branch | Affected range as encoded | Fixed version stated by Apple |
|---|---|---|
| iOS and iPadOS | 0 to below 27.3 | iOS 27.3 and iPadOS 27.3 |
| iPadOS older branch | 0 to below 26.7.4 | iPadOS 26.7.4 |
| macOS Sequoia | macOS range below 15.8.4 | 15.8.4 |
| macOS Tahoe | macOS range below 26.7.4 | 26.7.4 |
| macOS Golden Gate | macOS range below 27.3 | 27.3 |
| tvOS | 0 to below 27.3 | 27.3 |
| visionOS | 0 to below 27.3 | 27.3 |
| watchOS | 0 to below 27.3 | 27.3 |
| HomeView Software | 0 to below 27.3 | HomeView Software Version 27.3 |

These broad ranges **do not establish the historical introduction version**. In particular, do not interpret `0` as proof that the implementation existed in every ancient release. Branch-specific names come from the CNA fix descriptions, while the macOS affected objects themselves contain three generic macOS ranges. The current records list **iPadOS**, not iOS, for the 26.7.4 older-branch fix. [C1][C2]

### Exploitation status and scoring caveat

Apple's two relevant advisory entries contain **no statement that exploitation was observed**. CISA's ADP containers in the retrieved CVE records encode SSVC `Exploitation: none` at **14 December 2026**. That is a dated assessment, not proof that exploitation has never occurred. [A1][C1][C2]

The ADP CVSS 3.1 score is **7.4**, with a local/high-complexity vector and `PR:N`. This **must not override Apple's explicit prior-kernel-code-execution prerequisite**. The scoring belongs to CISA ADP, not Apple's CNA prose, and is not evidence of a standalone unprivileged or remote exploit. [C1][C2]

## 2. What Apple explicitly says about SPTM

Apple Platform Security's **Operating system integrity**, published **28 January 2026**, says: [P1]

- SPTM and TXM work together to protect user and kernel process page tables against modification, including when an attacker has kernel write capabilities and can bypass control-flow protections.
- SPTM uses a higher privilege level than the kernel; the lower-privileged TXM enforces code-execution policies.
- A TXM compromise does **not automatically translate to an SPTM bypass**, because of privilege separation and governed trust.
- On **A15 or later and M2 or later**, SPTM with TXM replaces PPL.
- PPL and SPTM enforce signed/trusted execution except on macOS, which is designed to run arbitrary code; other security properties, including page-table protection, remain on supported platforms.
- SPTM protects the kernel allocator backing store and tag storage as part of Tag Confidentiality Enforcement; MIE is separately described as available on **A19 and M5 or later**.

Apple's **9 September 2025** MIE blog likewise explicitly names SPTM as protecting kernel allocator backing storage and tags even in the presence of kernel compromise. It does **not connect the two 2026 CVEs to SPTM**. [B2]

**Attribution rule:** Distinguish (a) a bug in SPTM itself, (b) a different component's ability to defeat a protection SPTM helps enforce, and (c) generic kernel-memory-protection wording. The retrieved advisories establish (c), with Secure Exclaves as the component; they do not select (a) or (b). [A1][P1]

## 3. Historical memory-protection-bypass fixes (not automatically SPTM)

These are useful comparable impact classes, not proof that the same mitigation or vulnerable component is involved in the 2026 fixes.

| CVE | Apple's stated prerequisite/outcome | Fixed iOS/iPadOS version and release date | Other fixed versions in Apple CNA | Explicit SPTM attribution in cited Apple/CNA material? |
|---|---|---|---|---|
| CVE-2023-32424 | Already achieved kernel code execution → bypass kernel memory **mitigations** | **16.4**, **27 March 2023** | watchOS 9.4 | **No.** Generic mitigation wording. [H1][H2] |
| CVE-2023-41981 | Already achieved kernel code execution → bypass kernel memory **mitigations** | **17**, **18 September 2023**; older branch **16.7**, **21 September 2023** | macOS Ventura 13.6, Sonoma 14; tvOS 17; watchOS 10 | **No.** Generic mitigation wording; Apple credits Linus Henze of Pinauten GmbH. [H3][H4][H5] |
| CVE-2024-23225 | Arbitrary kernel read/write → bypass kernel memory **protections**; Apple aware of report of possible exploitation | **17.4**, **5 March 2024**; older-branch fix **16.7.6** | macOS Monterey 12.7.4, Ventura 13.6.5, Sonoma 14.4; tvOS 17.4; visionOS 1.1; watchOS 10.4 | **No.** Component **Kernel** in iOS advisory. [H6][H7] |
| CVE-2024-23296 | Arbitrary kernel read/write → bypass kernel memory **protections**; Apple aware of report of possible exploitation | **17.4**, **5 March 2024**; older-branch fix **16.7.8**, **13 May 2024** | macOS Monterey 12.7.6, Ventura 13.6.7, Sonoma 14.4; tvOS 17.4; visionOS 1.1; watchOS 10.4 | **No in the cited Apple/CNA evidence.** Component **RTKit** in iOS advisory. Any researcher attribution to SPTM/PPL needs separate sourcing. [H6][H8][H9] |
| CVE-2024-27840 | Already achieved kernel code execution → bypass kernel memory **protections** | **17.5** and **16.7.8**, **13 May 2024** | macOS Monterey 12.7.5, Ventura 13.6.7; tvOS 17.5; visionOS 1.2; watchOS 10.5 | **No.** Component **Kernel**, anonymous researcher; iOS advisory entry added **10 June 2024**. [H10][H11] |

Historical fix dates must not be replaced by a page's current “Published Date” or the CVE publication date. For example, the 16.4 advisory says release **27 March 2023**, its 32424 entry was added **31 October 2023**, and the CNA record was published **10 January 2024**. The 17.4 advisory's current publication date is **5 February 2025**, but it explicitly says release **5 March 2024**. [H1][H2][H6]

## 4. Apple bounty categories: explicit SPTM naming versus current labels

The **10 October 2025** Apple Security Research bounty-evolution announcement explicitly labels an example chain **“App sandbox escape: Attack from app sandbox to SPTM bypass”**, changing its maximum from **$150,000 to $500,000**. The announcement says changes take effect in **November 2025** and emphasizes outcomes on the latest hardware/software and verifiable chains. This is **explicit first-party SPTM naming**, but **not a CVE attribution or proof that any particular bypass exists**. [B1]

The live categories page retrieved on this research date uses broader endpoint labels: [B3]

| Category | Endpoint | Maximum |
|---|---|---|
| App sandbox escape | Kernel | $500,000 |
| Browser attack | Kernel | $1,000,000 |
| Network attack without user interaction | Kernel | $2,000,000 |
| Network attack with user interaction | Kernel | $1,000,000 |
| Wireless proximity targeting Apple-designed radio components | Application processor | $1,000,000 |

Current categories require Target Flags where indicated; beta-feature/regression bonuses are **50%**, specific Lockdown Mode protection bypass bonuses **100%**, combined **150%**. The live guidelines require latest publicly available software/hardware with standard configurations for stated rewards, reproducible and validated security impact, and timely confidential submission. They explicitly exclude theoretical/infeasible AI-discovered issues lacking proper validation. **A vulnerability's CVE/credit or an apparent firmware diff is not itself evidence of eligibility for the maximum chain award.** [B3][B4]

## 5. Confidence and search limitations

- **High confidence:** exact Apple advisory wording, release dates, credits, and current Apple CNA affected/fixed ranges; all directly retrieved or located in primary-source search results and cited below.
- **High confidence within this source scope:** the retrieved 27.3 entries/CNA prose do not explicitly name SPTM. This is a scoped observation, not a claim that no other public source identifies them.
- **Moderate confidence in completeness:** historical coverage is representative, **not exhaustive**. Searches included Apple domains with “bypass kernel memory protections,” “kernel memory mitigations,” “SPTM,” and “Secure Page Table Monitor,” plus exact CVE IDs. Search results are ranking-limited, and year-filtered searches sometimes returned advisories whose pages were revised years after their actual release.
- Searches can return mirrors, AI-generated security reports, vendor aggregations, and contradictory stale records. Those were not used to establish the two 2026 CVEs' current product ranges or exact SPTM attribution. Direct Apple/CNA content takes priority.
- The Apple guide redirected to an English Hong Kong locale; wording and its publication date were still available. Feature-table checkmarks are images and can disappear in search extraction; the explicit SoC footnote is the basis for the hardware statement.
- No independent exploitation reproduction, device test, firmware comparison, earliest-introduction analysis, or comprehensive KEV recheck was performed. No exploit availability conclusion is inferred from silence in an advisory.

## Primary-source references

- **[A1]** Apple, *About the security content of iOS 27.3 and iPadOS 27.3*, release/publication 14 December 2026: https://support.apple.com/en-us/150141
- **[A2]** Apple, *About the security content of iOS 27.2.1 and iPadOS 27.2.1*, release/publication 9 November 2026: https://support.apple.com/en-us/149715
- **[C1]** Apple CNA, CVE-2026-145402, published 14 December 2026, updated 16 December 2026: https://cveawg.mitre.org/api/cve/CVE-2026-145402 ; human-facing record: https://www.cve.org/CVERecord?id=CVE-2026-145402
- **[C2]** Apple CNA, CVE-2026-145396, published 14 December 2026, updated 16 December 2026: https://cveawg.mitre.org/api/cve/CVE-2026-145396 ; human-facing record: https://www.cve.org/CVERecord?id=CVE-2026-145396
- **[P1]** Apple Platform Security, *Operating system integrity*, published 28 January 2026: https://support.apple.com/guide/security/operating-system-integrity-sec8b776536b/web
- **[B1]** Apple, *A major evolution of Apple Security Bounty*, 10 October 2025: https://security.apple.com/blog/apple-security-bounty-evolved/
- **[B2]** Apple SEAR, *Memory Integrity Enforcement: A complete vision for memory safety in Apple devices*, 9 September 2025: https://security.apple.com/blog/memory-integrity-enforcement/
- **[B3]** Apple Security Bounty, live *Categories*: https://security.apple.com/bounty/categories/
- **[B4]** Apple Security Bounty, live *Guidelines*: https://security.apple.com/bounty/guidelines/
- **[H1]** Apple, iOS/iPadOS 16.4 advisory: https://support.apple.com/en-us/102880
- **[H2]** Apple CNA, CVE-2023-32424: https://cveawg.mitre.org/api/cve/CVE-2023-32424
- **[H3]** Apple, iOS/iPadOS 17 advisory: https://support.apple.com/en-us/120949
- **[H4]** Apple, iOS/iPadOS 16.7 advisory: https://support.apple.com/en-us/120329
- **[H5]** Apple CNA, CVE-2023-41981: https://cveawg.mitre.org/api/cve/CVE-2023-41981
- **[H6]** Apple, iOS/iPadOS 17.4 advisory: https://support.apple.com/en-us/120893
- **[H7]** Apple CNA, CVE-2024-23225: https://www.cve.org/CVERecord?id=CVE-2024-23225
- **[H8]** Apple CNA, CVE-2024-23296: https://cveawg.mitre.org/api/cve/CVE-2024-23296
- **[H9]** Apple, iOS/iPadOS 16.7.8 advisory: https://support.apple.com/en-us/120898
- **[H10]** Apple, iOS/iPadOS 17.5 advisory: https://support.apple.com/en-us/120905
- **[H11]** Apple CNA, CVE-2024-27840: https://cveawg.mitre.org/api/cve/CVE-2024-27840

---

Source note: `research/sptm-b1-b3-diff.md`

# Source-reported SPTM diff: iOS 27.0.1 / 27.2 Beta 1 → 27.2 Beta 3 (iPhone18,4)

Research date: 2026-12-30. Scope: consolidation of the public repository analysis at [SlGJNF/iOS27.0.1-SPTM-Research](https://github.com/SlGJNF/iOS27.0.1-SPTM-Research) (README fetched in full this session), plus independently verified acquisition metadata. **Report-only: no firmware downloaded, no binaries decoded, no scripts run, no exploit developed.** All binary-level findings below are researcher-reported and attributed; none were independently reproduced in this workstream.

## Provenance and verification status

- The diff analysis is authored by the repository owner (`SlGJNF`, redirected from `IvanIVGrozny`), credits opa334 for patch-boundary information and Lakr233 for the TLB research idea, and explicitly states: **"This document characterises the fix. It does not present a working exploit."**
- The repository contains **no firmware binaries and no releases**; the README describes extraction from stock IPSWs.
- Acquisition metadata for both beta builds was independently confirmed against Apple's CDN before the report-only clarification (HTTP 200, sizes/SHA-256 via HEAD, BuildManifest build IDs `24B5084k`/`24B5099f`, `iPhone18,4`, board `d23ap`, chip `0x8150`). No IPSW was downloaded.
- The README includes a five-entry corrections log documenting prior analytical errors (dead instrumentation misread, gate offset `0x148`→`0x91`, spin bound 7,488→200,000 ticks, status-register role). This is transparency about method, and also a reason to treat fine-grained numbers as author-reported rather than settled.

## Corpus

| Build | Kernelcache | SPTM image |
|---|---|---|
| 27.0.1 | `24A446` | `SPTM-820.40.18` |
| 27.2 beta 1 | `24B5084k` | `SPTM-820.40.18` |
| 27.2 beta 3 | `24B5099f` | `SPTM-820.40.23` |

**Key researcher observation:** 27.0.1 and 27.2 beta 1 ship a **byte-identical SPTM image**. **[CORRECTED 2026-12-30: FALSE — independently decoded, 27.0.1 ships `SPTM-820.0.22` (820.0.x branch), not b1's `820.40.18`; the race-window function shape is nevertheless identical, so the fix delta below remains the right reference for the 27.0.1 race. See [`sptm-binary-verification.md`](sptm-binary-verification.md) §1–2.]** The entire SPTM delta of this period is beta 1 → beta 3, so a 27.0.1 → beta 3 SPTM diff equals the beta 1 → beta 3 delta. This makes the reported diff directly relevant to the user's requested 27.0.1 comparison, and it warns against attributing two releases' worth of unrelated change to a single fix.

## Scale of the change (researcher-reported)

| Metric | beta 1 | beta 3 | delta |
|---|---|---|---|
| SPTM `__text` size | `0x61340` | `0x62038` | **+3,320 B** |
| `dmb ish` full barriers | 3 | **27** | **+24** |
| `hint #62` | 4 | 10 | +6 |
| reads of `S3_3_C14_C0_6` (tick counter) | 18 | 41 | +23 |
| reads of `S3_3_C14_C0_0` | 7 | 23 | +16 |
| strings | — | — | +21 added, 3 removed |

## Added/removed strings (selected)

```
+ uat_sync_outer_tlb_sapt_flush
+ VIOLATION_T8110_DART_UNGANG_GAPF_RACE
+ uat_dekkerlock_lock / uat_dekker_gate_lock
+ verify-gmmu-tlbis-at-sync / gmmu-tlbis-at-retype
+ gmmu-tlbi-verification-reg / gmmu-tlbi-verification-bit
+ %s: Failed to verify TLBI
+ %s: UAT Dekker {lock,gate} acquisition timed out after %llu ns ...
+ %s: relaxed_rw_protections and allow_pte_remap are not supported together
- wrprot
```

## Guarded functions (researcher-reported, matched by string anchors)

| Function | beta 1 | beta 3 | size b1→b3 |
|---|---|---|---|
| `sptm_uat_remove_ctx_id` | `0x…0b7acc` | `0x…0c7acc` | 0x420 → 0x5c4 |
| `sapt_update_permissions_uat_unmap_sync` | `0x…0b847c` | `0x…0c8620` | 0x34c → 0x4f4 |
| `sptm_uat_prepare_fw_unmap_continue` | `0x…0b95b0` | `0x…0c98fc` | 0x34c → 0x4f0 |
| `uat_state_get_root_table_paddr` | `0x…0b8100` | `0x…0c82a4` | 0x37c → 0x37c (**unchanged**) |

The three translation-**mutation** functions each grew ~0x1A8; the read-only accessor grew by exactly zero — the guard is placed where translations change, not where they are inspected.

## Mechanism characterized by the source

- A **per-CPU mutual-exclusion gate** (single byte at `per-CPU state + 0x91`, bit 0; five test sites, one clear site) implemented as a Dekker-style lock.
- A bounded spin against an SPTM-private tick counter: deadline `0x30d40` = **200,000 ticks ≈ 8.33 ms** at 24 MHz — a millisecond-scale budget suggesting long guarded sections.
- **24 new `dmb ish` full barriers** — the densest structural change, indicating an ordering fix.
- The gate serializes SPTM against the **GPU's GMMU TLBI engine** (the release-site function references 209 strings including `/arm-io/sgx`, `agx-address-space-mgmt-mode`, `gmmu-*`, `/arm-io/sapt`).
- An **opt-in GMMU TLBI verification** path via boot properties (`verify-gmmu-tlbis-at-sync` requires `gmmu-tlbi-verification-reg`), with "Failed to verify TLBI" as an engineering/debug panic rather than a shipping-user crash.
- A new refusal: a PTE that can be remapped may no longer also have relaxed read/write protections.
- An undocumented status register `S3_3_C4_C2_1` is used as a check-then-barrier (16 masked reads, 0 comparisons, 0 poll loops — excluding counter or quiesce-wait semantics).

**Source's interpretation:** the beta-1 window allowed a PTE write and TLBI issue unordered and unserialized against the GPU's concurrent invalidation engine; if the GMMU completed an invalidation for an overlapping range inside the window, the GPU could retain a translation the page table no longer describes. Beta 3 closes this on three axes: ordering (barriers), exclusion (per-CPU gate), and verification (optional TLBI confirmation). The researcher calls this the signature of a **concurrent TLB-invalidation race** being closed.

## Reachability — negative result

The source analyzed `AGXDeviceUserClient` in `com.apple.AGXG18P` (18 selectors, 12 live, 6 error-path) and found only statistical-sampling/power-telemetry stubs: **no live handler issues an unmap, permission change, or stage-2 table access.** On the analyzed build, the AGX user client is excluded as a driver for the guarded UAT mutation. Reachability of the race from an unprivileged context therefore remains unexplained; other in-kernel paths or other kexts are not ruled out.

## What this diff does and does not establish

- **Supports:** a substantial, researcher-observed synchronization hardening of SPTM's translation-mutation paths between 27.2 beta 1 and beta 3, on iPhone18,4/T8150, with 27.0.1 shipping the pre-change SPTM image (820.40.18). This is consistent with — but does not confirm — the rumored 27.2 Beta 3 SPTM-bypass patch.
- **Does not establish:** that the change fixes a bypass usable on 27.0.1; any attacker-reachable path (the most obvious surface is excluded); a CVE mapping; whether beta 2 already contained the change (boundary unresolved); or any working exploit. The source itself presents none.
- **Boundary caveat:** opa334's October 17 statement names "27.2 Beta 3" as the rumored patch and is the README's stated information source, but opa334's wording is explicitly a rumor. No Apple source connects these binary changes to the October claim or to CVE-2026-145396/145402 (which Apple fixed in 27.3 under Secure Exclaves).

## Reproduction pointers (not executed under report-only scope)

The README's Appendix B describes extraction (`Firmware/sptm.t8150.release.im4p` → LZFSE `bvx2` decode → arm64e Mach-O), the expected decoded sizes (**1,261,600 bytes** for 27.0.1/b1, **1,327,136** for b3), and verification scripts (barrier census, gate-byte scan, function pairing, timeout-constant decode, status-register census, AGX jump-table dump). None of these were run in this workstream; they are recorded so the diff's claims can be independently checked later if scope changes.

## Sources

- Repository README (fetched in full): https://raw.githubusercontent.com/SlGJNF/iOS27.0.1-SPTM-Research/main/README.md
- Repository: https://github.com/SlGJNF/iOS27.0.1-SPTM-Research
- opa334 patch-boundary statement (rumor-framed): https://infosec.exchange/@opa334/117456791363298956
- Verified beta acquisition metadata: `research/corrected-comparison-sources.md`

---

Source note: `research/corrected-comparison-sources.md`

# Corrected comparison sources: iPhone Air, iPhone18,4

Verified 2026-12-30. Scope: public-source/report verification only. No complete IPSW, SPTM image, or kernelcache was downloaded; no utility was created or executed from the research repository. Small read-only HTTP ranges retrieved ZIP directory and BuildManifest metadata before the report-only clarification. No actual binary patch comparison is claimed.

## Outcome

**Exact Apple-hosted URLs for both 27.2 beta 1 (`24B5084k`) and beta 3 (`24B5099f`) are publicly published and accessible.** Both returned HTTP 200 to HEAD requests, with byte sizes and SHA-256 metadata from Apple's HTTPS CDN. Small ZIP metadata reads independently confirmed their BuildManifest build numbers and support for `iPhone18,4`. The exact beta pair is therefore obtainable in principle, but was not obtained as binaries here.

The requested report boundary remains **27.0.1 (`24A446`) versus the reported 27.2 beta 3 (`24B5099f`) fix boundary**. Source availability is not proof of the reported fix or a completed patch diff.

## Exact URLs and Apple response metadata

These UUID-bearing URLs were copied from public catalogs, not guessed. All three HEAD requests returned HTTP 200 without changing the URL; responses included `Accept-Ranges: bytes` and `Content-Type: binary/octet-stream`.

### iOS 27.0.1 — 24A446

<https://updates.cdn-apple.com/2026FallFCS/91255a6b-fab1-4e33-a38a-6de41a2bb61c/iPhone18,4_27.0.1_24A446_Restore.ipsw>

- Apple `Content-Length`: **12,508,232,245 bytes**.
- Apple `Last-Modified`: `Sat, 26 Sep 2026 23:41:56 GMT`.
- Apple `x-amz-meta-digest-sha256`: `31bb0febff538c8f5c7695216bc2e4f3f55c66c489b8835d035428000fe55693`.
- Discovery source: <https://api.ipsw.me/v4/device/iPhone18,4?type=ipsw>. Its entry identifies version `27.0.1`, build `24A446`, matching size/URL/SHA-256, release time `2026-09-28T18:54:24Z`, and `signed: false`.
- The same API response did not contain either requested beta build. That catalog omission does **not** establish beta unavailability.

### iOS 27.2 beta 1 — 24B5084k

<https://updates.cdn-apple.com/2026FallSeed/591ff3e4-9b74-448e-b6a7-1a2ddc83fd07/iPhone18,4_27.2_24B5084k_Restore.ipsw>

- Apple `Content-Length`: **12,678,012,834 bytes**.
- Apple `Last-Modified`: `Mon, 14 Sep 2026 11:33:57 GMT`.
- Apple `x-amz-meta-digest-sha256`: `8011429201dd5e31eff879d6a748bd35004d65cf8b9fbd9a8413617fb0d8bb24`.
- Public discovery source: <https://ipsw.dev/download/iPhone18,4/24B5084k>. Its HTML publishes this exact URL in the download link and copy-link field, and supplies the matching SHA-256. The catalog labels it `27.2 beta`, released September 16, 2026, unsigned.

### iOS 27.2 beta 3 — 24B5099f

<https://updates.cdn-apple.com/2026FallSeed/749c9b50-0689-481a-8c1f-87fbe3e432ad/iPhone18,4_27.2_24B5099f_Restore.ipsw>

- Apple `Content-Length`: **12,686,423,611 bytes**.
- Apple `Last-Modified`: `Sat, 03 Oct 2026 15:51:43 GMT`.
- Apple `x-amz-meta-digest-sha256`: `e578a8669d096ef56a78eb3fe8a4e6a26592db41620c6e419e525c6998d72991`.
- Matching exact public links:
  - <https://ipsw.dev/download/iPhone18,4/24B5099f>
  - <https://ipsw.io/download/iPhone18,4/24B5099f>
  - <https://ipswbeta.dev/ios/27.x/27.2-beta-3>
- Catalogs label it beta 3, released October 5, 2026, unsigned. IPSW.dev and IPSW.io supply the same SHA-256 as the Apple HEAD response.
- Their displayed sizes (`12.69 GB` versus `11.82 GB`) are consistent with decimal versus binary units for the exact Apple byte count, despite both being labeled GB.

Catalog signing status was not independently checked with TSS. Download availability and restore signing are different questions; this work neither restores nor recommends installing anything.

## Apple-derived BuildManifest and ZIP metadata

Read-only, bounded HTTP ranges on the exact beta URLs returned HTTP 206. ZIP64 directory metadata located `BuildManifest.plist`; only that compressed metadata member was retrieved and decompressed in memory. Its uncompressed length and ZIP CRC were checked. No metadata was saved as a separate artifact.

| Field | Beta 1 | Beta 3 |
|---|---|---|
| `ProductBuildVersion` | `24B5084k` | `24B5099f` |
| `ProductVersion` | `27.2` | `27.2` |
| `SupportedProductTypes` | `[iPhone18,4]` | `[iPhone18,4]` |
| `Info.DeviceClass` | `d23ap` | `d23ap` |
| `ApBoardID` | `0x0A` | `0x0A` |
| `ApChipID` | `0x8150` | `0x8150` |
| Uncompressed BuildManifest size | 874,914 bytes | 874,884 bytes |
| BuildManifest SHA-256, computed locally | `0c8f62bb945f25665a33a2000cc855b0a210422a20188bd97a61eb21b76a215d` | `9480d15da142eec3a7ee4896d51b4fd9baad3c8006d03e5cbff98a528e140ca7` |

Each manifest contained three build identities: `Developer Erase Install (IPSW)`, `Developer Upgrade Install (IPSW)`, and `Recovery Customer Install`.

The ZIP directory lists `Firmware/sptm.t8150.release.im4p` in both:

| ZIP member metadata | Beta 1 | Beta 3 |
|---|---:|---:|
| Compressed size | 213,202 bytes | 215,036 bytes |
| Uncompressed IM4P size | 213,846 bytes | 215,638 bytes |

These are ZIP directory sizes, **not** decoded Mach-O sizes or evidence of a particular code change. No `Manifest` key containing `sptm` was present in the examined identities, so no SPTM component digest was established from these manifests. The member itself was not fetched.

## Research repository: provenance and limits

Sources:

- Repository: <https://github.com/SlGJNF/iOS27.0.1-SPTM-Research>
- README: <https://raw.githubusercontent.com/SlGJNF/iOS27.0.1-SPTM-Research/main/README.md>
- Pinned observed tree: <https://github.com/SlGJNF/iOS27.0.1-SPTM-Research/tree/84a5c7dd8151a253cc51ec4e99235db689aa3b95>
- Recursive tree API: <https://api.github.com/repos/SlGJNF/iOS27.0.1-SPTM-Research/git/trees/main?recursive=1>
- Releases API: <https://api.github.com/repos/SlGJNF/iOS27.0.1-SPTM-Research/releases>

At inspection, the complete recursive tree contained a README and Python analysis scripts, **no IPSWs, BuildManifests, SPTM binaries, or kernelcaches**. The releases API returned an empty list. The README refers to local corpus paths that are not distributed by this repository.

The README reports:

- `24A446` and `24B5084k`: `SPTM-820.40.18` and byte-identical decoded SPTM images.
- `24B5099f`: `SPTM-820.40.23` and the reported synchronization changes.
- Decoded image sizes: 1,261,600 bytes for 27.0.1/beta 1 and 1,327,136 bytes for beta 3.

Those are **research-author claims**, not observations reproduced here. In particular, the README's equality assertion concerns decoded SPTM content; it also says the IM4P envelopes differ. Do not turn that assertion into a verified hash equality.

Distinguish three provenance levels:

1. **Research report/scripts:** useful for identifying a claimed boundary and candidate member; not independent firmware evidence.
2. **Source-provided binaries, if acquired elsewhere:** require an explicit origin and independently verified component hashes. None were supplied by the inspected public repository.
3. **Apple-derived firmware:** the exact HTTPS Apple URLs above, with independently observed CDN metadata and beta BuildManifest identities, provide a stronger acquisition source. The whole-IPSW SHA-256 values here are Apple response metadata, corroborated by catalogs, **not hashes computed over downloaded IPSWs**. Full archive/component integrity and Apple cryptographic signatures were not verified.

## Safe report conclusions

- **Supported:** both exact beta builds have public, responding Apple URLs and Apple-derived metadata matching iPhone18,4/T8150. The previously suggested absence from ipsw.me is a catalog limitation, not a blocker.
- **Supported only as attribution:** the repository reports a beta 1 → beta 3 SPTM change and reports equality between 27.0.1 and beta 1 decoded SPTM images.
- **Not established:** the actual binary delta, precise introduction build, security impact, root cause, exploitability, or linkage to a particular Apple advisory/CVE.
- **Boundary caution:** even if the equality assertion is later verified, it places a reported change after beta 1 and by beta 3; it does not show whether beta 2 first contained it. A 27.0.1 → beta 3 report cannot attribute every intervening change to one security fix.
- **Current delivery:** report only. No IPSW/SPTM acquisition or patch-diff implementation is needed or claimed.

---

Source note: `research/krw-exploitation-analysis.md`

# KRW + the alleged SPTM TLB-invalidation race: exploitation analysis for iOS 27.0.1 (iPhone18,4)

Research date: 2026-12-30. Scope: analytical consolidation of the public race characterization ([`sptm-b1-b3-diff.md`](sptm-b1-b3-diff.md)) under the assumption of a **pre-existing kernel read/write (KRW) primitive** on 27.0.1 (`24A446`). **This is attack-strategy analysis only. No exploit was developed, no code written, no device tested, no firmware decoded.** Speculation is explicitly marked; nothing here has been validated, and the public record (opa334, Nov 3: "we don't have a sample available"; "allegedly incredibly cursed and it won't be easy to reconstruct it using patchdiffing") indicates no one has publicly demonstrated this bypass.

## 1. Why KRW alone is not enough — and why KRW changes the problem

SPTM's entire design goal is to protect page tables and protected memory **against an attacker who already has kernel read/write**. Apple's own documentation states SPTM/TXM protect page tables "including when attackers have kernel write capabilities." So KRW does not itself defeat SPTM — that is the whole point of the monitor, and why a separate SPTM bypass is the missing jailbreak piece on A14+ (per opa334, Nov 3).

What KRW **does** change is *reachability*, which was the race's unsolved blocker:

- The public diff analysis excluded the AGX user client as a trigger for UAT stage-2 mutations — its negative result closed the *userland* path.
- With KRW, userland reachability is no longer required. The attacker can invoke or corrupt **in-kernel** paths directly: fake IOKit calls, hijack existing kernel threads, or patch kernel-side GPU-driver state.
- The race's two participants — the CPU-side SPTM translation mutation and the GPU-side GMMU invalidation engine — both become, in principle, controllable by an attacker with KRW plus kernel-execution influence (KRW typically implies the ability to redirect kernel control flow, e.g., via PAC-aware means, or at minimum to corrupt kernel data that drives both sides).

## 2. Race anatomy relevant to exploitation (from the public diff, pre-fix 820.40.18)

On 27.0.1/b1, in each guarded mutation function (`sptm_uat_remove_ctx_id`, `sapt_update_permissions_uat_unmap_sync`, `sptm_uat_prepare_fw_unmap_continue`), the pre-fix sequence is roughly:

```
write PTE                     (CPU, SPTM)
------ unordered window ------
issue TLBI (uat_sync_outer_tlb_sapt_flush)   (CPU, SPTM)
```

with **no barrier ordering the PTE write against the TLBI, and no mutual exclusion against the GPU's GMMU invalidation engine**, which independently invalidates overlapping ranges.

**Exploitation-relevant consequences of the fix's shape:**

- The fix's gate serializes SPTM against the **GMMU TLBI engine** — so the racing second party is the GPU, not another CPU.
- The ~8.33 ms spin budget (200,000 ticks) implies the designers expected the guarded section to be **long-held** — indirect evidence the window is not a two-instruction sliver, which matters for winnability.
- `VIOLATION_T8110_DART_UNGANG_GAPF_RACE` names a DART (system IOMMU) **un-ganged invalidation** race on a different SoC (T8110) — a second, related surface, but on T8150 the primary characterized surface is the GMMU.
- Verification was made **opt-in** via boot properties ("verify-gmmu-tlbis-at-sync"), meaning production devices almost certainly run *unverified* TLBIs — the assumption the race violates.

**What a win yields:** if the GMMU completes an invalidation for an overlapping range inside the window, the GPU retains a **stale translation** that the page table no longer describes. SPTM subsequently retypes/reprotects that physical memory believing the GPU's mapping is gone — but the GPU's TLB still maps it. The GPU then has read/write access to physical memory SPTM considers protected (unmapped, or retyped to a more restrictive permission).

## 3. The GPU as the write primitive KRW cannot be

This is the same class of idea as Rocket (per public Coruna analysis): the GPU coprocessor becomes the **confused deputy** that writes to memory its supervisor (SPTM) believes is inaccessible.

Candidate chain shape (hypothetical, unvalidated):

1. **KRW → drive a UAT stage-2 mutation from inside the kernel** — invoke or corrupt the kernel-side GPU mapping lifecycle (the in-kernel callers of the three guarded functions, e.g., through the AGX kext's address-space management) so SPTM unmaps/retypes a GPU-shared physical range.
2. **KRW → cause the GMMU to issue an invalidation for an overlapping range at the right moment** — e.g., a forged GPU command buffer, or corrupting the graphics shared-region state so the GPU's own MMU management invalidates the same range concurrently.
3. **Win the window** — the GMMU's invalidation lands between the PTE write and SPTM's TLBI, leaving the stale entry live in the GMMU TLB.
4. **Immediately use the stale mapping** — KRW-directed GPU work (a shader/compute or blit path) writes through the stale GMMU entry into physical pages SPTM has since protected. Targets would be whatever a jailbreak needs beyond KRW: trust-cache-adjacent structures, kernel page tables themselves, or TXM-visible data.

**Critical limitation of step 4 — transience:** a stale TLB entry is a *windowed* primitive. Any subsequent full GMMU flush (context switch, larger invalidation, GPU power state change) kills the stale translation. The bypass is not a persistent capability; the write must be performed inside the window or the race must be re-won and held. A durable jailbreak primitive likely requires either (a) repeating the race on demand, or (b) using the one windowed write to disable whatever makes re-racing hard — speculative and unassessed.

## 4. Candidate strategies and their blockers

### Strategy A — KRW-driven in-kernel invocation of the guarded mutators

Directly call or corrupt state consumed by `sptm_uat_remove_ctx_id` / `sapt_update_permissions_uat_unmap_sync` / `sptm_uat_prepare_fw_unmap_continue`, with attacker-chosen arguments describing a victim physical range.

- *Prerequisites:* kernel control flow influence (KRW alone may be insufficient without a PAC-aware hijack); knowledge of the in-kernel call sites, their argument structures, and which physical ranges are valid victims; ability to keep the kernel alive while deliberately racing its own MMU paths.
- *Blockers:* the guarded functions' **in-kernel callers are not characterized in the public diff** — the analysis identified the SPTM side, not the kernel-side drivers of these paths. Reconstructing the caller graph is prerequisite work. Deliberately invoking MMU-mutation paths risks panics that are indistinguishable from success signals without instrumentation.

### Strategy B — GPU-side invalidation control

Use KRW to make the GPU's GMMU TLBI engine issue invalidations for overlapping ranges at controlled moments (forged command buffers via the AGX command-queue structures, or corruption of the address-space-management state referenced by the gate-release function's 209-string cluster: `agx-address-space-mgmt-mode`, `gfx-shared-region-base`, `issue-gmmu-tlbis-at-retype`).

- *Prerequisites:* reverse-engineering the GMMU invalidation submission path (publicly uncharacterized); controlling GPU-side timing from the CPU without a round-trip delay exceeding the window.
- *Blockers:* the **window width on silicon is unknown** (the source lists it as an open question). If it is tens of cycles, CPU-orchestrated GPU submission latency (µs-scale) may make the race practically unwinnable by ordering alone, requiring either a high-frequency retry loop with jitter, or a semantically forced collision (making the *same* range be mutated by both parties, so the race is structural rather than timed).
- *Note:* `issue-gmmu-tlbis-at-retype` in the string cluster suggests **retype** operations themselves trigger GMMU invalidations — a same-range structural collision may be the intended trigger shape, i.e., the victim range is the one being retyped, and the race is between SPTM's own TLBI for the retype and the GMMU's retype-triggered invalidation of the same range.

### Strategy C — Timing orchestration

KRW to pin the racing thread to a chosen CPU core, pre-spin the Dekker-absent pre-fix path, and align the PTE write with a GPU-side invalidation in flight (the pre-fix image has no gate, so there is no spin budget to exhaust — the window is simply open).

- *Blockers:* same unknown window width; no public measurement exists. The 8.33 ms figure describes the *fix's* tolerance, not the bug's width, and must not be read as the exploitable window size.

### Strategy D — DART ungang angle (T8110 violation string)

`VIOLATION_T8110_DART_UNGANG_GAPF_RACE` suggests the same fix family addresses a DART un-ganged (batched-invalidations-split) race on other silicon. On T8150, the characterized surface is GMMU; whether a DART-side analogue exists on the target SoC is **not established by the public diff**. Treating this as a parallel attack surface on iPhone Air would require separate analysis.

## 5. What the historical precedent (Rocket) does and does not license

Rocket is the established public precedent for "GPU coprocessor defeats SPTM-class protection": a microPPL boundary breach on the GPU coprocessor with downstream application-processor protected-memory impact. It validates the *class* of strategy — the GPU is a plausible bypass vehicle. It does **not** validate this race: Rocket was a different bug (resume-state handling), on different firmware (≤17.4-era), with a known working sample. No sample exists for this race. Every "the GPU can do it" inference above is class-level reasoning, not mechanism-level proof.

## 6. Honest assessment of viability

| Question | Status |
|---|---|
| Does KRW remove the reachability blocker? | Partially — it removes the *userland* reachability requirement (AGX exclusion is moot), but kernel-side callers of the mutators are publicly uncharacterized. |
| Is the race winnable with KRW? | Unknown. The window width is unmeasured; GPU-submission latency vs. window size is the open quantitative question. |
| Does a win yield a useful SPTM bypass? | Plausibly a *windowed* GPU-write primitive into SPTM-protected physical memory; persistence is unaddressed. |
| Has anyone done this? | No public demonstration. opa334 reports the bypass patched in beta 3 is "incredibly cursed" to reconstruct and no sample is available; he also believes it is "above the silicon ceiling" for LLM-assisted reconstruction. This analysis is exactly the kind of reconstruction-by-fix-shape he flags as hard, and it does not claim to have succeeded where he indicates failure. |
| Does this constitute a working bypass for 27.0.1? | **No.** This document identifies prerequisites, candidate trigger shapes, and blockers. Every strategy above contains at least one uncharacterized component (in-kernel callers, GMMU submission path, window width, persistence). |

## 7. Concrete next steps if research scope is ever expanded (not executed)

Ordered by dependency, from the public record:

1. Reproduce the diff analysis independently (README Appendix B: LZFSE-decode the SPTM im4p from 27.0.1 and beta 3 archives; verify the barrier census and byte-identical 27.0.1/b1 claim).
2. Characterize the **in-kernel callers** of the three guarded mutators in the 27.0.1 kernelcache — what kernel/GPU-driver code drives UAT mutations, with what arguments, from which threads.
3. Characterize the **GMMU TLBI submission path** (`issue-gmmu-tlbis-at-retype` consumers) and measure the race window on hardware with the research-device/boot-property instrumentation that enables verification.
4. Only then evaluate winnability and trigger shape (structural same-range collision vs. timed retry).

Each step is analysis/research; none was performed under the report-only scope of this report.

## Sources

- Race characterization (researcher-reported): [`sptm-b1-b3-diff.md`](sptm-b1-b3-diff.md) ← https://github.com/SlGJNF/iOS27.0.1-SPTM-Research
- opa334 statements on sample availability and difficulty: https://infosec.exchange/@opa334/117553947632435234 , https://infosec.exchange/@opa334/117461272770416402
- Apple SPTM/TXM design intent (protection against kernel-write attackers): https://support.apple.com/guide/security/operating-system-integrity-sec8b776536b/web
- Rocket precedent (GPU as bypass vehicle): https://littlelailo.github.io/writeups/coruna.html , https://github.com/alfiecg24/Titan

---

Source note: `research/vulnerability-surface-hypotheses.md`

# Vulnerability surface and hypotheses: the alleged SPTM race on iOS 27.0.1

Research date: 2026-12-30. Scope: consolidation of already-collected public evidence into (a) a vulnerability-surface map — where, per public sources, the alleged bypass exists — and (b) explicitly labeled hypotheses framed as falsifiable research questions. **This note originates no exploitation methodology; no exploit was developed, tested, or validated.** Every hypothesis below is marked as unconfirmed and includes the evidence that would confirm or refute it.

## 1. Vulnerability surface — where it exists per public evidence

### 1.1 Version axis

| Version / build | SPTM image | Evidence status |
|---|---|---|
| ≤ 27.0.1 (`24A446`) | `820.40.18` (pre-fix) | Researcher-reported: byte-identical SPTM between 27.0.1 and 27.2 beta 1 — so the pre-fix image is what 27.0.1 ships. Earlier 27.0 builds: not characterized in the retrieved diff. |
| 27.2 beta 1 (`24B5084k`) | `820.40.18` (pre-fix) | Researcher-reported via barrier census and decoded-image comparison. |
| 27.2 beta 2 | **Unknown** | Not characterized by any retrieved source. The fix's introduction boundary is unresolved — the README compares only b1 and b3. |
| 27.2 beta 3 (`24B5099f`) | `820.40.23` (fix present) | Researcher-reported; matches opa334's October 17 rumor statement ("27.2 Beta 3 is rumored to have patched an SPTM bypass"). |
| 27.2.1 (`24B156`) and later | Post-fix lineage | Inferred: released after the patch boundary, so presumably contains the fix. **Not directly verified** — no retrieved source compares beta 3 against 27.2.1/27.3 SPTM images. opa334's December 15 advice ("if you are on A14+, stay where you are") treats 27.2.1 as patched for this bypass. |

**Honest boundary statement:** the affected version floor is not established. The diff proves 27.0.1 and beta 1 share the pre-fix image; it does not prove the vulnerable code was *introduced* at 27.0, nor how far back the same race-shaped code exists (Apple's CNA ranges for the separate Secure Exclaves CVEs start at "0", which is a vendor convention, not an introduction date). Apple's iOS 27.3 advisory CVEs (145396/145402, Secure Exclaves) do not map to this race in any retrieved source.

### 1.2 Hardware axis

| SoC / device class | Status per public evidence |
|---|---|
| **T8150 (A19 Pro, iPhone Air `iPhone18,4`)** | Directly characterized: the diff analysis names `iPhone18,4 (T8150)`, extracts `sptm.t8150.release.im4p`, and the kernel-side AGX exclusion (`com.apple.AGXG18P`) is on this build. This is the only fully characterized target. |
| **T8110 (A15 class)** | Suggested by the fix's `VIOLATION_T8110_DART_UNGANG_GAPF_RACE` string and by `reyyanbereka2010-dotcom/sptm-dart-diff` (T8110/A15, 27.0.1 vs 27.2 b3, DART retyping TOCTOU claims — static, unproven, AI-assisted per its own description). A related-but-separate surface; not verified. |
| **A17 Pro (`iPhone16,2`)** | `dunkeyyfong/ios27-sptm-agx-uat-race` analyzes the same race shape on A17 Pro/27.0.1, "static analysis only, no on-device proof of concept." Suggests the pre-fix pattern is not T8150-specific. |
| **A14+ generally** | opa334 (Nov 3): "A14+ still needs the n-day SPTM bypass" — implies the bypass class applies to SPTM-era devices (A15+ per Apple's hardware table; A14 nuance is his wording, unverified). |
| **A12/A13** | opa334: these don't need the SPTM bypass (momentarius PPL bypass covers them per Dopamine 3.0 notes, 16.6–26.0.1). Out of surface. |

### 1.3 Prerequisites axis

Per the combined public record, exploiting the alleged race would require **all** of:

1. **A kernel read/write primitive on the target** — publicly, the Calif/0xjohnny kernel exploit is the candidate for newer builds (opa334 Dec 14: "most likely able to be backported"; version ceiling unspecified in his posts). For iPhone Air/27.0.1 specifically, nothing retrieved establishes a public KRW.
2. **A way to drive the guarded UAT stage-2 mutation** — the AGX user client is excluded on this build (negative result); the in-kernel callers are publicly uncharacterized. Subagent research pending.
3. **A way to make the GMMU TLBI engine race the same range** — trigger path publicly uncharacterized. Subagent research pending.
4. **The race to be winnable on silicon** — window width unmeasured anywhere in the public record.

## 2. Hypotheses — labeled, falsifiable, unvalidated

### H1 — Structural-collision hypothesis (trigger shape)

**Statement:** the exploitable configuration is not a timed retry but a *semantic* collision: the victim range is the one being retyped, and the race is between SPTM's own TLBI for the retype and the GMMU's retype-triggered invalidation of the same range (inferred from the fix string `issue-gmmu-tlbis-at-retype`).

- **Supporting evidence:** the fix's gate serializes SPTM against the GMMU engine; `issue-gmmu-tlbis-at-retype` appears in the 209-string cluster of the gate-release function.
- **What would confirm:** characterization of the GMMU submission path showing retype operations always trigger a same-range GMMU invalidation. **What would refute:** finding that retype-triggered invalidations are already serialized pre-fix by a different mechanism.
- **Status:** unconfirmed inference from fix shape.

### H2 — Window-scale hypothesis (winnability)

**Statement:** the race window is wide enough to be practically winnable (µs-scale, not cycle-scale), because the fix's designers budgeted an 8.33 ms spin for the *fixed* code path.

- **Supporting evidence:** the 200,000-tick spin budget implies guarded sections can be long; the fix added 24 barriers rather than a single check, consistent with a substantial window.
- **Important counter-caution:** the 8.33 ms figure describes the fix's *tolerance*, not the bug's width. The window could still be cycle-scale.
- **What would confirm/refute:** direct measurement on instrumented hardware. None exists publicly.

### H3 — Transient-primitive hypothesis (what a win yields)

**Statement:** a race win yields a *windowed* GPU-write primitive into SPTM-protected physical memory (via stale GMMU TLB entry), not a persistent bypass; persistence requires either re-racing on demand or using the single windowed write to establish a durable primitive.

- **Supporting evidence:** TLB entries are invalidated by subsequent full flushes (context switch, larger invalidation, GPU power transition); nothing in the fix suggests the stale entry could survive.
- **What would confirm:** an analysis showing a durable mapping state (e.g., page-table-level residue) can be created inside the window. **What would refute:** demonstration that any win is immediately self-limiting.
- **Status:** architectural inference; unvalidated.

### H4 — In-kernel-caller hypothesis (reachability with KRW)

**Statement:** with KRW plus kernel-execution influence, the guarded mutators (`sptm_uat_remove_ctx_id`, `sapt_update_permissions_uat_unmap_sync`, `sptm_uat_prepare_fw_unmap_continue`) are reachable from in-kernel GPU-driver paths (address-space teardown/permission changes), whose triggering events are attacker-influenceable via corrupted IOKit state.

- **Supporting evidence:** the functions' names describe context removal, unmap-sync, and firmware-unmap continuation — lifecycle operations; lifecycle operations are event-driven (context destruction, buffer remap) and event-driven kernel paths are typically influenceable by KRW-corrupted state.
- **What would confirm:** the pending subagent characterization of actual in-kernel callers. **What would refute:** finding the callers are reachable only at boot or by Apple-signed GPU firmware.
- **Status:** the most load-bearing unverified assumption in the analysis.

### H5 — Cross-SoC hypothesis (surface breadth)

**Statement:** the same race-shaped defect exists across SPTM-era SoCs (T8110 via the DART-ungang violation string; A17 Pro via the dunkeyyfong static analysis), meaning the surface is a family, not a single-SoC bug.

- **Supporting evidence:** two independent research artifacts reference the same fix window on different SoCs; the fix image names a T8110 violation.
- **What would refute:** finding the T8110 string refers to a different, already-fixed issue; or that A17 Pro analysis misidentified the boundary.
- **Status:** plausible, unverified; each SoC would need its own diff confirmation.

### H6 — No-persistence-of-fix hypothesis (Apple's response)

**Statement:** the 27.2 beta 3 fix is the complete closure; later releases (27.2.1/27.3) contain it unchanged, and the separate Secure Exclaves CVEs fixed in 27.3 are *unrelated* issues.

- **Supporting evidence:** opa334's Dec 15 advice treats 27.2.1 as patched for this bypass; no source links the 27.3 CVEs to the October rumor.
- **What would confirm:** a direct beta 3 vs 27.2.1/27.3 SPTM image comparison — **not performed** anywhere in the retrieved record, and outside the report-only scope.
- **Status:** reasonable inference, unverified at the binary level.

## 3. Explicit non-claims

- No hypothesis above has been validated on any device or image.
- This note does not supply trigger design, win strategy, or persistence mechanics beyond the public fix-shape inferences already documented.
- The hypotheses exist to organize the pending subagent findings and to state in advance what evidence would settle each question. They are research questions, not exploit steps.

## 4. Sources

All claims trace to the already-collected workstreams: [`sptm-b1-b3-diff.md`](sptm-b1-b3-diff.md), [`opa334-sptm.md`](opa334-sptm.md), [`public-sptm-disclosures.md`](public-sptm-disclosures.md), [`apple-sptm-advisories.md`](apple-sptm-advisories.md), [`krw-exploitation-analysis.md`](krw-exploitation-analysis.md), and [`corrected-comparison-sources.md`](corrected-comparison-sources.md).

---

Source note: `research/krw-primitives-27.0.1.md`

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

---

Source note: `research/krw-gmmu-paths.md`

# GPU-side GMMU TLB-Invalidation Submission Paths on iOS 27.0.1 (iPhone18,4 / T8150) — Public-Source Survey for KRW Attack-Surface Analysis

**Scope:** read-only literature research on public repositories and papers. No exploit development, no firmware downloads, no device access. Characterizes, per public sources: how GMMU invalidations are submitted, what controls their timing/ranges, whether a CPU-side (or KRW-assisted) attacker can influence them, and what the second-party SPTM↔GMMU coordination looks like.

**Date of research:** 2026-12-30. **Method:** websearch + webfetch of public GitHub repositories and arXiv. Every claim below carries a provenance label:

- **[FETCHED]** — the containing document was fetched in full via webfetch during this session and the claim was read directly in it.
- **[SEARCH-EXCERPT]** — the claim appeared in a websearch result snippet; the containing document was *not* fetched in full. Treat as lower confidence.
- **[INFERRED]** — a source's own inference/hypothesis, reproduced as such (not established fact).

A note on source reliability: all primary repos are independent third-party reverse-engineering efforts, several self-labeled as AI-generated (the Ping-2o/duper-cves swarm docs; the sptm-dart-diff repo description says "analysis by Claude Opus 5.5"). None of this is Apple-verified. Where sources disagree, the disagreement is recorded rather than resolved.

---

## 0. Executive summary

1. **The second party in the race is the GPU's GMMU TLBI engine, driven by GFX/RTK firmware** — not another CPU. Multiple independent repos converge on this from independent string/disassembly evidence on different SoCs (T8150, T8130, T8140, T8110, d94ap).
2. **GMMU invalidations are software-issued, asynchronous, and never waited on in 27.0.1.** SPTM's *own* PE TLBI sequence is architecturally correct (`DSB OSHST → TLBI …OSNXS → DSB OSHNXS`); the GMMU is outside that shareability domain, is not covered by any PE TLBI on these SoCs, and completion is only observable via a DT-described register/bit pair the pre-fix code never reads.
3. **Retype operations do trigger GMMU TLBIs of the retyped range** (`perform_gmmu_tlbi_if_needed`, `issue-gmmu-tlbis-at-retype=1`) — the structural same-range collision hypothesis is supported by strings present in *both* pre-fix and post-fix builds; what 27.2 adds is (gated) *verification*, not issuance.
4. **The 27.2 "fix" is DeviceTree-gated off on every device whose tree public researchers have parsed** (`verify-gmmu-tlbis-at-sync` absent on d94ap and t8140 across 27.0.x/27.2/27.3), so the Dekker gate/verify path is inert there.
5. **CPU-side influence is well-supported statically**: a normal Metal app (and a fortiori a GL1/KRW attacker) can drive both sides — SPTM UAT mutations via unmap/re-back selectors, and GMMU invalidation pressure via its own unmaps and command-buffer submission. On-device testing (one public report) shows the race triggers at 93.75% but **SAPT hardware blocks every stale access** (AccessRevoked, 0/64 stale samples), making the stale-translation path a SAPT question, not a TLBI question, on that hardware.

---

## 1. SlGJNF/iOS27.0.1-SPTM-Research (T8150 / iPhone18,4 — the exact target device)

**Provenance: [FETCHED]** — full README fetched from `github.com/SlGJNF/iOS27.0.1-SPTM-Research` (4 commits, 95 stars; repo also mirrored as `IvanIVGrozny/iOS27.0.1-SPTM-Research` with identical content seen in search results, **[SEARCH-EXCERPT]** for the mirror).

### 1.1 Corpus

- Compares SPTM `Firmware/sptm.t8150.release.im4p` across 27.0.1 (`24A446`, SPTM-820.40.18), 27.2b1 (`24B5084k`, SPTM-820.40.18), 27.2b3 (`24B5099f`, SPTM-820.40.23).
- **Key observation:** 27.0.1 and 27.2b1 ship a *byte-identical* SPTM image on T8150; the whole delta is b1→b3 (+3,320 B `__text`; `dmb ish` 3→27, i.e. +24 full barriers).

### 1.2 The GMMU TLBI engine and the new string surface

21 strings added in b3, including the full GMMU cluster:

```
uat_sync_outer_tlb_sapt_flush      verify-gmmu-tlbis-at-sync / gmmu-tlbis-at-retype
uat_dekkerlock_lock / uat_dekker_gate_lock
gmmu-tlbi-verification-reg / gmmu-tlbi-verification-bit
"%s: Failed to verify TLBI"  "%s: The GMMU TLBI verification register should be 8B-aligned"
"%s: UAT Dekker {lock,gate} acquisition timed out after %llu ns (spun for %llu cycles)"
```

### 1.3 The 209-string cluster around the gate-release function

The function containing the gate release (`0xfffffff0270cbecc`) references **209 strings**, including: `/arm-io/sgx`, `agx-address-space-mgmt-mode`, `issue-gmmu-tlbis-at-retype`, `verify-gmmu-tlbis-at-sync`, `gfx-shared-region-base`, `gfx-shared-l2-region-base`, `gmmu-tlbi-verification-reg`, `gmmu-tlbi-verification-bit`, `gpu-region-base/size`, `gfx-handoff-base/size`, `/arm-io/sapt`, `uat_bootstrap_parse_dt`. **[FETCHED §6]**

> Repo's conclusion **[INFERRED by source]**: "The gate serialises SPTM against the GPU's GMMU TLBI engine. It is not another CPU in SPTM — b1 contains zero occurrences of `uat_dekker` anywhere."

### 1.4 How GPU-side invalidations are triggered/observed (per this repo)

- `verify-gmmu-tlbis-at-sync` and `gmmu-tlbis-at-retype` are **device-tree/boot properties**; a third string — `verify-gmmu-tlbis-at-sync is enabled but gmmu-tlbi-verification-reg is not set` — makes the dependency explicit. **[FETCHED §7]**
- **Verification is opt-in** (DT-gated); `Failed to verify TLBI` is a debug/engineering panic, "consistent with a researcher observing it on a device provisioned with the boot property set." **[FETCHED §7]**
- The gate: one byte at per-CPU state +0x91, bit 0; exactly five test sites (the five guarded functions: `sptm_uat_remove_ctx_id`, `sapt_update_permissions_uat_unmap_sync`, `sptm_uat_prepare_fw_unmap_continue`, `uat_state_get_root_table_paddr` + one more) and one clear site. Spin deadline `now + 0x30d40` = 200,000 ticks ≈ **8.33 ms** at 24 MHz — a millisecond-scale budget the repo reads as evidence the guarded section can be held for genuinely long periods. **[FETCHED §5]**
- The bug shape (repo's model, **[INFERRED by source]**): in b1 the guarded region was `write PTE` → *GPU GMMU TLBI can complete here* → `issue TLBI (uat_sync_outer_tlb_sapt_flush)`; the PTE write is unordered against the TLBI issue and neither is serialised against the GPU's concurrent invalidation engine. "If the GMMU completes an invalidation for an overlapping range between the two, the GPU retains a translation the page table no longer describes." **[FETCHED §8]**

### 1.5 Reachability (negative result relevant to KRW planning)

- `AGXDeviceUserClient` in `com.apple.AGXG18P` is the only user client class in the GPU kext; its `externalMethod` (17 selectors) resolves to thin stubs around a shared body passing `#0x20` buffer sizes and `pre_sample_idx` — "statistical sampling / power telemetry, not mapping." **"On this build the AGX user client does not reach UAT mutation."** **[FETCHED §11]** (See §4.3: the *IOGPUFamily* user client on other SoCs does reach it — a different kext.)
- Open questions table: "Is verification enabled on production devices? — likely no (boot-property gated)"; "How wide is the b1 window on silicon? — device question." **[FETCHED §10]**

---

## 2. dunkeyyfong/ios27-sptm-agx-uat-race (A17 Pro / T8130 / iPhone16,2)

**Provenance: [FETCHED]** — full README fetched from `github.com/dunkeyyfong/ios27-sptm-agx-uat-race`. Static analysis only; the repo explicitly states no on-device PoC and no reliable primitive. (A ~30-line mojibake section near the end of the fetched README appears to be a paste-artifact draft of §8–11; content around it was coherent.)

### 2.1 The second party in the race

- **The second party is the AGX RTK (GFX coprocessor) firmware**, `armfw_g16p.im4p`, which already in 27.0.1 serialises its own UAT idle/wake/flush paths with a **Dekker lock** (`_dekkerlock_lock` @ `0xfffffc000005C8B0`, peer ID `w1=1`, lock at `state_object+0x10`: flag0 u8 / flag1 u8 / pad / turn u32). **[FETCHED §3.2]**
- SPTM's `sptm_uat_remove_ctx_id` in 27.0.1 takes only its internal `ttbat_lock` (`H+0x60`, CAS) and does **not** participate in the AGX Dekker protocol. "Because the two domains use different (non-overlapping) mutual exclusion, writes to shared UAT state (slot, context_id, enabled flags) are not mutually excluded by construction." **[FETCHED §1, §4]**
- 27.2 adds the missing half: `uat_dekkerlock_lock`, `uat_dekker_gate_lock`, `uat_sync_outer_tlb_sapt_flush` in six SPTM UAT functions + the DT property `verify-gmmu-tlbis-at-sync`. **[FETCHED §1, §3.1]**

### 2.2 Shared-state aliasing on A17 Pro

- RTK-mutated state: `state+0x638` (idle/wake flag), `+0x11`, `+0x14`. The repo flags as its **single most important open question** whether the 27.2 gate flag at `H+0x648` is the same word RTK writes at `state+0x638` ("decides whether the race touches genuinely shared memory"), and states the alias is **inferred from matching roles and RTK patchbay symbols (`__rtk_patch_uat_ppl_shared_base`, `__rtk_patch_uat_ppl_shared_l2_phys`), not proven by pointer tracking**. **[FETCHED §3.1, §4.2, §7]**

### 2.3 How invalidations could be induced (UAT race timing)

- **Userland trigger paths** (repo's race table, **[FETCHED §5]**): Thread 1 (SPTM path) — create/destroy a GPU command queue or context via `IOGPUDeviceUserClient`/Metal, or kill a GPU client task → `AGXGartG16` (`sub_fffffff0083B6A4C`, mode flag byte at `0xfffffff00B3F5DE8` bit 0 selects IOUAT vs AGX-internal path) → `removeClientContextID` (`0xAFAB72C`) → **ioctl `0xBEE1` (`UAT_PPL_IOCTL_REMOVE_CONTEXT_ID`)** → SPTM `sptm_uat_remove_ctx_id`. Thread 2 (RTK path) — submit GPU work, let it idle past DT-configured timers (`gpu-idle-off-delay-ms`, `gpu-fender-idle-off-delay-ms`, `gpu-fw-early-wake-timeout-ms`), then wake → `AGXFirmwareKextRTBuddy::powerStateChange` (`0xfffffff0083132BC`) → RTBuddy message → `__rtk_mmu_uat_idle`/`wake` (Dekker peer 1).
- **Observability without KRW**: SPTM telemetry counters via AGXG16P — `kern.sptm.event_counters.UAT_UNMAP_PROCESSED`, `...UAT_UNMAP_MARKED`, `...UAT_UNMAP_UNMARKED` — "useful as race detectors"; drift under concurrent queue-teardown + GPU idle/wake "says where to point the KRW observer." **[FETCHED §3.3, §4.10]**
- **KRW role** (repo's staged plan, **[FETCHED §6]**): Terminus KRW (ANE-based KRW on iOS 27/A17 Pro, credited to "The Revealer Project") used read-only to baseline the mode flag, `H` pointer, slot array, `context_id`; later as an observer polling shared state during the controlled race. "A panic caused by racing is *not* a bypass… The only useful outcome is a clean primitive without a panic." **[FETCHED §1, §4.11]**
- Dekker timeout on this SoC/build recorded as `0x3D40` = 15,680 ticks — **differs from SlGJNF's 0x30d40** (different SoC image or mis-decoded `movz/movk` chain; SlGJNF documents that exact pitfall in its corrections log). Neither value is independently verified here.
- Repo's own open-question list includes whether the 27.2 Dekker path fails open or closed on timeout, and notes "if it proceeds anyway, the fix narrows the window rather than closing it." **[FETCHED §4.12, §7]**

---

## 3. reyyanbereka2010-dotcom/sptm-dart-diff (T8110 / A15)

**Provenance: [FETCHED]** — README and EVIDENCE.md both fetched from raw.githubusercontent.com. Repo self-describes as "a analysis by Claude Opus 5.5". Companion automation repo `sptm-dart-diffs` seen via **[SEARCH-EXCERPT]** only.

### 3.1 The claimed DART/retyping TOCTOU

- Target: `t8110dart_verify_bypass` (`sub_fffffff0270bfb0c`, 360 B / 90 insns in 27.0.1) → `sub_fffffff0270c058c` (1,088 B / 272 insns in 27.2, +202%). **[FETCHED EVIDENCE §2]**
- Claimed root causes in 27.0.1: (1) no mutual exclusion; (2) only combined `read_refcnt` checked, no IOMMU-specific counter; (3) **"issue asynchronous GMMU TLBI; returns immediately without waiting for hardware acknowledgment / drain"** — during this drain latency, "peripheral DMA engines holding cached translations could execute physical read/write operations against the retyped memory." **[FETCHED README §3]**
- Claimed 27.2 remediation: `mrs x9, currentg` world check; `casab` atomic Dekker acquire; independent `iommu_read_refcnt` (FTE+0x42) must be 0 and ≤ `read_refcnt`; then "Hardware GMMU TLBI Drain Wait": poll loop reading `gmmu-tlbi-verification-reg`, spin until the verification bit is acknowledged; release gate lock. **[FETCHED EVIDENCE §3]**
- String diff (50 added) includes the same GMMU TLBI verification family (`verify-gmmu-tlbis-at-sync`, `gmmu-tlbi-verification-reg/bit`, "Failed to verify TLBI", 8B-alignment check, "verify-gmmu-tlbis-at-sync is enabled but gmmu-tlbi-verification-reg is not set"). **[FETCHED EVIDENCE §4]**

### 3.2 Invalidation timing on T8110/A15

The repo's position: baseline 27.0.1 issues the DART-path TLBI **fire-and-forget** (`bl dart_invalidate_tlb` with no drain wait); 27.2 makes it synchronous via the verification register. **[FETCHED README/EVIDENCE]** — i.e., on T8110 the same async-completion window is claimed for the DART/IOMMU side that other repos claim for the GMMU side.

### 3.3 Caveats and contradictions (recorded, not resolved)

- **Terminology drift:** this repo calls the DART TLBI a "GMMU TLBI" throughout; on T8110 the subsystem in question is DART (dispatch table 3 / `IOMMU_ID_DART_T8110`), while "GMMU" elsewhere denotes the AGX GPU MMU via UAT. The shared `gmmu-tlbi-verification-*` string family suggests SPTM uses one verification mechanism for IOMMU-family TLBIs, but the repos do not agree on naming.
- **Contradiction with AzozzALFiras/iOS-Research (fetched, §4.4 below):** its re-verified finding F2 states the `iommu_read_refcnt` field (FTE+5) and its invariant are **new in 27.2** (string count 0 in 27.0.1, 2 in 27.2; byte `ldaddb` on FTE+5 only exists in 27.2), i.e. "a new accounting field plus a guard on it — defense-in-depth, not a fix for a 27.0.1 bug," because the field does not exist in 27.0.1. The sptm-dart-diff repo's framing of the missing counter as a 27.0.1 *flaw* is therefore contested by a second independently-fetched source.
- The related `sptm-lab` repo **[SEARCH-EXCERPT]** frames the same window cautiously: "If a physical page is marked protected while a previously issued DART mapping is still usable, a non-secure DMA client may have a one-shot access window before the stale mapping is drained" — a *suspected timing property* to audit, "not evidence by itself that the attached firmware is exploitable on hardware."

---

## 4. AGX command buffers, GMMU management from the CPU side, and SPTM↔GPU stage-2 coordination

### 4.1 arXiv 2510.09272 — "Modern iOS Security Features — A Deep Dive into SPTM, TXM, and Exclaves" (Steffin & Classen, Oct 2025)

**Provenance: [FETCHED]** — full HTML fetched; key UAT/IOMMU tables read directly from the saved full text.

What it establishes (iOS 18-era, T8110-heavy, pre-27.x):

- XNU reaches IOMMUs through SPTM dispatch **table ID 7 = UAT** (13 endpoints, base `0x700000000`; `_uat_ioctl`, `_uat_get_ptep`, `_uat_init`); table 3 = T8110dart; the "subsystems" of prior research are in fact dispatch-table IDs. **[FETCHED]**
- `IOMMU_ID_UAT = 3`; the IOMMU bootstrap function is called for SART, NVMe, UAT, DART_T8020; `register_iommu` for UAT uses permissions 0x2, registered for XNU_DOMAIN. **[FETCHED]**
- SPTM is the sole authority for frame retyping; the kernel cannot write a PTE itself — every mapping change is a request SPTM validates against policy.

What it does **not** cover: the GMMU TLBI race, Dekker locking, `verify-gmmu-tlbis-*`, or any 27.x-era GPU coordination. The paper predates those changes entirely; it supplies the dispatch architecture (how the CPU side *submits* UAT work to SPTM) but nothing on GPU-side invalidation semantics. Any claim that this paper covers UAT/SAPT/GFX TLBI coordination would be false.

### 4.2 The UAT kernel interface (Snapintosh docs, macOS 27 / T8140 kernelcache)

**Provenance: [FETCHED]** — `Snapintosh/Snapintosh/docs/AGX.md`.

- "XNU reaches the GPU MMU through SPTM domain 0, table 7: 14 endpoints" — `INIT_STATE`, `DESTROY_STATE`, `MAP_TABLE`, `UNMAP_TABLE`, `MAP_BEGIN`/`_CONTINUE`, **`PREP_FW_UNMAP_BEGIN`/`_CONTINUE`**, `UNMAP_BEGIN`/`_CONTINUE`, `SET_CTX_ID`, `REMOVE_CTX_ID`, `GET_INFO`. **[FETCHED]**
- GPU tables: 16 KiB granule, three levels of 11 index bits; "unlike the CPU side there is nothing to shadow: the CPU's MMU never walks them." **[FETCHED]**
- The `sgx` DT node "carries policy, for example `issue-gmmu-tlbis-at-retype`, which ties the GPU MMU to SPTM's frame retype path." **[FETCHED]**

### 4.3 The Metal → kernel → SPTM submission chain (Ping-2o/duper-cves swarm docs, T8140)

**Provenance: [FETCHED]** — `51_sptm_reachability.md` and `52_sptm_hw_semantics.md` fetched in full. Both self-label as **AI-generated security research** with claim grades (PROVEN / CONFIRMED / SHAPE / REFUTED); grades below are the source's own.

`51_sptm_reachability.md`:

- Full selector-level chain closed statically: sandboxed Metal app → `AGXMetalG17P.bundle` → IOGPU.framework → `IOGPUDeviceUserClient::externalMethod` (56-entry dispatch table) → sel 0x08 `s_new_resource`, 0x19 `s_submit_command_buffers`, **0x25 `resource_detach_backing`, 0x26/0x27 `resource_replace_backing_{bytes,ranges}`** → `IOGPUMemory::detach` → driver unmap → `IOUAT prepareFWUnmap` (PPL ioctl `UAT_PPL_IOCTL_PREPARE_UNMAP`) → "GFX firmware completes the unmap and issues the GMM TLBI." **[FETCHED §2]**
- Sandbox `container` profile allows the IOGPU connection; the only entitlement on the path (`com.apple.private.gpu-restricted`) *removes* selectors rather than granting any. "A normal sandboxed Metal app qualifies." **[FETCHED §3]**
- **The two parties, answered:** (1) "the SPTM side (PTE composition + TLBI) runs in the app's own syscall/IOKit context; the GMMU invalidation is performed by the **GFX firmware**, which the app also drives through its own unmaps… the app is one process but the race is between two engines (SPTM on the CPU, GMMU in firmware)". (2) The app only has to keep GPU work resident on the VA range while tearing the resource down / re-backing it. "No second process, no privileged peer is needed." **[FETCHED §4]**
- Window: last stage-2 PTE store → TLBI = 30 instructions statically; widened by per-page PTE loops, unmap batching (`fUnmapListCount < IOUAT_UNMAP_LIST_MAX_SIZE`), and the IOGPU mapping thread as a second CPU thread. The repo reads Apple's 8.33 ms spin budget as "Apple's own estimate that the peer can hold the window for a long time, which argues the race is routinely winnable, not exotic." **[FETCHED §5]**
- AGX-side async unmap evidence: string `AGXSecureGart::unmap "Timed out waiting for FW to process secure unmap after %llu ns"`. **[FETCHED §4]**

### 4.4 Hardware semantics: what does and does not invalidate the GMMU (Ping-2o `52_sptm_hw_semantics.md`, T8140)

**Provenance: [FETCHED]** — fetched in full. The most rigorous single document found on the actual invalidation semantics.

- **SPTM's own TLBI is correct:** the guarded window contains the canonical `DSB OSHST → TLBI ASIDE1OSNXS → DSB OSHNXS`; the local TLBI *is* waited on. "Fire-and-forget" is true of the **GMMU peer**, not SPTM's own TLBI. **[FETCHED §2.1]**
- **No implicit GMMU invalidation exists:** DT declares `tlbi-flushes-smmu` only on display DARTs (`dart-disp0`, `dart-dispgrt`), **never on `sgx`**; SPTM's TLBI forms are the NXS (non-XS-domain) variants in every build; "the GMMU TLB is not a TLBI participant on t8140." No IOMMU snoops page tables for mutations. **[FETCHED §3, §4.1]**
- **GMMU TLBI completion is a software-visible register bit:** `gmmu-tlbi-verification-reg` (8-byte-aligned DT value, mapped VA stored at `[uat+0x88]`), `gmmu-tlbi-verification-bit` (range-checked [0,63], stored at `[uat+0x90]`), `verify-gmmu-tlbis-at-sync` (boolean at `[uat+0x81]`, enables the whole gate). The fixed function dereferences the register, shifts by the bit, panics "Failed to verify TLBI" if set — "a completion oracle for the GMMU invalidation, and the pre-fix build has no equivalent." **[FETCHED §4.2]**
- **Kernel side has no alternative synchronization:** `pmap_iommu_unmap_internal` (37 insns) and the IOUAT unmap entry (266 insns) contain **zero barriers** and no TLBI; contrast the DART driver, which does poll (`"flush timed out waiting for…"`). **[FETCHED §5]**
- **Fix gating on t8140:** `verify-gmmu-tlbis-at-sync` absent from the main DeviceTrees of 27.0 (24A435), 27.2 (24B115), and 27.3 (24C65) ⇒ `[uat+0x81]=0` ⇒ gate skipped. Caveat recorded by the source: only the main DeviceTree is inspectable; SPTM receives a DT in the iBoot handoff region, though the parsimonious reading (SPTM reads `issue-gmmu-tlbis-at-retype` from the main tree) says it sees this tree. **[FETCHED §4.4]**
- **The single decisive unknown:** the GMMU's fill-vs-invalidate ordering for the same translation — whether a GMMU walk that read the pre-update entry can still install its result after the GMMU invalidation completes. "Nothing in the statically available artifacts settles it." Runner-up: whether the firmware's invalidation is complete for the whole UAT context or leaf-scoped/ganged (a "ganged invalidation that misses the victim entry would leave a stale translation with no race at all"). **[FETCHED §6, §7]**

### 4.5 AzozzALFiras/iOS-Research (d94ap / iPhone17,2; corroborating, independently diffed)

**Provenance: [FETCHED]** — `27.0.1/sptm/reports/findings.md`, `27.0.1/sptm-bypass/reports/gmmu-tlbi-device-test.md` fetched in full; `three-version-diff.md`, `evidence/gmmu-tlbi-devicetree-gating.md`, `27.3/sptm/README.md`, `diffs/README.md` seen via **[SEARCH-EXCERPT]**.

- **F1 mechanism (retype path, d94ap):** retype uses a per-GPU-context generation scheme (`reqGen`/`completedGen` per asid). 27.0.1 bumps `reqGen`, issues `SysOp_W(0,9,1,2, asid<<0x30)` (GPU-MMU TLBI), `dsb`, then bumps `completedGen` — "marking completion after a bare `dsb`." 27.2 additionally reads the GPU status register and panics if the TLBI is not actually complete (⇒ completion is **async**; `dsb` is insufficient), under the Dekker lock, IRQs masked. **[FETCHED]** "GMMU" = the GPU MMU (AGX/SGX via UAT) is *proven by strings* there too: `/arm-io/sgx`, `gpu-iouat`, `IOMMU_ID_UAT`, `perform_gmmu_tlbi_if_needed`, `retype_paddr_will_be_uat_page_table`. **[FETCHED]**
- **DeviceTree gating gap (their headline):** `verify-gmmu-tlbis-at-sync` count=0 on d94ap in 27.0.1, 27.2, and 27.3, while `issue-gmmu-tlbis-at-retype=1` in all three — the TLBI is issued but the verify block never runs; "27.2/27.3 behave like 27.0.1 here." **[FETCHED from findings.md; the evidence file itself SEARCH-EXCERPT with consistent numbers]**
- **On-device test (the only dynamic result in this survey):** race between GPU reads and kernel retype hits **93.75%** (30/32), but every hit returns `AccessRevoked` with **0/64 stale samples** — "the GPU's access is blocked at a level below the TLB." SAPT is "a separate hardware lookup on the physical address… checked on every access, independent of TLB state"; TLB warmup had zero effect. Their conclusion: the race is real (Apple's fix complexity proves it) but "SAPT prevents exploitation on current hardware" unless an SPTM retype path skips the SAPT update (listed as speculative, untested). **[FETCHED]**
- Counterpoint on stale vs deferred teardown, T8140, **[SEARCH-EXCERPT]** (`55_sptm_stale_discrimination.md`): magic reads persisting ~1 s post-release were best explained by **deferred teardown** (PTE still live, teardown completes ~1–2 s later), and "stale TLB entry after a completed invalidation" was **REFUTED for that trigger/session (not observed)**.
- lqvp/cider27_fixed `docs/SPTM-MIE-27.2.md` **[SEARCH-EXCERPT]**: on iPhone19,7 the GMMU TLBI completion window "is not closed by 27.2" (gate absent on that image too); frames the residual risk as a fix-gating gap, not a new memory-safety bug.

---

## 5. The structural same-range collision hypothesis (retype ⇒ GMMU invalidation of the same range)

Directly supported by two independent fetched sources:

1. **Ping-2o `52_sptm_hw_semantics.md` §2.5 [FETCHED]:** in the retype path (twin 5), the string `perform_gmmu_tlbi_if_needed` is inlined **in both builds**, together with `"Only CPU pages may need a GMMU TLBI on retype"` and the DT property `issue-gmmu-tlbis-at-retype` (=1 on `sgx` in every DT parsed). Source's grade: "SPTM already issues GMMU TLBIs at retype **pre-fix** (SHAPE→CONFIRMED by inference: the inlined function name and the DT knob are receipted, but the actual GMMU register write was not located in this session); what the fix adds is the *verification* that they completed."
2. **SlGJNF §8 [FETCHED]:** the collision model itself — "if the GMMU completes an invalidation for an overlapping range between the two [PTE write and SPTM's own TLBI issue], the GPU retains a translation the page table no longer describes."

Corroborating **[SEARCH-EXCERPT]**: Snapintosh — "`issue-gmmu-tlbis-at-retype` ties the GPU MMU to SPTM's frame retype path."

**So: yes, per public sources, retype operations trigger GMMU invalidations touching the same physical range (DT-enabled on every device tree parsed), and the 27.2 change verifies rather than initiates them.** What remains unsettled (per §4.4): whether a GMMU fill that read the pre-retype PTE can install after the invalidation completes (fill-vs-invalidate ordering), and whether SAPT independently kills any stale entry that does survive — the one public on-device test says SAPT does exactly that, on A18 Pro.

---

## 6. KRW-attacker relevance: what a CPU-side attacker can and cannot influence (per public sources)

**Can influence (statically established on at least one SoC each):**

- **Both sides of the race from one unprivileged process** on T8140: drive SPTM UAT mutations (detach/replace-backing selectors 0x25–0x27, teardown → `prepareFWUnmap` → `REMOVE_CTX_ID`) *and* GMMU invalidation pressure (its own unmaps; continuous command-buffer submission pinning work on the VA range; idle/wake cycling via DT-timer-influenced GPU power transitions). **[FETCHED: Ping-2o 51 §4–5; dunkeyyfong §5]**
- **GL1 reachability**: "GL1 can reach both retype and GPU workload submit." **[FETCHED: AzozzALFiras F1]**
- **Timing/range controls observed**: unmap batching (`IOUAT_UNMAP_LIST_MAX_SIZE`), per-page PTE loops, the IOGPU mapping thread, DT idle timers (`gpu-idle-off-delay-ms` etc.), RTBuddy power-state messages, per-asid generation counters (`reqGen`/`completedGen`), and the DT property set itself (`issue-gmmu-tlbis-at-retype`, `verify-gmmu-tlbis-at-sync`, `gmmu-tlbi-verification-reg/bit`).
- **Observability**: SPTM telemetry counters (`UAT_UNMAP_MARKED/PROCESSED/UNMARKED`) readable without KRW; with KRW, read-only polling of the UAT state object, the mode flag, and — in principle — the mapped verification register at `[uat+0x88]` bit `[uat+0x90]` (the completion oracle) and the SAPT state. **[FETCHED: dunkeyyfong §3.3/§4.10; Ping-2o 52 §4.2]**

**Cannot (per current public evidence):**

- **Cannot make the stale translation usable on the one device publicly tested** — SAPT re-checks per access and revokes it (93.75% trigger rate, 0 stale samples, A18 Pro). **[FETCHED: gmmu-tlbi-device-test.md]**
- **Cannot reach UAT mutation via `AGXDeviceUserClient` on T8150** — that surface is telemetry-only there (the reachability gap is unexplained on that build; the T8140 analysis implicates IOGPUFamily's user client instead, a different kext). **[FETCHED: SlGJNF §11 vs Ping-2o 51 §2]**
- **Cannot turn a panic into a primitive by racing alone** — "a panic is a positive timing result and a negative exploitation result"; SPTM's 36 `VIOLATION_UAT` post-condition checks fire on corrupting interleavings. **[FETCHED: dunkeyyfong §4.11]**
- **The KRW write side is not shown to reach any of this**: no public source demonstrates KRW write influence over GMMU submission, ranges, or SAPT state; KRW appears in public repos only as a read-only observer/baseline (Terminus).

---

## 7. Search queries used

1. `SlGJNF iOS27.0.1-SPTM-Research GitHub GMMU TLB invalidation`
2. `dunkeyyfong ios27-sptm-agx-uat-race GitHub AGX UAT race GMMU`
3. `reyyanbereka2010-dotcom sptm-dart-diff GitHub DART retyping TOCTOU`
4. `arXiv 2510.09272 SPTM TXM Exclaves UAT GPU stage-2 translation`
5. `SPTM UAT subsystem 7 GPU "gmmu" retype invalidation "same range" collision stale translation iOS 27`

Fetched directly (webfetch): SlGJNF repo README; dunkeyyfong repo README; sptm-dart-diff README + EVIDENCE.md (raw); AzozzALFiras findings.md + gmmu-tlbi-device-test.md (raw); Ping-2o 51_sptm_reachability.md + 52_sptm_hw_semantics.md (raw); Snapintosh docs/AGX.md (raw); arxiv.org/html/2510.09272 (full, 458 KB saved locally).

## 8. Coverage limits

- **Not fetched** (claims from these appear only as [SEARCH-EXCERPT]): AzozzALFiras `three-version-diff.md`, `evidence/gmmu-tlbi-devicetree-gating.md` (full text), `27.3/sptm/README.md`, `diffs/README.md`, `architecture.md`; Ping-2o `55_sptm_stale_discrimination.md`, `sptm_ppl_bypass_static_proof.md`, `sptm_uat_gmmu_race.md`, `uat_reachability_t8140.md`; lqvp/cider27_fixed `docs/SPTM-MIE-27.2.md`; iMaxTomas/ios27-jb-tracker `astrasaw-audit.md`; reyyanbereka2010-dotcom `sptm-dart-diffs` and `sptm-lab` repos; dunkeyyfong `analysis/` and `poc/` subdirectories.
- **No firmware was downloaded and no binary was re-analyzed**; every address, string, and offset here is as reported by the cited repos and was not independently verified against an image. Several repos self-document prior mis-decodes (SlGJNF's corrections log: gate offset, spin-bound, status-register role; dunkeyyfong's ❓ markers on the `H+0x78→+0x148` slot-array shift and the `state+0x638`/`H+0x648` aliasing question).
- **Unreconciled discrepancies recorded above**: Dekker timeout 15,680 vs 200,000 ticks; "fire-and-forget TLBI" (sptm-dart-diff) vs "SPTM's own TLBI is properly drained, the GMMU peer is the async one" (Ping-2o 52); `iommu_read_refcnt` as patched flaw (sptm-dart-diff) vs new-in-27.2 defense-in-depth (AzozzALFiras F2); "GMMU" naming applied to DART (T8110) vs AGX MMU (elsewhere).
- **Nothing Apple-official**: Apple's public docs describe SPTM policy at a high level only; no Apple source describes the GMMU TLBI submission path, the Dekker protocol, or SAPT-vs-TLB layering.
- **No source resolves the decisive hardware questions**: GMMU fill-vs-invalidate ordering, GMMU pipeline depth / per-attempt win rate, SPTM-handoff DeviceTree contents, and (outside the single A18 Pro test) SAPT's per-access behavior vs cached SAPT on other SoCs. All are explicitly listed as open by the sources themselves.

## 9. Source index

| Source | Type | Provenance |
|---|---|---|
| SlGJNF/iOS27.0.1-SPTM-Research (README, T8150) | RE diff study | FETCHED |
| dunkeyyfong/ios27-sptm-agx-uat-race (README, T8130) | static RE + PoC skeletons | FETCHED |
| reyyanbereka2010-dotcom/sptm-dart-diff (README, EVIDENCE.md, T8110) | RE diff study (self-labeled AI) | FETCHED |
| AzozzALFiras/iOS-Research (findings.md; gmmu-tlbi-device-test.md, d94ap) | RE diff + on-device test | FETCHED |
| Ping-2o/duper-cves SWARM 51, 52 (T8140) | static RE (self-labeled AI, graded claims) | FETCHED |
| Snapintosh docs/AGX.md (T8140/macOS 27 kernelcache) | driver/virtualization RE | FETCHED |
| arXiv 2510.09272 (Steffin & Classen) | peer-style paper (iOS 18-era) | FETCHED |
| Ping-2o 55; AzozzALFiras three-version-diff, DT-gating evidence, 27.3 README, diffs/README; lqvp/cider27_fixed; iMaxTomas astrasaw-audit; sptm-dart-diffs; sptm-lab | — | SEARCH-EXCERPT only |

---

Source note: `research/krw-callers.md`

# KRW-based attack-surface analysis — what in-kernel code drives the guarded SPTM UAT stage-2 mutation functions

**Target**: iOS 27.0.1 (`24A446`), iPhone18,4 / T8150 (A18 Pro), kernelcache + `sptm.t8150.release.im4p` (SPTM-820.40.18)
**Scope of this document**: read-only public research report. Characterizes the in-kernel (XNU/kext) callers of the SPTM UAT stage-2 mutation endpoints that iOS 27.2 beta 3 (SPTM-820.40.23) put behind the new Dekker gate + GMMU TLBI verification, plus what is known about their arguments and triggering events, and what public sources claim about KRW-attacker influenceability. No exploit development, no actionable bypass steps, no firmware downloads performed for this report (only public web/GitHub content was fetched).

---

## 0. Provenance and verification labels

Every claim below carries one of:

- **[F-V]** *fetched and verified*: content fetched directly from a public repo (GitHub web UI, GitHub API, or `raw.githubusercontent.com`) and read in full or in substantial part by the author of this report.
- **[F-X]** *fetched, excerpt only*: seen via search-index excerpt or truncated fetch of a page whose full content was not retrieved (treat as unverified detail).
- **[SI]** *search-index only*: seen only in `websearch` result snippets; the underlying document was not fetched. Treat as a lead, not a finding.
- **[X-REF]** *cross-repo claim*: a claim by one public source about another public source (e.g., a correction of another repo's analysis). Not independently re-derived here.

Build identity notes [F-V, SlGJNF README §1]: 27.0.1 and 27.2b1 ship a **byte-identical SPTM image** (`SPTM-820.40.18`); the entire SPTM delta of this period is 27.2b1 → 27.2b3 (`SPTM-820.40.23`). All SPTM/kext images are symbol-stripped; all function identifications are by structure, string anchors, and call-graph shape, per the source repos.

### Reproduction / evidence files

Working copies of all fetched artifacts are stored in `/tmp/opencode/krw-research/` (this session's temp dir; not part of the repo): `kernel_path_offsets.md`, `sptm_diff_summary.md`, `call80_summary.txt`, `agx_rtk_gxf_code_excerpt.txt`, `sptm_poc.h`, `krw_baseline.c`, `poc_README.md`, `issue2_comments.json`.

---

## 1. Sources consulted

### 1.1 SlGJNF/iOS27.0.1-SPTM-Research [F-V]

- Repo: https://github.com/SlGJNF/iOS27.0.1-SPTM-Research (95 stars, 4 commits, 1 issue). Mirrored under at least two other accounts (`IvanIVGrozny/iOS27.0.1-SPTM-Research`, seen in search results).
- Fetched: full README ("Anatomy of an SPTM TLB-Invalidation Race Fix", 2026-12-24), full file tree via GitHub API, and issue #2 with its one comment.
- File tree (via GitHub API, `truncated:false`): `README.md`, `dec.py`, `disasm_sptm.py`, `fdiff.py`, `fixups.py`, `ida_load.py`, `kc.py`, `rebase_blob.py`, `scan148.py`, `scan_flag.py`, `sptm.py`. **The `kc/24A446__iPhone18,4/` directory referenced in README Appendix A.6 does not exist in the public tree** — the kernelcache-side tools (`xref.py`, `disasm.py`) and the `24A446__iPhone18,1/analysis/` copies of `kc.py`/`fixups.py`/`rebase_blob.py`/`ida_load.py` are named in the README but not published. The published root-level `kc.py` (10,445 B) and `fixups.py` (3,143 B) are the MH_FILESET parser and arm64e chained-fixup decoder [F-V tree metadata].
- Issue #2 (R316N-BD, 2026-12-19, open): proposes an A14/T810x SPTM section; its comment (2026-12-19) reports that the Dekker-gate protocol survives 27.2.1 → 27.3 final unchanged on A14, that A14's SPTM has **zero** reads of the `S3_3_C14_C0_6` tick counter (41 reads in the T8150 b3 corpus) — i.e., per-SoC variation — and that a `sptm_uat_map_continue`-unguarded / `sptm_uat_unmap_continue`-guarded asymmetry exists on 27.3 A14 [F-V].

### 1.2 dunkeyyfong/ios27-sptm-agx-uat-race [F-V]

- Repo: https://github.com/dunkeyyfong/ios27-sptm-agx-uat-race (7 stars, 2 commits). **Note: this repo targets A17 Pro / iPhone16,2 (T8130, `sptm.t8122`), not T8150.** Its SPTM offsets are therefore for the t8122 image; its kernel-side call-chain reconstruction is same-family evidence, not T8150-verified.
- Fetched: full README, full file tree, and raw contents of `analysis/kernel_path_offsets.md`, `analysis/sptm_diff_summary.md`, `analysis/call80_summary.txt`, `analysis/agx_rtk_gxf_code_excerpt.txt`, `poc/sptm_poc.h`, `poc/krw_baseline.c`, `poc/README.md`.

### 1.3 rowanwang67/sptm-uat-tlbi-race-analysis [F-V]

- Repo: https://github.com/rowanwang67/sptm-uat-tlbi-race-analysis (found via websearch; not in the task's original list but it is the most detailed public XNU-side caller analysis).
- Fetched: root README, `static_model/UAT_STATIC_MODEL_COMPLETE_27_0.md` (2026-12-26, ~518 lines), `reachability/AGX_UserClient_UAT_Reachability.md`. Primary corpus is A15 (`d27ap`/T8110) 27.0 (`24A437`) plus explicit cross-checks against **the exact T8150/G18P 27.0.1 binary** in the reachability document. Chinese-language main text; each document carries an English executive summary. The repo carries self-contained Python verifiers with published pass counts (9/9, 20/20, 50/50, etc.).

### 1.4 Other public sources [SI/X-REF]

- `lqvp/cider27_fixed` `docs/SPTM-MIE-27.2.md` [SI]: SPTM/MIE deep-dive 27.2 vs 27.0.1; claims the kernel DART and IOGPU kexts are unchanged in 27.2 (IOGPU only gained a `systemPagingOff()` timeout diagnostic) and that the user-reachable map/unmap path is the same on both builds; "the fix lives in SPTM". Also proposes a GMMU-TLBI-completion-race verification plan (hardware-only). Not fetched in full — search-index excerpts only.
- `Zichao-xu/ADAM` `docs/SPTM_SESSION15_GMMU_INVALIDATION_MAP_2026-12-29.zh-CN.md` [SI]: enumerates all 7 GMMU-invalidation points in T8150 SPTM `__TEXT` and attributes them to specific UAT endpoints; claims the context-pool path (`REMOVE_CTX_ID` → `SET_CTX_ID`) performs no GMMU invalidation. Search-index excerpt only.
- Telegram `r_jailbreak` channel excerpt [SI]: mentions an SPTM UAT race write-up targeting `sapt_update_permissions_uat_unmap_sync` / `map_sync` via GENTER, and an opa334-era statement that a found SPTM vulnerability "isn't usable yet as it needs kernel Read write access" — consistent with the KRW-precondition framing of the parent task. Search-index only.
- Prior/foundational references cited by all repos: 8kSec "SPTM and TXM Explained", Steffin & Classen iOS 18 SPTM/TXM architecture study, Terminus (ANE-based KRW on iOS 27/A17 Pro, "Revealer Project"), `usbliter8-sptm-patchfinder` (Leeksov), opa334's 2026-10-17 post on the 27.2b3 SPTM bypass fix [X-REF within F-V documents].

### 1.5 Coverage limits

- **No primary Apple source** (XNU opensource, security advisories) was consulted for the UAT/IOUAT layer; XNU's Darwin source does not yet include the `IOUnifiedAddressTranslator`/`uat` code, so all XNU-side knowledge here is reverse-engineered from kernelcaches by third parties.
- The T8150-specific kernel-side addresses (IOUAT methods, AGXG18P vtable slots) are published only by the rowanwang67 repo's cross-checks and the SlGJNF §11 analysis; nobody has published a full T8150 kernel-side call-chain reconstruction comparable to what rowanwang67 did for A15/G14P. Where A15/G14P addresses are given below, they are **A15 addresses, not T8150**.
- The `SlGJNF` repo's `kc/` tooling and `24A446__iPhone18,1/analysis/` directories are referenced in its README but **not present** in the public tree, so its kernelcache xref claims cannot be re-verified from published artifacts alone.
- All repos disclaim a working PoC/bypass; several explicitly document negative results (panics, no silent corruption).
- Chinese-language documents were read via their English executive summaries plus machine-reading of the fetched text; nuance may be lost. None of the fetched claims were independently re-derived against binaries (no firmware was downloaded for this report, per task constraints).

---

## 2. The guarded functions and where they sit

Per SlGJNF [F-V], the five b3 functions referencing `uat_sync_outer_tlb_sapt_flush` on T8150 (SPTM VAs, b3 = 27.2b3):

| Function | b1 VA | b3 VA | b1→b3 size | Guard |
|---|---|---|---|---|
| `sptm_uat_remove_ctx_id` | `0x…0b7acc` | `0x…0c7acc` | 0x420 → 0x5c4 | Dekker lock + gate + GMMU verify |
| `sapt_update_permissions_uat_unmap_sync` | `0x…0b847c` | `0x…0c8620` | 0x34c → 0x4f4 | Dekker lock + gate + GMMU verify |
| `sptm_uat_prepare_fw_unmap_continue` | `0x…0b95b0` | `0x…0c98fc` | 0x34c → 0x4f0 | Dekker lock + gate + GMMU verify |
| `uat_state_get_root_table_paddr` | `0x…0b8100` | `0x…0c82a4` | 0x37c → 0x37c (unchanged) | gate only (read-only accessor) |
| (fifth reference, `0x…0cad88` / `0x…10a354` clusters) | — | — | — | — |

The peer the gate serializes against is the **GPU's GMMU TLBI engine / AGX RTK firmware** (string cluster: `/arm-io/sgx`, `agx-address-space-mgmt-mode`, `gmmu-tlbi-verification-reg`, `gfx-handoff-base`, `/arm-io/sapt`) [F-V, SlGJNF §6]. The gate byte is one byte at per-CPU SPTM state `+0x91`, five test sites, one clear site; bounded spin 200,000 ticks (~8.33 ms) [F-V, §5].

**Naming discrepancy across repos** [X-REF]: rowanwang67's 2026-12-26 static-model audit corrected an earlier endpoint-table misread and states that on A15 the four b3-gated **UAT endpoints** are `ep3 UNMAP_TABLE`, `ep7 PREPARE_FW_UNMAP_CONTINUE`, `ep9 UNMAP_CONTINUE`, `ep11 REMOVE_CTX_ID` (plus non-UAT `SPTM_FUNCTIONID_RETYPE`); `ep2 MAP_TABLE`, `ep6`, `ep8`, `ep10 SET_CTX_ID` were **not** gated. SlGJNF's T8150 list contains `sptm_uat_prepare_fw_unmap_continue` and `sptm_uat_remove_ctx_id` under those names but pairs `sapt_update_permissions_uat_unmap_sync` (a SAPT-string-anchored function) where rowanwang67 (A15) names `sptm_uat_unmap_continue`; these may be the same function reached by different string anchors or genuinely different neighbors on the two SoC images. The dunkeyyfong repo (t8122) lists `sub_fffffff0083b6a4c`-era kernel addresses and six SPTM functions gaining locks (including two "lock only"/"gate only" entries), consistent with a slightly different function set per SoC [F-V]. Per-SoC caution: A14 has zero `S3_3_C14_C0_6` reads [F-V, issue #2 comment], and A17/T8130 vs A18/T8150 SPTM builds differ (`t8122` vs `t8150` naming quirk) [F-V, dunkeyyfong §2].

---

## 3. The kernel-side callers: who drives UAT stage-2 mutations

### 3.1 The canonical userland → SPTM chain (per public sources)

The best-public full chain is rowanwang67's A15/G14P reconstruction [F-V], cross-annotated with dunkeyyfong's t8122 offsets [F-V] where applicable:

```
Metal / IOKit client (sandboxed app, no private entitlements needed)
  └─ IOServiceOpen("IOGPU", task, clientType=1) → AGXDeviceUserClient (inherits IOGPUDeviceUserClient)
      └─ externalMethod selector tables A/B (0..55):
           sel 6  s_new_command_queue
           sel 7  s_delete_command_queue
           sel 8  s_new_resource
           sel 9  (resource delete by ID)
           sel 25 s_submit_command_buffers
      └─ IOGPUResource / IOGPUSysMemory / IOGPUMemoryMap → AGXSecureMemoryMap (map vt+216, unmap vt+232)
          └─ AGXGart/AGXSecureGart map/unmap wrappers (GART vtable slots +408/+416)
              → AGXSecureGart::mapInThisGart / unmapFromThisGart
                  → XNU IOUAT C bridges (com.apple.kernel):
                      doMap / doUnmap (queueUnmap) / commitUnmaps / prepareFWUnmap
                      setClientContextID / removeClientContextID / taskDied
                  → pmap_iommu_map_internal / pmap_iommu_unmap_internal / pmap_iommu_ioctl
                      (ops table magic 0xBEE5000000010004; ioctl numbers 0xBEE1.. 48864/48865 style)
                  → SPTM UAT GENTER endpoints (ep0..ep13)
```

### 3.2 XNU-side (IOUAT, in `com.apple.kernel`) — the direct SPTM callers

From dunkeyyfong `analysis/kernel_path_offsets.md` (t8122/iPhone16,2 addresses) [F-V]:

| XNU function | VA (t8122 27.0.1) | SPTM endpoint driven |
|---|---|---|
| `IOUAT::removeClientContextID` | `sub_fffffff00afab72c` | ioctl `UAT_PPL_IOCTL_REMOVE_CONTEXT_ID` (`w1=0xBEE1`) → ep11 `REMOVE_CTX_ID` |
| `IOUAT::setClientContextID` | `sub_fffffff00afab5ec` | ioctl `UAT_PPL_IOCTL_SET_CONTEXT_ID` → ep10 `SET_CTX_ID` |
| `IOUAT::taskDied` | `sub_fffffff00afaa538` | drives `commitUnmaps` → ep8/ep9 chain |
| `IOUAT::commitUnmaps` | `sub_fffffff00afaa700` | drains 32-slot deferred-unmap queue → `pmap_iommu_unmap_internal` → ep8/ep9 |
| `IOUAT::prepareFWUnmap` | (A15: `0xfffffff00a9ae574`) [F-V rowanwang67] | ioctl 48870/0xBEE6 → ep6+ep7 `PREPARE_FW_UNMAP_*` |
| `IOUAT::doMap` | (A15: `0xfffffff00a9adc84`) [F-V rowanwang67] | `pmap_iommu_map_internal` → ep4/ep5 `MAP_*` |
| `IOUAT::doUnmap` | (A15: `0xfffffff00a9ae1c0`) [F-V rowanwang67] | only queues (40-byte entries, 32-slot ring at IOUAT+64); not an immediate PTE clear |

The A15 equivalents from rowanwang67 [F-V]: `IOUAT::init` `0xfffffff00a9ab79c`, `setClientContextID` `0xfffffff00a9ada3c`, `removeClientContextID` `0xfffffff00a9adb7c`, `commitUnmaps` `0xfffffff00a9acb50`, `prepareFWUnmap` `0xfffffff00a9ae574`, `uat_get_root_table_paddr` stub in XNU at `0xfffffff00aa04f74 + ep*0x40` pattern (`x16 = 0x700000000 | ep`).

**Key structural facts** [F-V, rowanwang67 static model §3]:
- 12 of the 14 UAT endpoints CAS-acquire a per-state-object latch `state+26` (`expected_state → 1`); a failed CAS is an immediate SPTM panic (`UAT_STATE_LOCKED`). So two endpoints cannot silently run concurrently on the *same* `state_object`.
- `pmap_iommu_ioctl` takes a global lock (`qword_AD84E98`) only for ioctls 48864 (`SET_CTX_ID`) and 48865 (`REMOVE_CTX_ID`); `prepareFWUnmap` (48870) and `pmap_iommu_map/unmap` do **not** take that global lock — cross-`IOUAT`-instance concurrency against the shared `H` global fields is structurally possible there.
- `IOUAT::setClientContextID` and `prepareFWUnmap` both call `commitUnmaps()` **before** acquiring the per-instance IOUAT lock (`this+40`) — so the unmap-drain can precede the context-ID ioctl on the same object.

### 3.3 Kext-side (AGXG18P / AGXG16P / AGXG14P) — what triggers the XNU calls

From dunkeyyfong (t8122/G16P) [F-V], rowanwang67 (A15/G14P) [F-V], and the T8150-relevant reachability doc [F-V]:

- **`AGXGartG16::setContextID`** (vtable slot `+0x80`, t8122 VA `sub_fffffff0083b6a4c`): reads a global mode flag byte at `0xfffffff00b3f5de8`; bit0=1 → routes to XNU `IOUAT::removeClientContextID`/`setClientContextID` (SPTM path); bit0=0 → AGX-internal path (`0xfffffff0083c9c40`/`0xfffffff0083c9e20`). Current context ID kept at `this+0x1E8`; IOUAT/PPL struct pointer at `this+0x2C8`.
- On A15/G14P the analogous mode selector is `byte_FFFFFFF00ADE5928 = (AGXAccelerator+67920)&1` with a single machine-code store writing 1 → AGX **defaults to the XNU IOUAT path** on these builds [F-V, rowanwang67].
- **`AGXSecureGart::unmapFromThisGart`** (A15 VA `0xfffffff0081efeac` [F-V rowanwang67]): calls `IOUAT::prepareFWUnmap` **only** for GPU VAs in the carveout window `[0xFFFFFFA0C0000000, 0xFFFFFFA17FFFFFFF]` and only when map flag `byte+88 bit3 == 0`; then inserts a 24-byte entry into the `AGXArmFirmwareASC` 256×24B firmware ring (slot `+552`) and spins in `blockForRingEmpty` (slot `+568`) until the firmware consumes it. Window-external unmaps go `doUnmap → queueUnmap` instead. On timeout: XNU panic `"AGXk: ... AGXSecureGart::unmap Timed out waiting for FW to process secure unmap after %llu"` (`agxk_fwc_arm.cpp:5703`).
- **Context-ID allocator** (A15: `sub_FFFFFFF0081909FC` at `accel+73192`) drives `SET_CTX_ID`/`REMOVE_CTX_ID` via 6 direct callers: `AGX3DCommandDescriptor`, `AGXRemoteNodeCommandDescriptor`, `AGXIOSurfaceSharedEventCommandDescriptor`, `AGXPerfCtrSamplerGen11`, plus two unnamed — via `registerContextID` (GART slot 296 / `AGXSecureGart 0x1f1440`) [F-V, rowanwang67 §9.1].
- **RTBuddy power management**: `AGXFirmwareKextRTBuddy::powerStateChange` (`0xfffffff0083132bc` t8122) / `powerStateChangeGated` (`0xfffffff0083136cc`) send asynchronous RTBuddy messages that drive the **firmware-side** `__rtk_mmu_uat_idle`/`wake`/`flush_request` — the other half of the cross-domain race. DT tunables: `gpu-idle-off-delay-ms`, `gpu-fender-idle-off-delay-ms`, `gpu-fw-early-wake-timeout-ms` [F-V, dunkeyyfong].
- **IOGPUMemory::createGPUMappingInTaskAtAddressLengthAlignment** (`0xfffffff0099068e4`, A15): the one PAC-salted external call site reaching the secure `createMemoryMap` path across AGX kext / IOGPUFamily / kernel [F-V, rowanwang67 PTE-handoff doc via search excerpt; marked F-X here because the full doc was only partially fetched — see §6.2 of `UAT_UNMAP_PTE_HANDOFF_AND_OPTIONS.md` excerpt].

### 3.4 Arguments of the guarded SPTM endpoints

From rowanwang67's A15 static model [F-V], endpoint-by-endpoint (SPTM VAs are A15 27.0; semantics claimed identical for the G16/G18 family unless noted):

- **ep11 `REMOVE_CTX_ID`** (`0x…0abc74`, +420B in b3): latch CAS (expected=2) → verify `ctx < 0x40` → check `H->flush[ctx].flush_state == 0` (else panic `uat.c:3623`) → CAS `ttbat_lock` (fail = panic, no spin) → clear TTBAT slot valid bits → ASID TLBI (`sub_AC080` dispatcher or inline `TLBI ASIDE1OS` per `uat-enforce-gpu-carveout`) → `dsb` → check `H+24` (firmware-active context) != ctx (else panic `uat.c:3705`) → write `context_id = 0xFFFF` → release. **b3 inserts the gate block between the `dsb` and the `H+24` check** [F-V].
- **ep10 `SET_CTX_ID`** (unguarded): verify `ctx_id < 0x40`, current `context_id == 0xFFFF`, write `state->context_id`, TTBAT entries `(paddr & 0x3FFFFFFC000) | ((ctx&0x7FFF)<<48) | 1`.
- **ep7 `PREPARE_FW_UNMAP_CONTINUE`** (+420B in b3): iterates PTEs from `state+40` (cursor) to `state+48` (count), VA = `state+32` start + cursor*0x4000; for valid PTEs with AttrIndx==0 writes `pte |= 8` and sets `state[56]=1`; batches of `G+440` (`uat-mapping-limit`, DT default **256** pages); on completion with `state[56]&1`: CPU TLBI → then, **without any lock**, reads `ctx_id`, asserts `H->flush[ctx].flush_state == 0` (panic `uat.c:2729`), writes `flush->start/size`, and sets `flush_state = 1` (return 2 to XNU → `prepareFWUnmap` returns true) or `= 2` with a `0xDEAD…` marker when `powered_off` or context mismatch (return 0) [F-V].
- **ep9 `UNMAP_CONTINUE`** (+424B in b3): 4-phase state machine (invalidate PTE low bits → per-segment CPU TLBI + `dsb` (**b3 gate goes right after this `dsb`**) → firmware-flush slot check (`powered_off==0 && flush_state==1` → panic `uat.c:3460`; else SPTM clears the slot) → `iommu_unregister_mapping` + frame refcount release) [F-V].
- **ep3 `UNMAP_TABLE`** (+420B in b3): clears `*ttep = 0`, `dsb`, TLBI, `dsb`, drops page-table refcounts; b3 inserts the gate after the TLBI [F-V].
- **`sapt_update_permissions_uat_unmap_sync`** (SlGJNF's T8150 name [F-V]): a SAPT-permission mutation with the same post-TLBI gate; SlGJNF census shows `S3_3_C4_C2_1` reads concentrated in the translation-mutation cluster including this function, `sptm_broadcast_tlbi`, `frame_release`, `release_shared_root_pt` [F-V].
- **`uat_state_get_root_table_paddr`** (ep9 in dunkeyyfong's t8122 numbering; read-only accessor): grew by exactly 0 bytes b1→b3 — the guard is placed where translations change, not where they are inspected [F-V, SlGJNF §4].

Batch sizes: `uat-mapping-limit` default 256 pages/batch; page size constant `0x4000` (16 KB); context IDs limited to `0..0x3F` (ep7/ep9 tolerate `0x40`=64 for the shared/firmware slot; ep11 rejects `>= 0x40`) [F-V, rowanwang67].

---

## 4. The firmware-side peer (shared-state aliasing)

From dunkeyyfong's fetched `agx_rtk_gxf_code_excerpt.txt` (t8122, `armfw_g16p.im4p` blob1 `__TEXT.__gxf_code`) [F-V] and rowanwang67's H-offset map [F-V]:

- RTK functions `__rtk_mmu_uat_flush_request` (`0xfffffc000005c65c`), `__rtk_mmu_uat_idle` (`0x…5c7a4`), `__rtk_mmu_uat_wake` (`0x…5c86c`) all funnel through a wrapper at `0x…5c7f4` that takes a **Dekker lock at `state_object+0x10` with peer ID 1** (`_dekkerlock_lock` at `0x…5c8b0`: flag bytes +0/+1, `turn` u32 at +4). Full disassembly of the lock/unlock pair is in the fetched excerpt.
- Firmware writes: `state+0x638` (idle writes 1 / wake writes 0 — the `powered_off` byte), clears `state+0x14` and `state+0x11` on unlock — matching SPTM-side `H+20` (turn) and `H+17` (peer flag) when the two state objects alias [F-V, both repos].
- rowanwang67 resolves the aliasing question: `H` is the DT `gfx-handoff-base` physical shared region; `H+16/+17` are the two Dekker flag bytes, `H+20` the turn word, `H+24` the firmware-active context id, `H+32+24*ctx` the 65 flush slots, `H+1592 (0x638)` `powered_off` [F-V]. In 27.0 the **firmware participates in the Dekker protocol but SPTM does not** (SPTM's `H+16` stays 0; only firmware `H+17` toggles, ~1,200/s under load per their µs-scale sampling on A15); b3 adds SPTM as a Dekker peer and bumps the handoff magic `0x4B1D…0002 → …0003` [F-V].
- **Runtime enablement**: `uat_is_enabled()` requires `/arm-io/sgx` present and `/chosen` `gpu-iouat` (4-byte); **missing property ⇒ enabled**; iBoot writes `gpu-iouat=0` only if a fuse-gated feature check (id 0xa) returns 0. On M3 the feature function is literally `mov w0,#1; ret` (always enabled); on A15 it reads a fuse word — DT evidence (A15-specific UAT verification keys) strongly suggests retail A15 UAT is active. SPTM-side subsystem table (`"uat"` at index 3, ops `+8` → `uat_is_enabled`) gates initialization [F-V, rowanwang67 README §一.4].

---

## 5. Userland reachability — contested and settled claims

- **SlGJNF §11 negative result** [F-V]: analyzed `AGXDeviceUserClient` in `com.apple.AGXG18P` (T8150 27.0.1) as the only user-client class in the GPU kext; its `externalMethod` at `0xfffffe00085553b0` bounds-checks selector ≤ 17, 12 live handlers of 18, all thin stubs into a sampling/telemetry body (`pre_sample_idx`, 32-byte buffers) — concluded "the AGX user client does not reach UAT mutation" and that reachability remains unexplained by this surface.
- **rowanwang67 correction** [F-V, 20/20-pass verifier]: the function SlGJNF analyzed is **not `AGXDeviceUserClient::externalMethod`** but a power/statistics method (vtable slot `+0x358`) of **`AGXArmFirmwareASC`** (proven by `getMetaClass()` slot → `AGXArmFirmwareASC` metaclass global), and SlGJNF's VAs all carry a fixed `+0x203DC` mis-mapping (jump-table fingerprint matches offset-for-offset at the corrected base `0xfffffe0008534fd0`). The **real** `AGXDeviceUserClient::externalMethod` (G18: `0xfffffe0008509fb4`) only special-cases selector `0x107` and tail-calls `IOGPUDeviceUserClient`'s dispatcher, which owns selectors 0–55 across two 24-byte-stride tables — including `s_new_command_queue` (6), `s_delete_command_queue` (7), `s_new_resource` (8), `s_submit_command_buffers` (25). No private entitlement is needed for the default table A; table B (clients with `com.apple.private.gpu-restricted` / `com.apple.developer.gpu-restricted`) still leaves 6/7/8/25 live [F-V, rowanwang67 §8].
- Net status: **SlGJNF's exclusion of `AGXDeviceUserClient` is disputed by a fetched, scripted verification on the same T8150 binary**; the inherited `IOGPUDeviceUserClient` dispatch table is the credible userland entry surface to the mapping/context lifecycle. Both repos agree this is static reachability only — no source demonstrates a won race or a silent primitive. SlGJNF's negative result remains accurate for the function it actually analyzed (the `AGXArmFirmwareASC` telemetry method): nothing in that 0–17 surface issues UAT mutations.
- On-device activity proof (A15, retail 27.0): a sandboxed, self-signed app with no private entitlements drove `clientType=1` connections; kernel-side `IOUAT` debug logging measured in one 26.6 s stress phase: `prepareFWUnmap` 56,183; `doMap` 114,086; `doUnmap` 226,701; `commitUnmaps` 392,419 calls — with **zero SPTM assertions, zero panics, zero failed UAT PPL ioctls** [F-V, rowanwang67 runtime validation]. This is a negative boundary for naive concurrent hammering, not a bypass.

---

## 6. KRW influenceability — what public sources claim

The parent task's premise (KRW already held) maps to how the repos themselves use KRW:

1. **Observation/oracle role (all repos)**: KRW is used **read-only** to sample the shared `H` page — `H+24` (firmware active ctx), `H+1592` (`powered_off`), `H+32+24*ctx` (`flush_state` distribution), the AGX mode-flag byte, `ttbat_lock` — as a race detector. dunkeyyfong's `poc/krw_baseline.c` (fetched [F-V]) is exactly this: weak-stubbed `krw_read_u8/u32/u64` dumps of `H`, slot array, ctx pointer, verify flag. rowanwang67 additionally ORs bits into XNU's `IOUAT` debug-log mask byte (`0xfffffff00ad97610`-family, build-specific) to count kernel-side calls — a **write**, but only to a diagnostic byte [F-V].
2. **"Needs KRW" claim**: the Telegram-indexed opa334-era statement [SI] that the found SPTM vulnerability "isn't usable yet as it needs kernel read/write access" is consistent with the structural picture: the race window is between two firmware domains, and a userland-only attacker cannot sample/restore state fast enough to convert a losing interleaving into a clean one. dunkeyyfong stages it explicitly: "Getting further requires either much tighter timing or a KRW-assisted restore of the state SPTM expects to find, so the interleaving survives validation" [F-V, §5 "Pitfall"]. This is the repos' framing, not an independently verified fact.
3. **SPTM telemetry sysctls**: `kern.sptm.event_counters.UAT_UNMAP_{MARKED,PROCESSED,UNMARKED}` are named by AGXG16P and usable as a no-KRW race detector [F-V, dunkeyyfong]; rowanwang67 reports that on retail 27.0 A15 these sysctls are **not registered** (all six absent) [F-V, runtime validation follow-up].
4. **Panic ≠ bypass**: every fetched source stresses that a race that trips a `VIOLATION_UAT` assertion (36 strings, unchanged b1→b3 [F-V]) is SPTM working; the research goal is a slot/PTE state change that passes the post-condition check. No public source claims that achieved state.

---

## 7. Key findings (summary)

1. **The guarded SPTM functions are driven from the kernel by XNU's `IOUAT` (IOUnifiedAddressTranslator) layer** — `doMap`/`doUnmap`/`queueUnmap`/`commitUnmaps`/`prepareFWUnmap`/`setClientContextID`/`removeClientContextID`/`taskDied` — reached via `pmap_iommu_{map,unmap,ioctl}`, with ioctl numbers `0xBEE1` (REMOVE_CONTEXT_ID) and the 48864/48865/48870 family [F-V, multiple repos, per-SoC addresses differ].
2. **The kext-side drivers are the AGX GART/context classes**: `AGXGartG16/14::setContextID` (vtable +0x80), unmap (+0x88), `AGXSecureGart::mapInThisGart`/`unmapFromThisGart`, the context-ID allocator with its 6 descriptor-class callers, and the RTBuddy power-state path for the firmware peer [F-V].
3. **Triggering events** (public-claim inventory): command-queue create/destroy (`s_new/s_delete_command_queue`), resource create/destroy (`s_new_resource`, sel 9), command-buffer submit (sel 25), mapping/unmapping of resources (esp. VAs in the GPU carveout window `0xFFFFFFA0C0000000–0xFFFFFFA17FFFFFFF`), task death (`taskDied`), and GPU idle/wake power transitions (firmware side, via DT-tunable timers) [F-V].
4. **Locking topology in 27.0.1**: SPTM holds `ttbat_lock` + per-state latch `state+26`; XNU holds `IOUAT+40` per instance and a global lock only for SET/REMOVE context ioctls; the AGX firmware holds its own Dekker lock at `H+16` — **no common lock between SPTM and the firmware in 27.0.1**; b3 makes SPTM a Dekker peer and adds post-TLBI GMMU verification gated by the `verify-gmmu-tlbis-at-sync` DT property [F-V].
5. **Userland reachability**: SlGJNF's "AGX user client excluded" is disputed by a fetched 20/20-verified correction on the same T8150 binary (wrong function analyzed — an `AGXArmFirmwareASC` telemetry method, with a `+0x203DC` VA shift); the real `AGXDeviceUserClient` inherits `IOGPUDeviceUserClient`'s 56-selector table with the queue/resource/submit selectors live in both table A (unentitled) and table B (restricted) [F-V].
6. **Per-SoC variance is material**: `t8150` vs `t8122` vs `t8110` images differ in offsets, function sets, and even which system register the gate's bounded-wait math uses (A14 has zero `S3_3_C14_C0_6` reads). Any T8150 attack-surface analysis must use T8150 addresses; A15/A17 numbers are directional only [F-V, issue #2 + both repos].
7. **No public source claims a working SPTM bypass or a race win**; the strongest public results are (a) a 27.0-negative boundary (56k+ `prepareFWUnmap` calls, zero panics), (b) µs-scale observation that only the firmware half of the Dekker protocol is exercised on 27.0, and (c) a claimed port of Terminus-KRW-based borrowed-`uid=0` on A15 which the porters explicitly label **not** an SPTM bypass [F-V, rowanwang67 README].

## 8. Open questions (per public sources)

- Whether `sapt_update_permissions_uat_unmap_sync` (SlGJNF's T8150 anchor) and `sptm_uat_unmap_continue` (rowanwang67's A15 ep9) are the same function across SoC images — string anchors differ and no public source reconciles them on T8150.
- The b3 gate's behavior on timeout (proceed vs abort) — dunkeyyfong marks it unresolved for t8122 [F-V §7].
- Whether `H+24` (firmware-active context id) actually changes at runtime: the only firmware-side setter has no static callers; needs read-only device observation [F-V, rowanwang67 §7.3/I3].
- T8150-specific kernel-side address tables (IOUAT/AGXG18P) are only partially published; the full A15-quality call-chain reconstruction for G18P is not public.
- Whether the 27.4 betas move the guarded surface again (820.60.12 → 820.80.2 per blacktop shard watch [F-V, issue #2 comment; SI for the shard]).

---

## Search queries used (for the record)

Websearch: `IOUAT UAT_PPL_IOCTL_REMOVE_CONTEXT_ID XNU kernel SPTM`; `sapt_update_permissions_uat_unmap_sync SPTM kernel caller analysis`. Webfetch: SlGJNF repo page + GitHub API tree/issues; dunkeyyfong repo page + GitHub API tree + 8 raw files; rowanwang67 raw README, `static_model/UAT_STATIC_MODEL_COMPLETE_27_0.md`, `reachability/AGX_UserClient_UAT_Reachability.md`. The rowanwang67 `runtime_validation/` and remaining `static_model/` documents were seen via search excerpts only (F-X/SI) except where explicitly fetched.

*Report date: 2026-12-30. Author: research subagent. All fetched artifacts cached under `/tmp/opencode/krw-research/`.*
