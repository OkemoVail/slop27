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
