---
layout: col-sidebar
title: OWASP Secure Pipeline Verification Standard (SPVS)
tags: spvs, pipeline-security, devsecops, ci-cd, supply-chain-security, verification-standard
level: 2
type: documentation
pitch: SPVS is a verification standard for software delivery pipelines. It defines 291 testable controls across three maturity levels and five pipeline stages - Plan, Develop, Integrate, Release, and Operate - so teams can measure how secure their pipeline actually is, close the gaps that matter, and prove it to an auditor.
headerimage: /assets/images/SPVS_Banner-2.0.png
---

![OWASP SPVS](https://raw.githubusercontent.com/OWASP/www-project-spvs/main/assets/images/SPVS_Banner-2.0.png)


Your application code gets scanned, reviewed, and tested. The pipeline that builds and ships it usually does not. The **Secure Pipeline Verification Standard (SPVS)** fixes that. It is a checklist of **291 testable controls** covering everything between a developer's keyboard and production, organized into five stages and three maturity levels so you can start where you are and work upward.


Think of it as the [ASVS](https://owasp.org/www-project-application-security-verification-standard/) for pipelines.


* [Get the SPVS 2.0 controls (CSV)](https://github.com/OWASP/www-project-spvs/blob/main/2.0/OWASP_SPVS_2.0_-en_Requirements.csv)
* [How to use SPVS](https://github.com/OWASP/www-project-spvs/blob/main/2.0/OWASP_SPVS_How_To_Use_SPVS.md)
* [Join #owasp-spvs on Slack](https://owasp.slack.com/archives/C0AQW879656)

---

<br>

## Why Pipelines Are the Target

Attackers worked out that compromising the pipeline that builds a thousand applications beats attacking a thousand applications. Sonatype tracked over 512,000 new malicious packages in 2024 alone, a 156% increase year over year. GitGuardian found 23.7 million new hardcoded secrets in public GitHub repositories in the same period.


The incidents follow the same shape, and each one hit a different part of the pipeline:

| Incident | What was compromised |
|---|---|
| SolarWinds (2020) | Build environment; backdoored updates reached 18,000 customers, undetected for nine months |
| Codecov (2021) | A misconfigured Docker image let attackers alter an uploader script and exfiltrate CI secrets |
| CircleCI (2023) | A stolen session cookie from an engineer's laptop; every customer had to rotate every secret |
| XZ Utils (2024) | Maintainer trust, built patiently over two years before the backdoor landed |
| tj-actions (2025) | A GitHub Action used by 23,000+ repositories, dumping secrets into public workflow logs |


Most teams scan dependencies but never threat model the pipeline itself. They sign artifacts but leave release governance undefined. They monitor production but not the build environment. SPVS exists because pipeline security needs end-to-end coverage, and nothing else covered the whole span.


* Further reading: [Pipeline Attacks Are Getting Worse](https://github.com/OWASP/www-project-spvs/blob/main/docs/articles/pipeline-attacks-are-getting-worse.md) and [Why We Created OWASP SPVS](https://github.com/OWASP/www-project-spvs/blob/main/docs/articles/why-we-created-spvs.md).

---

<br>

## Who SPVS Is For

**Platform and DevOps engineers** get a concrete backlog instead of "harden the pipeline". Each control names a condition you can verify and close.

**Application security teams** get a shared vocabulary with the people who own the pipeline. "We fail V3.13.13" is a conversation; "your SBOM story is weak" is not.

**Auditors and compliance teams** get traceable control IDs that already map to NIST 800-53, NIST SSDF, and the OWASP CI/CD Top 10, so pipeline evidence slots into an existing framework rather than sitting beside it.

**Engineering leadership** gets a maturity scale. Level 1 is the baseline every team should meet, Level 2 is the target for most organizations, Level 3 is for regulated or high-risk environments. That makes pipeline security something you can plan and budget against.

---

<br>

## SPVS 2.0 at a Glance

[SPVS 2.0](https://github.com/OWASP/www-project-spvs/blob/main/2.0/OWASP_SPVS-2.0-Release_Notes.md) (November 2026) merges the original 1.0 standard with the 1.5 AI release and the 1.6 supply chain release into one requirements file, one numbering scheme, one structure.

| Stage | Sub-categories | Controls | Level 1 | Level 2 | Level 3 |
|---|---|---|---|---|---|
| V1 Plan | 9 | 64 | 28 | 28 | 8 |
| V2 Develop | 7 | 39 | 13 | 25 | 1 |
| V3 Integrate (CI) | 13 | 101 | 32 | 49 | 20 |
| V4 Release (CD) | 10 | 42 | 7 | 22 | 13 |
| V5 Operate | 9 | 45 | 5 | 22 | 18 |
| **Total** | **48** | **291** | **85** | **146** | **60** |

* Levels are cumulative: 85 controls apply at Level 1, 231 at Level 2, all 291 at Level 3.


Every control is written as a `Verify that...` statement you can actually test, carries a short name usable in a ticket or audit finding, and is tagged by domain (`secrets`, `provenance`, `dependencies`, `ai-agent`, `access-control`, and 19 more) so you can filter the standard down to what your team owns.


**127 of the 291 controls address AI in the pipeline**: agent runtime isolation, non-human identity governance, prompt injection handling at CI boundaries, deterministic tool authorization, model supply chain integrity, and AIBOM generation. That is not an add-on module; the AI controls sit next to the conventional ones in the stage where they apply.


Compliance mappings ship in the same file:

| Mapping | Coverage |
|---|---|
| NIST SP 800-53 Rev. 5 (Release 5.2.0) | all 291 controls |
| NIST SSDF (SP 800-218 v1.1) | 220 controls |
| OWASP Top 10 CI/CD Security Risks | 210 controls |

---

<br>

## How to Use SPVS

1. **Scope your pipeline.** List the source repositories, build and deployment systems, IaC and container tooling, environments, and the AI agents and assistants that now operate inside all of it.
2. **Pick a target level.** Start at Level 1 if you are establishing basic hygiene; Level 2 once automation and verification are routine; Level 3 where you need external assurance.
3. **Assess honestly.** Walk the controls at your target level and mark each one implemented, partially implemented, or not implemented, recording evidence and an owner. Use the control IDs so the result stays traceable.
4. **Close the gaps, then re-verify.** Turn the misses into backlog items, prioritize by impact, and reassess after major tooling changes, annually, or ahead of a compliance assessment.


Controls can also be expressed as policy-as-code in OPA, GitHub Actions, GitLab CI, or Jenkins, which is what turns SPVS from a one-time spreadsheet into something the pipeline enforces on every run.


Each control has an ID in the form `<category>.<sub-category>.<requirement>`. In `V1.1.1`, for example, `V1` is the stage, `V1.1` is the sub-category, and the final number is the requirement. IDs are stable within a release, but 2.0 renumbered the controls carried over from 1.0, 1.5 and 1.6, so use the `source_version` and `source_req_id` columns to find where each one moved, and cite with a version prefix such as `v2.0-V1.1.1`.


* The full walkthrough, with level definitions and worked scenarios, is in [How to Use SPVS](https://github.com/OWASP/www-project-spvs/blob/main/2.0/OWASP_SPVS_How_To_Use_SPVS.md).

---

<br>

## The Five Stages

### V1 Plan

Governance and the decisions made before any code is written: risk assessment, secure development policy, identity and access management, developer security training, endpoint hardening, approved developer tooling, source control hardening, and the AI asset inventory and AIBOM policy that later stages enforce against.


### V2 Develop

Security built into the code as it is written: pre-commit scanning (SAST, SCA, secret detection, IaC), security code review, credential hygiene on the developer's machine, third-party library screening, and unit tests that cover security-relevant paths. AI-generated code is held to exactly the same bar, with no review or scanning bypass for agent identities.


### V3 Integrate (CI)

The largest stage, and the one most teams underestimate. Build environment hardening, credential hygiene in CI, continuous security checks and branch protection, artifact integrity, SBOM generation, signed provenance attestation, plus the full set of controls for AI agents executing inside the pipeline: runtime isolation, federated identity, secret isolation, network allowlisting, and prompt input classification.


### V4 Release (CD)

Final security assessments, compliance checks, secure deployment practices, change control, and transition security. For AI systems, this adds adversarial testing and red teaming, model supply chain integrity, system prompt governance, and AIBOM generation as a release gate.


### V5 Operate

Access audits, patch management, real-time pipeline monitoring, detection, and incident response plans written specifically for pipeline compromise. For agents: observability and logging, blast radius limits, AIBOM drift reconciliation, and playbooks for agent compromise that let you suspend an agent identity without shutting down the whole pipeline.


* Full sub-category detail is in the [Categories Overview](https://github.com/OWASP/www-project-spvs/blob/main/2.0/OWASP_SPVS_Categories_Overview.md).

---

<br>

## How SPVS Relates to Other Frameworks

Supply chain security has no shortage of frameworks. Each addresses a real problem well, and each has a deliberately specific scope. SPVS does not replace them; it covers the span between them.


| Framework | Focus |
|---|---|
| SLSA | Build provenance and artifact integrity |
| S2C2F | Secure consumption of open source dependencies |
| OWASP SCVS | Component verification and SBOM, for procurement and supplier evaluation |
| SCITT | Transparency infrastructure: append-only ledgers and cryptographic receipts |
| NIST C-SCRM | Enterprise-level supply chain risk governance |
| OWASP CI/CD Top 10 | The ten highest-impact CI/CD risk categories |
| **OWASP SPVS** | **End-to-end pipeline security, verifiable stage by stage** |


They compose. Use SLSA for build provenance (it aligns with the SPVS Integrate and Release stages), S2C2F for dependency management (feeding Develop and Integrate), SCVS for component inventory and supplier evaluation, SCITT where you need auditable supply chain records, C-SCRM for enterprise governance, and SPVS to verify the pipeline end to end. You do not have to pick one.


* The longer comparison is in [SPVS vs. Other Supply Chain Frameworks](https://github.com/OWASP/www-project-spvs/blob/main/docs/comparison.md).

---

<br>

## Releases

| Release | What it added |
|---|---|
| [2.0](https://github.com/OWASP/www-project-spvs/blob/main/2.0/OWASP_SPVS-2.0-Release_Notes.md), Nov 2026 (current) | 1.0, 1.5, and 1.6 unified into 291 controls, 48 sub-categories, control names, tags, source traceability, rebalanced levels, updated NIST and CI/CD Top 10 mappings |
| [1.6](https://github.com/OWASP/www-project-spvs/blob/main/1.6/Release_Notes_OWASP_SPVS_1.6.md), Aug 2026 | Supply chain attack response, written from the TeamPCP, Shai-Hulud, Axios/OpenAI, Miasma, Mastra, and IDE extension incidents |
| [1.5](https://github.com/OWASP/www-project-spvs/blob/main/1.5/Release_Notes_OWASP_SPVS_1.5-AI-Pipeline-Security.md), Apr 2026 | AI and agentic pipeline security, as a community feedback edition |
| [1.0](https://github.com/OWASP/www-project-spvs/blob/main/1.0/1.0_Release_Notes.md), Oct 2025 | The original standard: five stages, three levels, NIST 800-53 mappings |


1.0, 1.5, and 1.6 remain available for reference, but **new adopters should start at 2.0**; it supersedes all three.

---

<br>

## Get Involved

SPVS is a living standard, and the useful feedback comes from people running real pipelines.


- **Propose a control.** New controls go through [`community-controls/`](https://github.com/OWASP/www-project-spvs/blob/main/community-controls/README.md), a staging file with a review and adoption lifecycle. Maintainers promote accepted proposals into a future release.
- **Correct an existing one.** If a released control is wrong, unclear, or mismapped, the process is in [CONTRIBUTING.md](https://github.com/OWASP/www-project-spvs/blob/main/CONTRIBUTING.md).
- **Tell us what broke.** What did we get right? What is missing? What does not survive contact with a real pipeline? [Open an issue](https://github.com/OWASP/www-project-spvs/issues).
- **Join the team.** See [JOINING_THE_TEAM.md](https://github.com/OWASP/www-project-spvs/blob/main/JOINING_THE_TEAM.md), then come say hi in [#owasp-spvs](https://owasp.slack.com/archives/C0AQW879656) on OWASP Slack.
- **Follow along.** [OWASP SPVS on LinkedIn](https://www.linkedin.com/company/owasp-spvs/).


SPVS is published under [CC BY-SA 4.0](https://github.com/OWASP/www-project-spvs/blob/main/LICENSE.md). Use it, adapt it, build tooling on it.

---

### Code of Conduct

We ask that all contributors to OWASP projects abide by our [Code of Conduct](https://owasp.org/www-policy/operational/code-of-conduct). This code outlines our expectations for behavior within the project community and helps us maintain a welcoming and inclusive environment for all contributors.


🔍 Why did the SPVS framework start a band? It already had great stages.
