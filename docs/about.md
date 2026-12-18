# About SPVS

Background and design rationale for the Secure Pipeline Verification Standard. If you
just want to use the standard, start with the [README](../README.md) and
[How to Use SPVS](../2.0/OWASP_SPVS_How_To_Use_SPVS.md).

## What SPVS sets out to do

SPVS provides a suite of controls and practices that:

- Reduce the risk of attacks and vulnerabilities across software delivery pipelines.
- Improve artifact integrity, build environment protection, and release assurance.
- Automate security validation and compliance within pipeline processes.
- Raise security maturity progressively, stage by stage.

The aim is a standardized, measurable way to design, implement and sustain a secure
pipeline — one an engineer can act on and an auditor can check.

## Scope

SPVS covers the full software delivery lifecycle: Plan, Develop, Integrate, Release and
Operate. Within those stages it addresses the risks attached to code, artifacts, build
environments, and the AI systems and agents that now operate inside the pipeline.

It is deliberately environment-agnostic. Controls are written to apply across:

- Multi-cloud, hybrid and on-premises infrastructure.
- Agile, DevOps, DevSecOps and platform engineering ways of working.
- Common pipeline tooling — GitHub Actions, GitLab CI, Jenkins, Azure DevOps and others.

### What is out of scope

SPVS verifies the *pipeline*. It is not an application security standard — for the code
the pipeline builds, see [OWASP ASVS](https://owasp.org/www-project-application-security-verification-standard/).
It does not define risk assessment methodology, governance structures, or tooling
recommendations. See [How SPVS compares](comparison.md) for where the boundaries sit
against SLSA, S2C2F, SCVS, SCITT and NIST C-SCRM.

## Design principles

These shaped how the controls were written, and are useful context when proposing a new
one through [`community-controls/`](../community-controls/README.md).

**Every control is testable.** Each requirement is phrased as a `Verify that...`
statement describing an objective condition someone can check. If a proposed control
cannot be tested as written, it is not ready.

**Levels are cumulative and risk-based.** Level 1 is the baseline every team should
meet, Level 2 is the target for most organizations, Level 3 is for regulated or
high-risk environments. A control is marked at the lowest level where it applies.

**Security integrated, not bolted on.** Controls sit in the stage where the work
actually happens, rather than being collected into a separate security phase at the end.

**Adoption should be incremental.** Teams start at the level they can meet and progress.
The standard is designed to be adopted partially and still be useful, which is why
levels and stages are independently addressable.

**Agility is preserved.** A control that forces teams to abandon continuous delivery
will not be adopted, and an unadopted control protects nobody. Where a control adds
friction, it earns it.

**Vendor neutrality.** No control names or endorses a specific product. Controls
describe the property to verify, not the tool that verifies it.

**Standards alignment.** Controls carry mappings to NIST SP 800-53 Rev. 5, NIST SSDF
(SP 800-218 v1.1) and the OWASP Top 10 CI/CD Security Risks, so pipeline evidence slots
into frameworks organizations already report against.

**Threat-informed and living.** Controls come from real incidents, and the standard
changes as the threat landscape does. SPVS 1.5 was written from the shift to AI and
agentic pipelines; 1.6 from a specific run of supply chain attacks. See
[RELEASE.md](../RELEASE.md) for how that feedback becomes a release.

## Further reading

- [How SPVS compares to other frameworks](comparison.md)
- [Who SPVS is for](audience.md)
- [The five stages](stages.md)
- [Pipeline Attacks Are Getting Worse](articles/pipeline-attacks-are-getting-worse.md)
- [Why We Created OWASP SPVS](articles/why-we-created-spvs.md)
