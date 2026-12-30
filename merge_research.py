"""Consolidate cited public research without overwriting the firmware analysis."""
from pathlib import Path

ROOT = Path(__file__).resolve().parent
REPORT = ROOT / "ios-firmware-comparison-report.md"
MARKER = "\n<!-- PUBLIC-SPTM-RESEARCH -->\n"
NOTES = (
    "opa334-sptm.md",
    "public-sptm-disclosures.md",
    "apple-sptm-advisories.md",
    "sptm-b1-b3-diff.md",
    "corrected-comparison-sources.md",
    "krw-exploitation-analysis.md",
    "vulnerability-surface-hypotheses.md",
    "krw-primitives-27.0.1.md",
    "krw-gmmu-paths.md",
    "krw-callers.md",
)


def main():
    sections = [(name, (ROOT / "research" / name).read_text()) for name in NOTES]
    if not REPORT.exists():
        REPORT.write_text("""# iPhone Air: public SPTM evidence for iOS 27.0.1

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
""")
    base = REPORT.read_text().split(MARKER, 1)[0]
    # The public CNA records supplement the narrower initial advisory-only finding.
    base = base.replace(
        "The advisory does not establish the vulnerable function, affected earlier build, or exploitability on this target.",
        "The advisory alone does not establish the vulnerable function or exploitability on this target. Apple's current CNA records mark iOS versions below 27.3 affected, including 27.2.1; see the cited public-research appendix. This vendor range is not independent device-level reproduction.",
    )
    intro = """# Consolidated public SPTM research

## Evidence summary and relevance to this comparison

- opa334's recovered first-party October 17, 2026 statement names **27.2 Beta 3** and explicitly describes the patch claim as a **rumor**. His October 18 clarification separates it from Calif's demo; his November 3 follow-up says no sample was available. The exact recovered source is Mastodon, not an opa334 X status.
- A comparison of **27.2.1 → 27.3** is not the pre/post boundary named in that statement. Both requested releases come after the reported beta patch. Chronology alone does not prove the patch's presence or persistence, but it prevents treating this pair as a verified before/after test of that rumor.
- Apple's CNA ranges identify 27.2.1 as affected by **CVE-2026-145402 and CVE-2026-145396**, fixed in 27.3, requiring prior kernel code execution. Apple labels the advisory component **Secure Exclaves** and does not explicitly attribute either to SPTM/TXM. No mapping between these CVEs and opa334's October claim has been established.
- **Rocket/Titan** is a public historical protection-bypass disclosure, with researcher sample analysis and implementation artifacts. Apple's stable fix is **17.4**; Titan's claimed device/beta matrix remains author-reported, and this does not establish applicability to iPhone Air or iOS 27.
- Public iOS 27.2 synchronization patch-diff projects provide static research leads, not demonstrated bypasses. SmartIO/silentIO success wording is not substantiated by its stated evidence and unresolved prerequisites.
- **The requested diff is included below** as a source-reported, researcher-authored diff of the SPTM image across 27.0.1 / 27.2 beta 1 → beta 3 (`research/sptm-b1-b3-diff.md`), with verified beta acquisition metadata (`research/corrected-comparison-sources.md`). It was **not independently run** under the report-only scope: no firmware was downloaded, decoded, or compared locally. Its reachability analysis is a negative result, and it presents no working bypass.
- **27.0.1 relevance:** 27.0.1 ships a byte-identical SPTM image to 27.2 beta 1 per the same researcher analysis, so the beta 1 → beta 3 delta is the SPTM change between 27.0.1 and the reported patch boundary. That supports "candidate fix relevant to 27.0.1," not "exploitable bypass on 27.0.1."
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
"""
    appendix = intro
    for name, text in sections:
        appendix += f"\n---\n\nSource note: `research/{name}`\n\n" + text
    REPORT.write_text(base + MARKER + appendix)
    print(f"Merged {len(sections)} research notes into {REPORT}")


if __name__ == "__main__":
    main()
