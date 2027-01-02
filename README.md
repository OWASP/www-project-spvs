![OWASP SPVS](assets/images/SPVS_Banner-2.0.png)

# OWASP Secure Pipeline Verification Standard (SPVS)

<p align="center">
  <a href="https://github.com/OWASP/www-project-spvs/releases/latest"><img alt="Latest release" src="https://img.shields.io/github/v/release/OWASP/www-project-spvs?label=release&color=success"></a>
  <a href="2.0/OWASP_SPVS_2.0_-en_Requirements.csv"><img alt="291 controls" src="https://img.shields.io/badge/controls-291-blue"></a>
  <a href="https://owasp.org/projects/secure-pipeline-verification-standard-spvs"><img alt="OWASP Incubator Project" src="https://img.shields.io/badge/OWASP-Incubator%20Project-blue"></a>
  <a href="LICENSE.md"><img alt="License: CC BY-SA 4.0" src="https://img.shields.io/badge/License-CC%20BY--SA%204.0-lightgrey.svg"></a>
</p>

<p align="center">
  <a href="https://owasp.slack.com/archives/C0AQW879656"><img alt="Slack: #owasp-spvs" src="https://img.shields.io/badge/Slack-%23owasp--spvs-blue?logo=slack"></a>
  <a href="CONTRIBUTING.md"><img alt="Contributions welcome" src="https://img.shields.io/badge/Contributions-Welcome-brightgreen.svg"></a>
  <a href="https://github.com/OWASP/www-project-spvs/graphs/contributors"><img alt="Contributors" src="https://img.shields.io/github/contributors/OWASP/www-project-spvs"></a>
  <a href="https://github.com/OWASP/www-project-spvs/commits/main"><img alt="Last commit" src="https://img.shields.io/github/last-commit/OWASP/www-project-spvs?label=updated"></a>
</p>

