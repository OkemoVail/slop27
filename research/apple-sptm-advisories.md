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
