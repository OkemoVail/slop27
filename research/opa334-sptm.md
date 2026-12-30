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