| The standard | Using it | The project |
|---|---|---|
| [What is SPVS?](#what-is-spvs) | [How to Use SPVS](#how-to-use-spvs) | [Versioning and Releases](#versioning-and-releases) |
| [SPVS 2.0: Current Release](#spvs-20-current-release) | [Tools](#tools) | [Contributing](#contributing) |
| [Why Pipelines Are the Target](#why-pipelines-are-the-target) | [Compliance Mappings](#compliance-mappings) | [Project Information](#project-information) |
| [Verification Levels](#verification-levels) | [Who SPVS Is For](#who-spvs-is-for) | [Project Leaders](#project-leaders) |
| [Requirement Categories](#requirement-categories) | [How SPVS Complements Other Standards](#how-spvs-complements-other-standards) | [Security](#security) |
| | [What SPVS is NOT](#what-spvs-is-not) | [License](#license) |
| | [How to Reference SPVS Requirements](#how-to-reference-spvs-requirements) | |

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

---

## SPVS 2.0: Current Release

![SPVS 2.0: 291 testable controls, 5 pipeline stages, 3 maturity levels, 127 AI controls](assets/images/spvs-2-0-release.png)

The current release is **SPVS 2.0** (November 2026).

| Resource | Link |
|---|---|
| Requirements | [2.0 requirements (CSV)](2.0/OWASP_SPVS_2.0_-en_Requirements.csv) |
| Release notes | [2.0 release notes](2.0/OWASP_SPVS-2.0-Release_Notes.md) |
| Adoption guide | [How to Use SPVS](2.0/OWASP_SPVS_How_To_Use_SPVS.md) |
| Column and category legend | [Categories Overview](2.0/OWASP_SPVS_Categories_Overview.md) |

### What's new in 2.0

- **One standard.** 1.0, the 1.5 AI release and the 1.6 supply chain release collapsed
  into a single requirements file with one numbering scheme: **291 controls across 48
  sub-categories**.
- **AI and supply chain controls merged in, not bolted on.** Each sits in the stage and
  sub-category where it applies, next to the related 1.0 control. 127 of the 291 address
  AI and agents operating inside the pipeline.
- **13 new controls** closing gaps found while combining, including dependency hash
  verification (V2.6.2), a package publish-age cooldown (V2.6.6), secret scanning of
  pipeline logs (V3.4.4) and CI/CD cache integrity verification (V3.13.5).
- **Easier to work with.** New `req_name`, `tags`, `source_version` and `source_req_id`
  columns, so a control can be named in a ticket, filtered by domain, and traced back to
  its 1.x identifier.

Earlier releases remain available for reference but are locked; new adopters should
start at 2.0.

---

## Why Pipelines Are the Target

Attackers worked out that compromising the pipeline that builds a thousand applications
beats attacking a thousand applications. Sonatype tracked over 512,000 new malicious
packages in 2024 alone, a 156% increase year over year. GitGuardian found 23.7 million new
hardcoded secrets in public GitHub repositories in the same period.

The incidents follow the same shape, and each one hit a different part of the pipeline:

| Incident | What was compromised |
|---|---|
| SolarWinds (2020) | Build environment; backdoored updates reached 18,000 customers, undetected for nine months |
| Codecov (2021) | A misconfigured Docker image let attackers alter an uploader script and exfiltrate CI secrets |
| CircleCI (2023) | A stolen session cookie from an engineer's laptop; every customer had to rotate every secret |
| XZ Utils (2024) | Maintainer trust, built patiently over two years before the backdoor landed |
| tj-actions (2025) | A GitHub Action used by 23,000+ repositories, dumping secrets into public workflow logs |

Most teams scan dependencies but never threat model the pipeline itself. They sign
artifacts but leave release governance undefined. They monitor production but not the build
environment. SPVS exists because pipeline security needs end-to-end coverage, and nothing
else covered the whole span.

Further reading:
[Pipeline Attacks Are Getting Worse](docs/articles/pipeline-attacks-are-getting-worse.md)
and [Why We Created OWASP SPVS](docs/articles/why-we-created-spvs.md).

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

![SPVS 2.0 controls by stage and level](assets/images/spvs-controls-by-stage.png)

| Stage | Sub-categories | Controls | L1 | L2 | L3 | Covers |
|---|---:|---:|---:|---:|---:|---|
| [V1 Plan](docs/stages.md#v1-plan) | 9 | 64 | 28 | 28 | 8 | Policy, risk assessment, identity, training, endpoint and tool hardening, AI asset governance |
| [V2 Develop](docs/stages.md#v2-develop) | 7 | 39 | 13 | 25 | 1 | Secure coding, pre-commit scanning, credential hygiene, dependency screening |
| [V3 Integrate (CI)](docs/stages.md#v3-integrate-ci) | 13 | 101 | 32 | 49 | 20 | Build environment, artifact integrity, SBOM and provenance, AI agent execution controls |
| [V4 Release (CD)](docs/stages.md#v4-release-cd) | 10 | 42 | 7 | 22 | 13 | Final assessments, change control, deployment, adversarial testing, AIBOM gates |
| [V5 Operate](docs/stages.md#v5-operate) | 9 | 45 | 5 | 22 | 18 | Access audit, patching, monitoring, incident response, agent observability |
| | **48** | **291** | **85** | **146** | **60** | |

The L1, L2 and L3 columns count the controls introduced at each level, not the cumulative
total; see [Verification Levels](#verification-levels) above.

---

## How to Use SPVS

- **When designing a pipeline.** Use the controls at your target level as a checklist
  before you build, rather than retrofitting afterward.
- **When assessing an existing one.** Establish where you actually stand, with evidence,
  rather than where you assume you do.
- **In the pipeline itself.** Express controls as policy-as-code in OPA, GitHub Actions,
  GitLab CI or Jenkins, so the pipeline enforces them on every run.
- **For audit and procurement.** Cite control IDs in findings and supplier questionnaires;
  the built-in NIST and CI/CD Top 10 mappings connect them to frameworks already in use.

### Running an assessment

1. **Scope the pipeline:** repositories, build systems, registries, deployment targets.
2. **Pick a target level.** Level 1 to establish a baseline, Level 2 for most
   organizations, Level 3 for regulated or high-risk environments.
3. **Assess each control honestly** as implemented, partially implemented or not
   implemented, recording evidence and an owner for each.
4. **Turn the misses into a prioritized backlog.**
5. **Re-verify** annually, or after any major change to the pipeline.

The full walkthrough is in [How to Use SPVS](2.0/OWASP_SPVS_How_To_Use_SPVS.md).

## Tools

You don't have to do that by hand. The [SPVS Toolkit](toolkit/README.md) is a
set of reference tools built by the project — Apache-2.0, designed to compose,
and documented there in full.

### Available now

| Tool | What it does |
|---|---|
| [`spvs-xlsx-audit-workbook`](toolkit/spvs-xlsx-audit-workbook/README.md) | All 291 controls in a spreadsheet — nine tabs, light and dark, with a dashboard, a gap list and the NIST and OWASP CI/CD crosswalks. Open it and start typing; no setup |

Its Dashboard and Control Lookup tabs, in both themes:

| | |
|---|---|
| ![The audit workbook's Dashboard tab, light](toolkit/spvs-xlsx-audit-workbook/screenshots/dashboard.png) | ![The audit workbook's Dashboard tab, dark](toolkit/spvs-xlsx-audit-workbook/screenshots/dashboard-dark.png) |
| ![The audit workbook's Control Lookup tab, light](toolkit/spvs-xlsx-audit-workbook/screenshots/control-lookup.png) | ![The audit workbook's Control Lookup tab, dark](toolkit/spvs-xlsx-audit-workbook/screenshots/control-lookup-dark.png) |

### In development

Not in the repository yet — each lands in its own pull request.

| Tool | What it will do |
|---|---|
| `spvs-webapp-control-explorer` | Search, filter and self-audit all 291 controls in one offline HTML file |
| `spvs-webapp-visualizer` | Eleven views over the standard, and over your own filled-in workbook |
| `spvs-skill-level1-self-assessment` | Interviews you through the Level 1 controls no API can check |
| `spvs-cli-level1-checker` | Automates 26 of the 85 Level 1 controls against a live repository |
| `spvs-github-action-level1-checker` | Runs that checker on every push, warning rather than blocking |

## Compliance Mappings

Mappings ship as columns in the requirements CSV, so pipeline evidence lands in a
framework the organization already reports against rather than sitting beside it as a
separate exercise.

| Framework | Controls mapped |
|---|---:|
| NIST SP 800-53 Rev. 5 | 291 of 291 |
| NIST SSDF (SP 800-218 v1.1) | 220 |
| OWASP Top 10 CI/CD Security Risks | 210 |

## Who SPVS Is For

| Role | What SPVS gives you |
|---|---|
| Platform and DevOps engineers | A finite backlog instead of "harden the pipeline"; every control names a condition you can verify and close |
| Application security teams | Shared vocabulary with the people who own the pipeline, and control IDs that survive from one assessment to the next |
| Auditors and compliance teams | NIST 800-53, SSDF and CI/CD Top 10 mappings carried on the controls themselves |
| Engineering leadership | A maturity scale to plan and budget against, where "Level 1 across all five stages" is a measurable statement |

Security testers, red teams, vendors and procurement are covered in
[docs/audience.md](docs/audience.md), along with the longer version of the above.

---

## How SPVS Complements Other Standards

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

| Release | What it added |
|---|---|
| [2.0](2.0/OWASP_SPVS-2.0-Release_Notes.md), Nov 2026 (current) | 1.0, 1.5 and 1.6 unified into 291 controls across 48 sub-categories, with control names, tags, source traceability, rebalanced levels, and updated NIST and CI/CD Top 10 mappings |
| [1.6](1.6/Release_Notes_OWASP_SPVS_1.6.md), Aug 2026 | Supply chain attack response, written from the TeamPCP, Shai-Hulud, Axios/OpenAI, Miasma, Mastra and IDE extension incidents |
| [1.5](1.5/Release_Notes_OWASP_SPVS_1.5-AI-Pipeline-Security.md), Apr 2026 | AI and agentic pipeline security, as a community feedback edition |
| [1.0](1.0/1.0_Release_Notes.md), Oct 2025 | The original standard: five stages, three levels, NIST 800-53 mappings |

Full policy, including what "locked" means, is in [RELEASE.md](RELEASE.md).

## Contributing

The useful feedback comes from people running real pipelines. If a control is wrong, too
heavy, untestable or missing, that reaction is what we published for.

- **Propose a new control** through [`community-controls/`](community-controls/README.md).
- **Correct an existing one** per [CONTRIBUTING.md](CONTRIBUTING.md#editing-an-existing-control).
- **Report a problem** by [opening an issue](https://github.com/OWASP/www-project-spvs/issues).
- **Join the team.** See [JOINING_THE_TEAM.md](JOINING_THE_TEAM.md).
- **Talk to us** in [#owasp-spvs](https://owasp.slack.com/archives/C0AQW879656) on OWASP
  Slack. New to the workspace? [Get an invite](https://owasp.org/slack/invite) first.

## Project Information

| | |
|---|---|
| Classification | Incubator Project, Documentation |
| Audience | Builder, Defender, Breaker |
| Current release | 2.0 (November 2026) |
| License | [CC BY-SA 4.0](LICENSE.md), Apache-2.0 for [`toolkit/`](toolkit/) |

- [Project page on owasp.org](https://owasp.org/projects/secure-pipeline-verification-standard-spvs)
- [OWASP SPVS on LinkedIn](https://www.linkedin.com/company/owasp-spvs/)
- [#owasp-spvs on OWASP Slack](https://owasp.slack.com/archives/C0AQW879656)

Machine-readable project metadata lives in
[`project.owasp.yaml`](project.owasp.yaml).

## Project Leaders

SPVS is led by:

- Farshad Abasi, [@fabasi-owasp](https://github.com/fabasi-owasp), <farshad.abasi@owasp.org>
- Cameron Walters, [@Cameron-w-owasp](https://github.com/Cameron-w-owasp), <cameron.w@owasp.org>
- Evan Borysko, [@eborysko](https://github.com/eborysko), <evan.borysko@owasp.org>

To report a security issue rather than contact a leader directly, follow
[SECURITY.md](SECURITY.md).

---

## Security

To report a security issue with the SPVS project itself, follow [SECURITY.md](SECURITY.md).
Please do not open a public issue.

## License

SPVS is licensed under
[Creative Commons Attribution-ShareAlike 4.0 International (CC BY-SA 4.0)](LICENSE.md).
Code in [`toolkit/`](toolkit/) is licensed under [Apache-2.0](toolkit/LICENSE), per the
[OWASP projects policy](https://policy.owasp.org/operational/projects.html).

## Code of Conduct

All contributors to OWASP projects are asked to abide by the
[OWASP Code of Conduct](https://owasp.org/www-policy/operational/code-of-conduct).

---

<p align="center">
  <img alt="OWASP SPVS: assess and improve the security maturity of your software delivery pipeline, across all five stages" src="assets/images/spvs-hero.png" width="600">
</p>

<p align="center">
  🔍 Why did the SPVS framework start a band? It already had great stages.
</p>
