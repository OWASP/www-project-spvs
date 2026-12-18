# The Five SPVS Stages

SPVS organizes its controls into five stages that follow the path code takes from an
idea to production. This page is an orientation to each stage and the sub-categories it
contains, as of SPVS 2.0.

For the authoritative detail — including what each sub-category requires at each level —
see [Categories Overview](../2.0/OWASP_SPVS_Categories_Overview.md). For the controls
themselves, see the [2.0 requirements CSV](../2.0/OWASP_SPVS_2.0_-en_Requirements.csv).

| Stage | Sub-categories | Controls | Level 1 | Level 2 | Level 3 |
|---|---|---|---|---|---|
| V1 Plan | 9 | 64 | 28 | 28 | 8 |
| V2 Develop | 7 | 39 | 13 | 25 | 1 |
| V3 Integrate (CI) | 13 | 101 | 32 | 49 | 20 |
| V4 Release (CD) | 10 | 42 | 7 | 22 | 13 |
| V5 Operate | 9 | 45 | 5 | 22 | 18 |
| **Total** | **48** | **291** | **85** | **146** | **60** |

Levels are cumulative: 85 controls apply at Level 1, 231 at Level 2, all 291 at Level 3.

## V1 — Plan

Governance and the decisions made before any code is written. Risk assessment, the
policies every later stage depends on, who and what is allowed to touch the pipeline,
and the hardening of the machines and tools developers work on.

Planning is not a one-time activity. It absorbs feedback loops, postmortems, threat
modeling and lessons learned from previous iterations, incidents and audits.

Plan is also where AI governance starts: registering agents as non-human identities,
inventorying AI assets before they reach the pipeline, and defining the AIBOM policy
that later stages generate and enforce against.

| | Sub-category |
|---|---|
| V1.1 | Security Requirements and Risk Assessment |
| V1.2 | Developer Security Training |
| V1.3 | Identity and Access Management |
| V1.4 | NHI (Non-Human Identity) Governance for AI Agents |
| V1.5 | Hardening User Machines |
| V1.6 | Developer Tool Operation |
| V1.7 | AI Asset Discovery and Inventory Governance |
| V1.8 | Source Code Management Hardening |
| V1.9 | AIBOM (AI Bill of Materials) Governance |

## V2 — Develop

Security built into the code as it is written, with both a security-first mindset and
toolset. Secure coding standards, continuous review, and tooling that detects
vulnerabilities at the point of authorship so issues are addressed early and cheaply.

AI-generated code is held to the same bar as human-written code. There is no review or
scanning bypass for AI tool or agent identities.

| | Sub-category |
|---|---|
| V2.1 | Software Quality |
| V2.2 | Code Review and Analysis |
| V2.3 | Perform Security Checks |
| V2.4 | AI-Assisted Secure Development Controls |
| V2.5 | Credential Hygiene |
| V2.6 | 3rd Party Library Audit |
| V2.7 | Unit Testing |

## V3 — Integrate (CI)

The largest stage, and the one most teams underestimate. Code enters a shared system and
must pass security checkpoints before it can move toward deployment. Automated
validation, artifact integrity, and protection of the build environment against
tampering.

Integrate also governs AI agents executing inside the pipeline: their runtime isolation,
identity, secrets, network access and tool authorization, along with the handling of
untrusted content that enters prompt context.

| | Sub-category |
|---|---|
| V3.1 | Security of Pipeline Environment |
| V3.2 | Agent Runtime Isolation |
| V3.3 | Network and Dependency Control |
| V3.4 | Credential Hygiene |
| V3.5 | Agent Identity Enforcement |
| V3.6 | Secret Isolation for Agents |
| V3.7 | Continuous Security Checks |
| V3.8 | Prompt Input Classification and Sanitization |
| V3.9 | Deterministic Tool Authorization |
| V3.10 | Multi-Agent Delegation Controls |
| V3.11 | Retrieval Data Governance |
| V3.12 | MCP and Tool Server Security |
| V3.13 | Integrity of Artifacts |

## V4 — Release (CD)

Making sure software is production-ready and deployed securely. Final security
validations, compliance checks and approvals in staging or pre-production, then
automated and auditable delivery to production.

For AI systems, Release adds adversarial testing, model supply chain integrity, change
control for models, frameworks and system prompts, and AIBOM generation as a release gate.

| | Sub-category |
|---|---|
| V4.1 | Final Security Assessments |
| V4.2 | Adversarial Testing and AI Red Teaming |
| V4.3 | Compliance Checks |
| V4.4 | Secure Deployment Practices |
| V4.5 | Agentic Release Assurance and Change Control |
| V4.6 | Transition Security |
| V4.7 | Model Supply Chain Integrity |
| V4.8 | Model Change Control |
| V4.9 | System Prompt Integrity and Governance |
| V4.10 | AIBOM Generation and Validation |

## V5 — Operate

Ongoing management, monitoring and protection of systems in production. Access audits,
patch management, real-time pipeline monitoring, and incident response plans written
specifically for pipeline compromise rather than generic application incidents.

For agents, Operate adds observability and logging, blast radius limits, AIBOM drift
reconciliation, and playbooks that let responders suspend an agent identity and rotate
its credentials without a full pipeline shutdown.

| | Sub-category |
|---|---|
| V5.1 | Access Audit |
| V5.2 | Security Standard Enforcement |
| V5.3 | Secure Maintenance Practices |
| V5.4 | Detection & Monitoring |
| V5.5 | Agent Observability and Logging |
| V5.6 | Blast Radius and Runtime Safeguards |
| V5.7 | AIBOM Drift and Runtime Reconciliation |
| V5.8 | Incident Response & Recovery |
| V5.9 | Incident Response for Agent Compromise |

## A note on numbering

Sub-category IDs changed in 2.0 when the three earlier releases were consolidated. For
example, Identity and Access Management was `V1.1` in 1.x and is `V1.3` in 2.0. The
`source_version` and `source_req_id` columns in the requirements CSV map every control
back to where it came from. When citing a control, include the version prefix —
`v2.0-V1.3.1` — as described in [RELEASE.md](../RELEASE.md).
