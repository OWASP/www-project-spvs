![OWASP SPVS](assets/images/SPVS_Banner-2.0.png)

# OWASP Secure Pipeline Verification Standard (SPVS)

[![License: CC BY-SA 4.0](https://img.shields.io/badge/License-CC%20BY--SA%204.0-lightgrey.svg)](LICENSE.md)
[![Slack](https://img.shields.io/badge/Slack-%23owasp--spvs-blue?logo=slack)](https://owasp.slack.com/archives/C0AQW879656)
[![Last Commit](https://img.shields.io/github/last-commit/OWASP/www-project-spvs)](https://github.com/OWASP/www-project-spvs/commits/main)
[![Contributions Welcome](https://img.shields.io/badge/Contributions-Welcome-brightgreen.svg)](CONTRIBUTING.md)
[![OpenSSF Scorecard](https://api.scorecard.dev/projects/github.com/OWASP/www-project-spvs/badge)](https://scorecard.dev/viewer/?uri=github.com/OWASP/www-project-spvs)

## What is SPVS?

Your application code gets scanned, reviewed and tested. The pipeline that builds and
ships it usually does not.

The **Secure Pipeline Verification Standard (SPVS)** is a catalog of testable security
requirements for software delivery pipelines. It covers everything between a developer's
keyboard and production, organized into five stages and three maturity levels so a team
can start where they are and work upward. Every requirement is phrased as a
`Verify that...` statement describing a condition you can actually check.

Think of it as the [ASVS](https://owasp.org/www-project-application-security-verification-standard/)
for pipelines. Background and design rationale are in [docs/about.md](docs/about.md).

## Latest Stable Version

The current release is **SPVS 2.0** (November 2026).

| Resource | Link |
|---|---|
| Requirements | [2.0 requirements (CSV)](2.0/OWASP_SPVS_2.0_-en_Requirements.csv) |
| Release notes | [2.0 release notes](2.0/OWASP_SPVS-2.0-Release_Notes.md) |
| Adoption guide | [How to Use SPVS](2.0/OWASP_SPVS_How_To_Use_SPVS.md) |
| Column and category legend | [Categories Overview](2.0/OWASP_SPVS_Categories_Overview.md) |

2.0 consolidates 1.0, the 1.5 AI release and the 1.6 supply chain release into a single
standard: **291 controls across 48 sub-categories**, with every control mapped to NIST SP
800-53 Rev. 5, 220 to NIST SSDF (SP 800-218 v1.1), and 210 to the OWASP CI/CD Top 10.
127 of the 291 address AI and agents operating inside the pipeline.

Earlier releases remain available for reference but are locked; new adopters should
start at 2.0.

---

## What SPVS is NOT

- **Not an application security standard.** SPVS verifies the pipeline, not the code it
  builds. For the application itself, use OWASP ASVS.
- **Not a governance or risk framework.** SPVS supplies the technical controls that risk
  frameworks point at; it does not define risk assessment methodology. That is covered by
  NIST C-SCRM and similar.
- **Not a tool list.** SPVS is vendor-neutral. Controls describe the property to verify,
  never the product that verifies it.
- **Not a certification.** There is no SPVS audit, badge, or accreditation. Output from
  an assessment is evidence toward a self-assessment, not an OWASP finding.

## How SPVS complements other standards

Supply chain security has no shortage of frameworks, and each has a deliberately specific
scope. SPVS does not replace them; it covers the span between them.

| Framework | Focus | Relationship to SPVS |
|---|---|---|
| SLSA | Build provenance and artifact integrity | Aligns with the SPVS Integrate and Release stages |
| S2C2F | Secure consumption of open source dependencies | Feeds the SPVS Develop and Integrate stages |
| OWASP SCVS | Component verification and SBOM | Component-centric; SPVS covers the pipeline producing them |
| SCITT | Transparency infrastructure and cryptographic receipts | Plumbing SPVS provenance controls can be built on |
| NIST C-SCRM | Enterprise supply chain risk governance | Operates above SPVS, at organizational level |
| OWASP CI/CD Top 10 | The ten highest-impact CI/CD risks | Awareness; SPVS provides the controls that mitigate them |

The longer comparison is in [docs/comparison.md](docs/comparison.md).

---

## Verification Levels

| Level | What it is | When to use it | Controls |
|:---:|---|---|---:|
| **1** | Foundational. Baseline pipeline hygiene, simple and enforceable. | Teams establishing basic security hygiene. | 85 |
| **2** | Standard. Automation, monitoring, and evidence of enforcement. | Most organizations; the usual target. | 146 |
| **3** | Advanced. Continuous verification and independent assurance. | Regulated, high-risk, or high-value environments. | 60 |

Levels are cumulative: 85 controls apply at Level 1, 231 at Level 2, and all 291 at
Level 3. Each control is marked at the lowest level where it applies.

## Requirement Categories

| Stage | Sub-categories | Controls | Covers |
|---|---:|---:|---|
| [V1 Plan](docs/stages.md#v1-plan) | 9 | 64 | Policy, risk assessment, identity, training, endpoint and tool hardening, AI asset governance |
| [V2 Develop](docs/stages.md#v2-develop) | 7 | 39 | Secure coding, pre-commit scanning, credential hygiene, dependency screening |
| [V3 Integrate (CI)](docs/stages.md#v3-integrate-ci) | 13 | 101 | Build environment, artifact integrity, SBOM and provenance, AI agent execution controls |
| [V4 Release (CD)](docs/stages.md#v4-release-cd) | 10 | 42 | Final assessments, change control, deployment, adversarial testing, AIBOM gates |
| [V5 Operate](docs/stages.md#v5-operate) | 9 | 45 | Access audit, patching, monitoring, incident response, agent observability |
| | **48** | **291** | |

---

## How to Use SPVS

- **When designing a pipeline.** Use the controls at your target level as a checklist
  before you build, rather than retrofitting afterward.
- **When assessing one.** Walk the controls, mark each implemented, partially
  implemented or not implemented, record evidence and an owner, and turn the misses into
  a backlog.
- **In the pipeline itself.** Express controls as policy-as-code in OPA, GitHub Actions,
  GitLab CI or Jenkins, so the pipeline enforces them on every run.
- **For audit and procurement.** Cite control IDs in findings and supplier questionnaires;
  the built-in NIST and CI/CD Top 10 mappings connect them to frameworks already in use.

The full walkthrough is in [How to Use SPVS](2.0/OWASP_SPVS_How_To_Use_SPVS.md); for how
each role uses the standard, see [docs/audience.md](docs/audience.md).

## How to Reference SPVS Requirements

Each requirement has an identifier in the format
`<category>.<sub-category>.<requirement>`, where `category` and `sub-category` correspond
to the `category_id` and `sub-category_id` columns in the requirements CSV, and
`requirement` is the `req_id`. For example, `V1.1.1`:

- `V1` is the **Plan** stage.
- `V1.1` is the **Security Requirements and Risk Assessment** sub-category within it.
- `V1.1.1` is the specific control, *Documented Software Pipeline*:
  "Verify that a documented software pipeline exists."

Identifiers changed between 1.x and 2.0 when the releases were consolidated, so cite
requirements with a version prefix, `v2.0-V1.1.1`. An identifier without the prefix
should be read as referring to the current release. See
[RELEASE.md](RELEASE.md#referencing-across-versions) for how to migrate references from
an earlier release.

---

## Versioning and Releases

SPVS ships **official releases** (1.0, 2.0), the consolidated standard, and
**community feedback releases** (1.5 AI Pipeline Security, 1.6 Supply Chain Attack
Response), which publish focused control sets early so they can be challenged before
they join the standard.

```text
/
├── 1.0/    official release                     (locked)
├── 1.5/    community feedback: AI               (locked)
├── 1.6/    community feedback: supply chain     (locked)
├── 2.0/    official release                     (current)
└── community-controls/                          proposed controls
```

Full policy, including what "locked" means, is in [RELEASE.md](RELEASE.md).

## Contributing

The useful feedback comes from people running real pipelines. If a control is wrong, too
heavy, untestable or missing, that reaction is what we published for.

- **Propose a new control** through [`community-controls/`](community-controls/README.md).
- **Correct an existing one** per [CONTRIBUTING.md](CONTRIBUTING.md#editing-an-existing-control).
- **Report a problem** by [opening an issue](https://github.com/OWASP/www-project-spvs/issues).
- **Join the team.** See [JOINING_THE_TEAM.md](JOINING_THE_TEAM.md).
- **Talk to us** in [#owasp-spvs](https://owasp.slack.com/archives/C0AQW879656) on OWASP Slack.

## Project Leaders

SPVS is led by:

- [Farshad Abasi](https://github.com/fabasi-owasp)
- [Cameron Walters](https://github.com/Cameron-w-owasp)
- [Evan Borysko](https://github.com/eborysko)

Contact details are on the [project page](https://owasp.org/projects/secure-pipeline-verification-standard-spvs).

---

## Security

To report a security issue with the SPVS project itself, follow [SECURITY.md](SECURITY.md).
Please do not open a public issue.

This repository also scans itself against its own standard — SAST, dependency,
secret and pipeline-definition scanning, each mapped to the SPVS control it
implements. [SECURITY_SCANNING.md](SECURITY_SCANNING.md) documents what runs,
why each tool was chosen, and what it deliberately does not cover.

## License

SPVS is licensed under
[Creative Commons Attribution-ShareAlike 4.0 International (CC BY-SA 4.0)](LICENSE.md).
Code in [`toolkit/`](toolkit/) is licensed under [Apache-2.0](toolkit/LICENSE), per the
[OWASP projects policy](https://policy.owasp.org/operational/projects.html).

## Code of Conduct

All contributors to OWASP projects are asked to abide by the
[OWASP Code of Conduct](https://owasp.org/www-policy/operational/code-of-conduct).

---

🔍 Why did the SPVS framework start a band? It already had great stages.
